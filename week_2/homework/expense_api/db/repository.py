from __future__ import annotations

from typing import Any

from db.database import get_connection
from model.expense import Expense


def get_all_expenses() -> list[dict[str, Any]]:
    """Return all expense rows ordered by id."""
    sql = "SELECT id, employee, category, amount, status FROM expenses ORDER BY id"
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            return list(cursor.fetchall())


def get_expense(expense_id: int) -> dict[str, Any] | None:
    """Return a single expense dict by id, or None if not found."""
    sql = "SELECT id, employee, category, amount, status FROM expenses WHERE id = %s"
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, (expense_id,))
            return cursor.fetchone()


def add_expense(expense: Expense | dict[str, Any]) -> dict[str, Any]:
    """Insert a new expense row and return the inserted dict."""
    data = expense.model_dump() if isinstance(expense, Expense) else expense
    sql = """
        INSERT INTO expenses (id, employee, category, amount, status)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id, employee, category, amount, status
    """
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                sql,
                (
                    data["id"],
                    data.get("employee"),
                    data["category"],
                    data["amount"],
                    data.get("status", "PENDING"),
                ),
            )
            row = cursor.fetchone()
        conn.commit()
    return dict(row)


def update_expense(
    expense_id: int,
    expense: Expense | dict[str, Any],
) -> dict[str, Any] | None:
    """Update editable fields for an existing expense row and return it, or None."""
    data = expense.model_dump() if isinstance(expense, Expense) else expense
    sql = """
        UPDATE expenses
        SET employee = %s, category = %s, amount = %s, status = %s
        WHERE id = %s
        RETURNING id, employee, category, amount, status
    """
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                sql,
                (
                    data.get("employee"),
                    data["category"],
                    data["amount"],
                    data.get("status", "PENDING"),
                    expense_id,
                ),
            )
            row = cursor.fetchone()
        conn.commit()
    return dict(row) if row is not None else None


def delete_expense(expense_id: int) -> bool:
    """Delete an expense row by id; return True if a row was removed, else False."""
    sql = "DELETE FROM expenses WHERE id = %s"
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, (expense_id,))
            deleted = cursor.rowcount > 0
        conn.commit()
    return deleted


class PostgresExpenseRepository:
    """Repository facade delegating CRUD calls to the PostgreSQL functions."""

    def get_all_expenses(self) -> list[dict[str, Any]]:
        return get_all_expenses()

    def get_expense(self, expense_id: int) -> dict[str, Any] | None:
        return get_expense(expense_id)

    def add_expense(self, expense: dict[str, Any]) -> dict[str, Any]:
        return add_expense(expense)

    def update_expense(
        self, expense_id: int, expense: dict[str, Any]
    ) -> dict[str, Any] | None:
        return update_expense(expense_id, expense)

    def delete_expense(self, expense_id: int) -> bool:
        return delete_expense(expense_id)
