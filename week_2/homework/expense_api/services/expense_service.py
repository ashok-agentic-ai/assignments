from __future__ import annotations

from typing import Any, Protocol

from model.expense import ApprovalStatus, Expense, ExpenseUpdate
from services.exceptions import DuplicateRecordError, RecordNotFoundError

APPROVAL_BUCKETS: tuple[ApprovalStatus, ...] = (
    "AUTO_APPROVE",
    "MANAGER_REVIEW",
    "FINANCE_REVIEW",
    "INVALID",
)


class ExpenseRepositoryProtocol(Protocol):
    """Persistence contract injected into ExpenseService (no SQL/DB coupling)."""

    def get_all_expenses(self) -> list[dict[str, Any]]: ...
    def get_expense(self, expense_id: int) -> dict[str, Any] | None: ...
    def add_expense(self, expense: dict[str, Any]) -> dict[str, Any]: ...
    def update_expense(
        self, expense_id: int, expense: dict[str, Any]
    ) -> dict[str, Any] | None: ...
    def delete_expense(self, expense_id: int) -> bool: ...


def determine_approval(expense: dict[str, Any]) -> str:
    """Return INVALID, FINANCE_REVIEW, MANAGER_REVIEW, or AUTO_APPROVE."""
    employee = expense.get("employee")
    if employee is None or str(employee).strip() == "":
        return "INVALID"

    amount = float(expense.get("amount", 0))
    category = str(expense.get("category", "")).strip().upper()

    if amount > 50000:
        return "FINANCE_REVIEW"
    if amount >= 10000:
        return "MANAGER_REVIEW"
    if category == "EQUIPMENT" and amount >= 5000:
        return "MANAGER_REVIEW"
    return "AUTO_APPROVE"


def with_approval(expense: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of the expense dict with an 'approval' key added."""
    return {**expense, "approval": determine_approval(expense)}


def summarize(expenses: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate total claims, total amount, counts by approval, and sums by category."""
    by_approval: dict[str, int] = {bucket: 0 for bucket in APPROVAL_BUCKETS}
    by_category: dict[str, float] = {}
    total_amount = 0.0

    for expense in expenses:
        amount = float(expense["amount"])
        total_amount += amount

        approval = determine_approval(expense)
        by_approval[approval] = by_approval.get(approval, 0) + 1

        category = str(expense["category"])
        by_category[category] = round(by_category.get(category, 0.0) + amount, 2)

    return {
        "total_claims": len(expenses),
        "total_amount": round(total_amount, 2),
        "by_approval": by_approval,
        "by_category": by_category,
    }


class ExpenseService:
    """Orchestrates expense business rules over an injected repository."""

    def __init__(self, repository: ExpenseRepositoryProtocol) -> None:
        self.repository = repository

    def list_expenses(
        self, approval: ApprovalStatus | None = None
    ) -> list[dict[str, Any]]:
        """Return all expenses with approval attached, optionally filtered by approval."""
        enriched = [with_approval(row) for row in self.repository.get_all_expenses()]
        if approval is not None:
            return [row for row in enriched if row["approval"] == approval]
        return enriched

    def get_expense(self, expense_id: int) -> dict[str, Any]:
        """Return one expense with approval, or raise RecordNotFoundError."""
        row = self.repository.get_expense(expense_id)
        if row is None:
            raise RecordNotFoundError(f"Expense with id={expense_id} not found.")
        return with_approval(row)

    def create_expense(self, expense: Expense) -> dict[str, Any]:
        """Validate uniqueness, save new expense, and return it with approval."""
        if self.repository.get_expense(expense.id) is not None:
            raise DuplicateRecordError(f"Expense with id={expense.id} already exists.")
        saved = self.repository.add_expense(expense.model_dump())
        return with_approval(saved)

    def update_expense(
        self, expense_id: int, payload: ExpenseUpdate
    ) -> dict[str, Any]:
        """Replace editable fields of an existing expense, or raise RecordNotFoundError."""
        updated = self.repository.update_expense(expense_id, payload.model_dump())
        if updated is None:
            raise RecordNotFoundError(f"Expense with id={expense_id} not found.")
        return with_approval(updated)

    def delete_expense(self, expense_id: int) -> int:
        """Delete an expense by ID, or raise RecordNotFoundError if missing."""
        deleted = self.repository.delete_expense(expense_id)
        if not deleted:
            raise RecordNotFoundError(f"Expense with id={expense_id} not found.")
        return expense_id

    def get_summary(self) -> dict[str, Any]:
        """Compute summary statistics across all stored expenses."""
        return summarize(self.repository.get_all_expenses())
