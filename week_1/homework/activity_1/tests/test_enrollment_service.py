from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

HOMEWORK_ROOT = Path(__file__).resolve().parents[2]
if str(HOMEWORK_ROOT) not in sys.path:
    sys.path.insert(0, str(HOMEWORK_ROOT))

from activity_1.dependencies import create_enrollment_service
from activity_1.schemas.enrollment_dto import EnrollmentRecord
from activity_1.services.exceptions import BusinessRuleError, MissingFieldError
from filestore.storage.exceptions import DuplicateRecordError, RecordNotFoundError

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
# Startup Initialization & Persistence Across Restarts
# ---------------------------------------------------------------------------


def test_service_startup_and_restart_persistence(tmp_path: Path) -> None:
    csv_path = tmp_path / "data" / "enrollments.csv"
    assert not csv_path.exists()

    service = create_enrollment_service(csv_path)
    assert csv_path.exists()
    assert _read_csv_rows(csv_path) == [EXPECTED_HEADER]
    assert service.list_enrollments() == []

    first = service.create_enrollment(
        EnrollmentRecord(
            student_name="  Divya  ",
            email="Divya@Example.COM",
            course="FastAPI",
            fee_paid=5000,
        )
    )
    assert first.enrollment_id == 1
    assert first.student_name == "Divya"
    assert first.email == "divya@example.com"
    assert first.status == "Active"

    # Simulated restart: existing CSV and durable counter persist
    restarted = create_enrollment_service(csv_path)
    assert len(restarted.list_enrollments()) == 1
    second = restarted.create_enrollment(
        EnrollmentRecord(
            student_name="Arun",
            email="arun@example.com",
            course="Python",
            fee_paid=12000,
        )
    )
    assert second.enrollment_id == 2


# ---------------------------------------------------------------------------
# Create Validation & Duplicate Email Prevention
# ---------------------------------------------------------------------------


def test_service_create_validation_and_duplicate_email(tmp_path: Path) -> None:
    csv_path = tmp_path / "enrollments.csv"
    service = create_enrollment_service(csv_path)

    arun = service.create_enrollment(
        EnrollmentRecord(
            student_name="Arun",
            email="arun@example.com",
            course="Python",
            fee_paid=12000,
        )
    )
    assert arun.enrollment_id == 1
    before_csv = csv_path.read_text(encoding="utf-8")

    # Missing required fields on create raises MissingFieldError
    with pytest.raises(MissingFieldError):
        service.create_enrollment(EnrollmentRecord(student_name="Incomplete"))

    # Case-insensitive duplicate email rejected without mutating CSV or burning ID
    with pytest.raises(DuplicateRecordError):
        service.create_enrollment(
            EnrollmentRecord(
                student_name="Arun Clone",
                email="ARUN@EXAMPLE.COM",
                course="FastAPI",
                fee_paid=5000,
            )
        )
    assert csv_path.read_text(encoding="utf-8") == before_csv

    # DTO validation checks
    with pytest.raises(ValidationError):
        EnrollmentRecord(
            student_name="   ",
            email="blank@example.com",
            course="FastAPI",
            fee_paid=5000,
        )
    with pytest.raises(ValidationError):
        EnrollmentRecord(
            student_name="Kiran",
            email="invalid-email",
            course="FastAPI",
            fee_paid=5000,
        )
    with pytest.raises(ValidationError):
        EnrollmentRecord(
            student_name="Kiran",
            email="kiran@example.com",
            course="FastAPI",
            fee_paid=10001,  # Exceeds FastAPI max 10000
        )
    with pytest.raises(ValidationError):
        EnrollmentRecord(
            student_name="Kiran",
            email="kiran@example.com",
            course="FastAPI",
            fee_paid=5000.5,  # Non-integer rejected
        )

    # Next valid enrollment gets ID 2 (failed calls did not burn IDs)
    meena = service.create_enrollment(
        EnrollmentRecord(
            student_name="Meena",
            email="meena@example.com",
            course="Playwright",
            fee_paid=15000,
        )
    )
    assert meena.enrollment_id == 2


# ---------------------------------------------------------------------------
# List Filters (AND Logic) & Get by ID
# ---------------------------------------------------------------------------


def test_service_list_filters_and_get_by_id(tmp_path: Path) -> None:
    service = create_enrollment_service(tmp_path / "enrollments.csv")

    service.create_enrollment(
        EnrollmentRecord(
            student_name="Arun Kumar",
            email="arun@example.com",
            course="Python",
            fee_paid=12000,
        )
    )
    service.create_enrollment(
        EnrollmentRecord(
            student_name="Divya Nair",
            email="divya@example.com",
            course="FastAPI",
            fee_paid=5000,
        )
    )
    ravi = service.create_enrollment(
        EnrollmentRecord(
            student_name="Ravi Shankar",
            email="ravi@example.com",
            course="FastAPI",
            fee_paid=10000,
        )
    )
    assert ravi.enrollment_id is not None
    service.patch_enrollment(ravi.enrollment_id, EnrollmentRecord(status="Completed"))

    # Individual filters
    assert len(service.list_enrollments(course="FastAPI")) == 2
    assert len(service.list_enrollments(status="Completed")) == 1
    assert len(service.list_enrollments(search="nair")) == 1

    # Combined AND filters
    active_fastapi = service.list_enrollments(course="FastAPI", status="Active")
    assert [r.student_name for r in active_fastapi] == ["Divya Nair"]

    matched_all = service.list_enrollments(
        course="FastAPI", status="Completed", search="RAVI"
    )
    assert [r.enrollment_id for r in matched_all] == [ravi.enrollment_id]

    # Get by ID
    assert service.get_enrollment(ravi.enrollment_id).email == "ravi@example.com"
    with pytest.raises(RecordNotFoundError):
        service.get_enrollment(9999)


