from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

EXPENSE_API_ROOT = Path(__file__).resolve().parents[1]
if str(EXPENSE_API_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPENSE_API_ROOT))

from main import create_app
from tests.test_expense_service import (
    EXPECTED_APPROVALS,
    EXPECTED_SUMMARY,
    InMemoryExpenseRepository,
)


@pytest.fixture()
def client() -> TestClient:
    """FastAPI TestClient backed by an in-memory copy of the 13 valid rows."""
    records = json.loads(
        (EXPENSE_API_ROOT / "data" / "expenses.json").read_text(encoding="utf-8")
    )
    repo = InMemoryExpenseRepository(records)
    with TestClient(create_app(repository=repo)) as test_client:
        yield test_client


def test_get_expenses_and_approvals_table(client: TestClient) -> None:
    resp = client.get("/expenses")
    assert resp.status_code == 200
    rows = resp.json()
    assert len(rows) == 13
    assert {row["id"]: row["approval"] for row in rows} == EXPECTED_APPROVALS

    # Bonus filter by approval
    mgr = client.get("/expenses?approval=MANAGER_REVIEW")
    assert mgr.status_code == 200
    assert len(mgr.json()) == 5


def test_get_single_expense_boundaries_and_404(client: TestClient) -> None:
    r8 = client.get("/expenses/8")
    assert r8.status_code == 200
    assert r8.json()["approval"] == "MANAGER_REVIEW"

    r7 = client.get("/expenses/7")
    assert r7.status_code == 200
    assert r7.json()["approval"] == "INVALID"

    assert client.get("/expenses/999").status_code == 404


def test_post_summary_put_delete_and_validation_errors(client: TestClient) -> None:
    # Initial summary
    assert client.get("/summary").json() == EXPECTED_SUMMARY

    # POST id=20 -> FINANCE_REVIEW
    created = client.post(
        "/expenses",
        json={
            "id": 20,
            "employee": "Test User",
            "category": "TRAVEL",
            "amount": 60000,
        },
    )
    assert created.status_code == 200
    assert created.json()["approval"] == "FINANCE_REVIEW"

    # Duplicate POST -> 400
    dup = client.post(
        "/expenses",
        json={
            "id": 20,
            "employee": "Test User",
            "category": "TRAVEL",
            "amount": 60000,
        },
    )
    assert dup.status_code == 400

    # Bad amount string -> 422
    bad_str = client.post(
        "/expenses",
        json={"id": 21, "employee": "Bad", "category": "MEALS", "amount": "abc"},
    )
    assert bad_str.status_code == 422

    # Negative amount -> 422 ("greater than 0")
    neg = client.post(
        "/expenses",
        json={"id": 22, "employee": "Neg", "category": "MEALS", "amount": -5},
    )
    assert neg.status_code == 422
    assert any("greater than 0" in err["msg"].lower() for err in neg.json()["detail"])

    # Summary now shows total_claims = 14
    assert client.get("/summary").json()["total_claims"] == 14

    # Bonus PUT update
    updated = client.put(
        "/expenses/20",
        json={
            "employee": "Test User",
            "category": "EQUIPMENT",
            "amount": 5000,
            "status": "PENDING",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["approval"] == "MANAGER_REVIEW"

    # DELETE id=20 -> 200 {"deleted": 20}, second DELETE -> 404
    deleted = client.delete("/expenses/20")
    assert deleted.status_code == 200
    assert deleted.json() == {"deleted": 20}
    assert client.delete("/expenses/20").status_code == 404
