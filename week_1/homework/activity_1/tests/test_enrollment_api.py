from __future__ import annotations

import csv
import sys
from pathlib import Path

from fastapi.testclient import TestClient

HOMEWORK_ROOT = Path(__file__).resolve().parents[2]
if str(HOMEWORK_ROOT) not in sys.path:
    sys.path.insert(0, str(HOMEWORK_ROOT))

from activity_1.main import create_app

EXPECTED_HEADER = [
    "enrollment_id",
    "student_name",
    "email",
    "course",
    "fee_paid",
    "status",
]


def _read_csv_rows(csv_path: Path) -> list[list[str]]:
    with csv_path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


# ---------------------------------------------------------------------------
# Startup Initialization & Persistence Across Server Restarts
# ---------------------------------------------------------------------------


def test_startup_creates_empty_csv_and_persists_across_restarts(tmp_path: Path) -> None:
    csv_path = tmp_path / "data" / "enrollments.csv"
    assert not csv_path.exists()

    # First server start: auto-creates empty CSV with exact header
    with TestClient(create_app(csv_path)) as client:
        assert csv_path.exists()
        assert _read_csv_rows(csv_path) == [EXPECTED_HEADER]

        resp = client.get("/enrollments")
        assert resp.status_code == 200
        assert resp.json() == []

        created = client.post(
            "/enrollments",
            json={
                "student_name": "Divya",
                "email": "Divya@Example.com",
                "course": "FastAPI",
                "fee_paid": 5000,
            },
        )
        assert created.status_code == 201
        body = created.json()
        assert body == {
            "enrollment_id": 1,
            "student_name": "Divya",
            "email": "divya@example.com",
            "course": "FastAPI",
            "fee_paid": 5000,
            "status": "Active",
        }

    # Simulated server restart: existing CSV is NOT overwritten and counter persists
    with TestClient(create_app(csv_path)) as restarted_client:
        resp = restarted_client.get("/enrollments")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["enrollment_id"] == 1

        second = restarted_client.post(
            "/enrollments",
            json={
                "student_name": "Arun",
                "email": "arun@example.com",
                "course": "Python",
                "fee_paid": 12000,
            },
        )
        assert second.status_code == 201
        assert second.json()["enrollment_id"] == 2


# ---------------------------------------------------------------------------
# POST /enrollments: Validation & Duplicate Prevention
# ---------------------------------------------------------------------------


def test_create_validation_and_duplicate_email_409(tmp_path: Path) -> None:
    csv_path = tmp_path / "enrollments.csv"
    with TestClient(create_app(csv_path)) as client:
        ok = client.post(
            "/enrollments",
            json={
                "student_name": "Arun",
                "email": "arun@example.com",
                "course": "Python",
                "fee_paid": 12000,
            },
        )
        assert ok.status_code == 201
        assert ok.json()["enrollment_id"] == 1
        assert ok.json()["status"] == "Active"

        # Case-insensitive duplicate email -> 409 Conflict
        dup = client.post(
            "/enrollments",
            json={
                "student_name": "Arun Duplicate",
                "email": "ARUN@EXAMPLE.COM",
                "course": "FastAPI",
                "fee_paid": 5000,
            },
        )
        assert dup.status_code == 409

        # Fee exceeding course max (FastAPI max is 10000) -> 422
        overpay = client.post(
            "/enrollments",
            json={
                "student_name": "Kiran",
                "email": "kiran@example.com",
                "course": "FastAPI",
                "fee_paid": 10001,
            },
        )
        assert overpay.status_code == 422

        # Float fee_paid rejected (must be integer) -> 422
        float_fee = client.post(
            "/enrollments",
            json={
                "student_name": "Kiran",
                "email": "kiran@example.com",
                "course": "FastAPI",
                "fee_paid": 5000.5,
            },
        )
        assert float_fee.status_code == 422

        # Empty student_name -> 422
        empty_name = client.post(
            "/enrollments",
            json={
                "student_name": "   ",
                "email": "kiran@example.com",
                "course": "FastAPI",
                "fee_paid": 5000,
            },
        )
        assert empty_name.status_code == 422

        # Invalid course -> 422
        bad_course = client.post(
            "/enrollments",
            json={
                "student_name": "Kiran",
                "email": "kiran@example.com",
                "course": "Java",
                "fee_paid": 5000,
            },
        )
        assert bad_course.status_code == 422

        # Next valid create gets ID 2 (failed calls did not burn IDs)
        next_ok = client.post(
            "/enrollments",
            json={
                "student_name": "Meena",
                "email": "meena@example.com",
                "course": "Playwright",
                "fee_paid": 15000,
            },
        )
        assert next_ok.status_code == 201
        assert next_ok.json()["enrollment_id"] == 2


