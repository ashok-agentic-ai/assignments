from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, status

from dependencies import get_expense_service
from model.expense import ApprovalStatus, Expense, ExpenseUpdate
from services.expense_service import ExpenseService

router = APIRouter(tags=["Expenses"])


@router.get("/expenses", status_code=status.HTTP_200_OK)
def get_expenses(
    approval: ApprovalStatus | None = Query(
        default=None,
        description="Optional filter by computed approval status",
    ),
    service: ExpenseService = Depends(get_expense_service),
) -> list[dict[str, Any]]:
    """Return all expenses enriched with their computed approval."""
    return service.list_expenses(approval=approval)


@router.get("/expenses/{expense_id}", status_code=status.HTTP_200_OK)
def get_expense(
    expense_id: int,
    service: ExpenseService = Depends(get_expense_service),
) -> dict[str, Any]:
    """Return a single expense with its approval, or 404 if missing."""
    return service.get_expense(expense_id)


@router.post("/expenses", status_code=status.HTTP_200_OK)
def create_expense(
    expense: Expense,
    service: ExpenseService = Depends(get_expense_service),
) -> dict[str, Any]:
    """Save a new expense and return it with its approval; 400 if id already exists."""
    return service.create_expense(expense)


@router.put("/expenses/{expense_id}", status_code=status.HTTP_200_OK)
def update_expense(
    expense_id: int,
    payload: ExpenseUpdate,
    service: ExpenseService = Depends(get_expense_service),
) -> dict[str, Any]:
    """Replace editable fields of an existing expense; return 404 if missing."""
    return service.update_expense(expense_id, payload)


@router.delete("/expenses/{expense_id}", status_code=status.HTTP_200_OK)
def delete_expense(
    expense_id: int,
    service: ExpenseService = Depends(get_expense_service),
) -> dict[str, int]:
    """Delete an expense by ID and return {'deleted': id}, or 404 if missing."""
    deleted_id = service.delete_expense(expense_id)
    return {"deleted": deleted_id}


@router.get("/summary", status_code=status.HTTP_200_OK)
def get_summary(
    service: ExpenseService = Depends(get_expense_service),
) -> dict[str, Any]:
    """Return aggregate summary counts and totals across all expenses."""
    return service.get_summary()