# ---------------------------------------------------------------------------
# PUT (Full Replace), PATCH (Partial Update), Status Transitions & Delete
# ---------------------------------------------------------------------------


def test_service_replace_patch_transitions_and_delete(tmp_path: Path) -> None:
    csv_path = tmp_path / "enrollments.csv"
    service = create_enrollment_service(csv_path)

    divya = service.create_enrollment(
        EnrollmentRecord(
            student_name="Divya",
            email="divya@example.com",
            course="FastAPI",
            fee_paid=5000,
        )
    )
    meena = service.create_enrollment(
        EnrollmentRecord(
            student_name="Meena",
            email="meena@example.com",
            course="Playwright",
            fee_paid=15000,
        )
    )
    assert divya.enrollment_id is not None
    assert meena.enrollment_id is not None

    # PUT: Missing required fields raises MissingFieldError
    with pytest.raises(MissingFieldError):
        service.replace_enrollment(
            divya.enrollment_id,
            EnrollmentRecord(student_name="Divya R", fee_paid=10000),
        )

    # PUT: Completed without full fee rejected by DTO validation
    with pytest.raises(ValidationError):
        EnrollmentRecord(
            student_name="Divya R",
            email="divya@example.com",
            course="FastAPI",
            fee_paid=9000,
            status="Completed",
        )

    # PUT: Colliding email with another student raises DuplicateRecordError
    with pytest.raises(DuplicateRecordError):
        service.replace_enrollment(
            divya.enrollment_id,
            EnrollmentRecord(
                student_name="Divya R",
                email="MEENA@example.com",
                course="FastAPI",
                fee_paid=10000,
                status="Completed",
            ),
        )

    # PUT: Valid full replacement preserves enrollment_id & allows own email
    replaced = service.replace_enrollment(
        divya.enrollment_id,
        EnrollmentRecord(
            student_name="Divya R",
            email="DIVYA@example.com",
            course="FastAPI",
            fee_paid=10000,
            status="Completed",
        ),
    )
    assert replaced.enrollment_id == divya.enrollment_id
    assert replaced.student_name == "Divya R"
    assert replaced.email == "divya@example.com"
    assert replaced.status == "Completed"

    # PATCH: Changing course from Playwright (15000) -> FastAPI (max 10000) fails
    before_csv = csv_path.read_text(encoding="utf-8")
    with pytest.raises(BusinessRuleError, match="exceeds total fee"):
        service.patch_enrollment(meena.enrollment_id, EnrollmentRecord(course="FastAPI"))
    assert csv_path.read_text(encoding="utf-8") == before_csv

    # PATCH: Empty patch leaves record unchanged
    unchanged = service.patch_enrollment(meena.enrollment_id, EnrollmentRecord())
    assert unchanged == meena

    # PATCH: Combined course/fee overpayment and explicit null rejected
    with pytest.raises(ValidationError):
        EnrollmentRecord(course="FastAPI", fee_paid=12000)
    with pytest.raises(ValidationError):
        EnrollmentRecord(student_name=None)

    # PATCH: Valid course switch + adjusted fee + Completed succeeds
    switched = service.patch_enrollment(
        meena.enrollment_id,
        EnrollmentRecord(course="FastAPI", fee_paid=10000, status="Completed"),
    )
    assert switched.course == "FastAPI"
    assert switched.fee_paid == 10000
    assert switched.status == "Completed"
    assert switched.student_name == "Meena"

    # PATCH: Lowering fee_paid on a Completed enrollment fails (Rule 6)
    with pytest.raises(BusinessRuleError, match="full course fee"):
        service.patch_enrollment(meena.enrollment_id, EnrollmentRecord(fee_paid=8000))

    # PATCH: Cancel enrollment, then verify Cancelled is terminal (Rule 7)
    cancelled = service.patch_enrollment(
        meena.enrollment_id, EnrollmentRecord(status="Cancelled")
    )
    assert cancelled.status == "Cancelled"

    with pytest.raises(BusinessRuleError, match="Cancelled"):
        service.patch_enrollment(meena.enrollment_id, EnrollmentRecord(status="Active"))

    with pytest.raises(BusinessRuleError, match="Cancelled"):
        service.replace_enrollment(
            meena.enrollment_id,
            EnrollmentRecord(
                student_name="Meena",
                email="meena@example.com",
                course="FastAPI",
                fee_paid=10000,
                status="Completed",
            ),
        )

    # DELETE: Permanently removes rows and preserves CSV header when empty
    service.delete_enrollment(divya.enrollment_id)
    service.delete_enrollment(meena.enrollment_id)
    assert service.list_enrollments() == []
    assert _read_csv_rows(csv_path) == [EXPECTED_HEADER]

    with pytest.raises(RecordNotFoundError):
        service.delete_enrollment(divya.enrollment_id)