# ---------------------------------------------------------------------------
# GET /enrollments (AND Filters) & GET /enrollments/{id}
# ---------------------------------------------------------------------------


def test_list_filters_and_get_by_id(tmp_path: Path) -> None:
    csv_path = tmp_path / "enrollments.csv"
    with TestClient(create_app(csv_path)) as client:
        client.post(
            "/enrollments",
            json={
                "student_name": "Arun Kumar",
                "email": "arun@example.com",
                "course": "Python",
                "fee_paid": 12000,
            },
        )
        client.post(
            "/enrollments",
            json={
                "student_name": "Divya Nair",
                "email": "divya@example.com",
                "course": "FastAPI",
                "fee_paid": 5000,
            },
        )
        ravi = client.post(
            "/enrollments",
            json={
                "student_name": "Ravi Shankar",
                "email": "ravi@example.com",
                "course": "FastAPI",
                "fee_paid": 10000,
            },
        )
        ravi_id = ravi.json()["enrollment_id"]
        client.patch(f"/enrollments/{ravi_id}", json={"status": "Completed"})

        # Single filters
        assert len(client.get("/enrollments?course=FastAPI").json()) == 2
        assert len(client.get("/enrollments?status=Completed").json()) == 1
        assert len(client.get("/enrollments?search=nair").json()) == 1

        # Combined AND filters
        combined = client.get("/enrollments?course=FastAPI&status=Active").json()
        assert len(combined) == 1
        assert combined[0]["student_name"] == "Divya Nair"

        combined_all = client.get(
            "/enrollments?course=FastAPI&status=Completed&search=RAVI"
        ).json()
        assert len(combined_all) == 1
        assert combined_all[0]["enrollment_id"] == ravi_id

        # GET by ID: 200 and 404
        found = client.get(f"/enrollments/{ravi_id}")
        assert found.status_code == 200
        assert found.json()["email"] == "ravi@example.com"

        missing = client.get("/enrollments/9999")
        assert missing.status_code == 404


# ---------------------------------------------------------------------------
# PUT /enrollments/{id}: Full Replacement & Business Rules
# ---------------------------------------------------------------------------


def test_put_full_replacement_and_rules(tmp_path: Path) -> None:
    csv_path = tmp_path / "enrollments.csv"
    with TestClient(create_app(csv_path)) as client:
        divya = client.post(
            "/enrollments",
            json={
                "student_name": "Divya",
                "email": "divya@example.com",
                "course": "FastAPI",
                "fee_paid": 5000,
            },
        ).json()
        arun = client.post(
            "/enrollments",
            json={
                "student_name": "Arun",
                "email": "arun@example.com",
                "course": "Python",
                "fee_paid": 12000,
            },
        ).json()

        # Missing required fields in PUT -> 422
        incomplete = client.put(
            f"/enrollments/{divya['enrollment_id']}",
            json={"student_name": "Divya R", "fee_paid": 10000},
        )
        assert incomplete.status_code == 422

        # Marking Completed without full fee -> 422
        incomplete_fee = client.put(
            f"/enrollments/{divya['enrollment_id']}",
            json={
                "student_name": "Divya R",
                "email": "divya@example.com",
                "course": "FastAPI",
                "fee_paid": 9000,
                "status": "Completed",
            },
        )
        assert incomplete_fee.status_code == 422

        # Duplicate email with another student -> 409
        dup_email = client.put(
            f"/enrollments/{divya['enrollment_id']}",
            json={
                "student_name": "Divya R",
                "email": arun["email"].upper(),
                "course": "FastAPI",
                "fee_paid": 10000,
                "status": "Completed",
            },
        )
        assert dup_email.status_code == 409

        # Valid full PUT -> 200 OK, preserves enrollment_id
        replaced = client.put(
            f"/enrollments/{divya['enrollment_id']}",
            json={
                "student_name": "Divya R",
                "email": "divya@example.com",
                "course": "FastAPI",
                "fee_paid": 10000,
                "status": "Completed",
            },
        )
        assert replaced.status_code == 200
        assert replaced.json() == {
            "enrollment_id": divya["enrollment_id"],
            "student_name": "Divya R",
            "email": "divya@example.com",
            "course": "FastAPI",
            "fee_paid": 10000,
            "status": "Completed",
        }

        # Non-existent ID -> 404
        assert (
            client.put(
                "/enrollments/9999",
                json={
                    "student_name": "Ghost",
                    "email": "ghost@example.com",
                    "course": "Python",
                    "fee_paid": 1000,
                    "status": "Active",
                },
            ).status_code
            == 404
        )


