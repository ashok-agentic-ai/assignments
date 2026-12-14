from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

EXPENSE_API_ROOT = Path(__file__).resolve().parents[1]
if str(EXPENSE_API_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPENSE_API_ROOT))

from etl.load_csv import load_csv_to_json
from model.expense import Expense, ExpenseUpdate
from services.exceptions import DuplicateRecordError, RecordNotFoundError
from services.expense_service import (
    ExpenseService,
    determine_approval,
    summarize,
    with_approval,
)

EXPECTED_APPROVALS = {
    1: "AUTO_APPROVE",
    2: "AUTO_APPROVE",
    3: "MANAGER_REVIEW",
    4: "MANAGER_REVIEW",
    5: "FINANCE_REVIEW",
    6: "AUTO_APPROVE",
    7: "INVALID",
    8: "MANAGER_REVIEW",
    11: "FINANCE_REVIEW",
    12: "AUTO_APPROVE",
    13: "AUTO_APPROVE",
    14: "MANAGER_REVIEW",
    15: "MANAGER_REVIEW",
}

EXPECTED_SUMMARY = {
    "total_claims": 13,
    "total_amount": 240550.48,
    "by_approval": {
        "AUTO_APPROVE": 5,
        "MANAGER_REVIEW": 5,
        "FINANCE_REVIEW": 2,
        "INVALID": 1,
    },
    "by_category": {
        "TRAVEL": 71200.0,
        "MEALS": 2350.5,
        "EQUIPMENT": 96999.99,
        "TRAINING": 69999.99,
    },
}


class InMemoryExpenseRepository:
    """In-memory implementation of ExpenseRepositoryProtocol for fast unit tests."""

    def __init__(self, initial_rows: list[dict[str, Any]]) -> None:
        self._rows: dict[int, dict[str, Any]] = {
            row["id"]: dict(row) for row in initial_rows
        }

    def get_all_expenses(self) -> list[dict[str, Any]]:
        return [dict(self._rows[k]) for k in sorted(self._rows)]

    def get_expense(self, expense_id: int) -> dict[str, Any] | None:
        row = self._rows.get(expense_id)
        return dict(row) if row is not None else None

    def add_expense(self, expense: dict[str, Any]) -> dict[str, Any]:
        self._rows[expense["id"]] = dict(expense)
        return dict(expense)

    def update_expense(
        self, expense_id: int, expense: dict[str, Any]
    ) -> dict[str, Any] | None:
        if expense_id not in self._rows:
            return None
        updated = {**expense, "id": expense_id}
        self._rows[expense_id] = updated
        return dict(updated)

    def delete_expense(self, expense_id: int) -> bool:
        return self._rows.pop(expense_id, None) is not None


def test_load_csv_skips_3_bad_rows_and_keeps_null_employee(tmp_path: Path) -> None:
    csv_path = EXPENSE_API_ROOT / "data" / "expenses.csv"
    out_json = tmp_path / "expenses.json"

    loaded, skipped = load_csv_to_json(csv_path, out_json)
    assert len(loaded) == 13
    assert skipped == ["9", "10", "5"]

    written = json.loads(out_json.read_text(encoding="utf-8"))
    assert len(written) == 13
    by_id = {row["id"]: row for row in written}
    assert by_id[7]["employee"] is None
    assert 9 not in by_id and 10 not in by_id
    assert by_id[5]["amount"] == 52000.0  # Kept FIRST occurrence of id=5


def test_expense_pydantic_model_validations() -> None:
    valid = Expense(id=1, employee="Asha", category="TRAVEL", amount="4200")
    assert valid.amount == 4200.0
    assert valid.status == "PENDING"

    with pytest.raises(ValidationError):
        Expense(id=2, category="MEALS", amount="abc")

    with pytest.raises(ValidationError, match="greater than 0"):
        Expense(id=3, category="MEALS", amount=-5)


def test_service_rules_and_summary_on_13_loaded_records() -> None:
    json_path = EXPENSE_API_ROOT / "data" / "expenses.json"
    records = json.loads(json_path.read_text(encoding="utf-8"))

    actual = {row["id"]: determine_approval(row) for row in records}
    assert actual == EXPECTED_APPROVALS

    # Verify with_approval does not mutate input dict
    sample = dict(records[0])
    enriched = with_approval(sample)
    assert "approval" not in sample
    assert enriched["approval"] == "AUTO_APPROVE"

    assert summarize(records) == EXPECTED_SUMMARY


def test_expense_service_crud_and_filters() -> None:
    records = json.loads(
        (EXPENSE_API_ROOT / "data" / "expenses.json").read_text(encoding="utf-8")
    )
    service = ExpenseService(InMemoryExpenseRepository(records))

    assert len(service.list_expenses()) == 13
    assert len(service.list_expenses(approval="MANAGER_REVIEW")) == 5
    assert service.get_expense(8)["approval"] == "MANAGER_REVIEW"
    assert service.get_expense(7)["approval"] == "INVALID"

    with pytest.raises(RecordNotFoundError):
        service.get_expense(999)

    created = service.create_expense(
        Expense(id=20, employee="Test User", category="TRAVEL", amount=60000)
    )
    assert created["approval"] == "FINANCE_REVIEW"
    assert service.get_summary()["total_claims"] == 14

    with pytest.raises(DuplicateRecordError):
        service.create_expense(
            Expense(id=20, employee="Test User", category="TRAVEL", amount=60000)
        )

    updated = service.update_expense(
        20,
        ExpenseUpdate(employee="Test User", category="MEALS", amount=1500, status="PENDING"),
    )
    assert updated["approval"] == "AUTO_APPROVE"

    assert service.delete_expense(20) == 20
    with pytest.raises(RecordNotFoundError):
        service.delete_expense(20)
