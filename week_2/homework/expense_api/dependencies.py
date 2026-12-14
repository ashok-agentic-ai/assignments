from __future__ import annotations

from fastapi import Request

from db.repository import PostgresExpenseRepository
from services.expense_service import ExpenseRepositoryProtocol, ExpenseService


def create_expense_service(
    repository: ExpenseRepositoryProtocol | None = None,
) -> ExpenseService:
    """Build an ExpenseService backed by PostgreSQL (or an injected repository)."""
    repo = repository if repository is not None else PostgresExpenseRepository()
    return ExpenseService(repository=repo)


def get_expense_service(request: Request) -> ExpenseService:
    """FastAPI dependency returning the app-scoped ExpenseService."""
    return request.app.state.expense_service