# ---------------------------------------------------------------------------
# PATCH /enrollments/{id}: Partial Updates, Course Change & Status Transitions
# ---------------------------------------------------------------------------


def test_patch_partial_update_course_fee_and_cancelled_rule(tmp_path: Path) -> None:
    csv_path = tmp_path / "enrollments.csv"
    with TestClient(create_app(csv_path)) as client:
        meena = client.post(
            "/enrollments",
            json={
                "student_name": "Meena",
                "email": "meena@example.com",
                "course": "Playwright",
                "fee_paid": 15000,
            },
        ).json()
        mid = meena["enrollment_id"]

        # Changing course from Playwright (15000 paid) -> FastAPI (max 10000) without
        # lowering fee_paid must fail!
        bad_course_switch = client.patch(
            f"/enrollments/{mid}",
            json={"course": "FastAPI"},
        )
        assert bad_course_switch.status_code == 400

        # Changing course AND fee_paid AND status together succeeds
        switched = client.patch(
            f"/enrollments/{mid}",
            json={"course": "FastAPI", "fee_paid": 10000, "status": "Completed"},
        )
        assert switched.status_code == 200
        assert switched.json() == {
            "enrollment_id": mid,
            "student_name": "Meena",
            "email": "meena@example.com",
            "course": "FastAPI",
            "fee_paid": 10000,
            "status": "Completed",
        }

        # Lowering fee_paid on a Completed enrollment must fail (Rule 6)
        bad_fee_drop = client.patch(f"/enrollments/{mid}", json={"fee_paid": 8000})
        assert bad_fee_drop.status_code == 400

        # Cancel enrollment
        cancelled = client.patch(f"/enrollments/{mid}", json={"status": "Cancelled"})
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "Cancelled"

        # Rule 7: Cancelled cannot transition back to Active or Completed (PATCH & PUT)
        assert (
            client.patch(f"/enrollments/{mid}", json={"status": "Active"}).status_code
            == 400
        )
        assert (
            client.patch(
                f"/enrollments/{mid}", json={"status": "Completed"}
            ).status_code
            == 400
        )
        assert (
            client.put(
                f"/enrollments/{mid}",
                json={
                    "student_name": "Meena",
                    "email": "meena@example.com",
                    "course": "FastAPI",
                    "fee_paid": 10000,
                    "status": "Active",
                },
            ).status_code
            == 400
        )

        # Explicit null and combined course/fee overpayment in PATCH rejected -> 422
        assert (
            client.patch(f"/enrollments/{mid}", json={"student_name": None}).status_code
            == 422
        )
        assert (
            client.patch(
                f"/enrollments/{mid}", json={"course": "FastAPI", "fee_paid": 12000}
            ).status_code
            == 422
        )

        # Non-existent ID -> 404
        assert client.patch("/enrollments/9999", json={"fee_paid": 1000}).status_code == 404


# ---------------------------------------------------------------------------
# DELETE /enrollments/{id}: Permanent Removal & Header Preservation
# ---------------------------------------------------------------------------


def test_delete_permanent_and_preserves_header(tmp_path: Path) -> None:
    csv_path = tmp_path / "enrollments.csv"
    with TestClient(create_app(csv_path)) as client:
        created = client.post(
            "/enrollments",
            json={
                "student_name": "Ravi",
                "email": "ravi@example.com",
                "course": "FastAPI",
                "fee_paid": 10000,
            },
        ).json()
        rid = created["enrollment_id"]

        deleted = client.delete(f"/enrollments/{rid}")
        assert deleted.status_code == 204
        assert deleted.text == ""

        # Row removed permanently, header intact
        assert _read_csv_rows(csv_path) == [EXPECTED_HEADER]
        assert client.get(f"/enrollments/{rid}").status_code == 404
        assert client.delete(f"/enrollments/{rid}").status_code == 404
