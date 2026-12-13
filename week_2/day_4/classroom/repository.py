from decimal import Decimal
from typing import Any

from database import get_connection
from models import Invoice

_COLUMNS = ("invoice_id", "vendor", "amount", "status", "approval")

def create_invoice(invoice: Invoice | dict[str, Any]) -> dict[str, Any]:
    """Insert an invoice (model or dict) into PostgreSQL and return the saved dict."""
    validated = (
        invoice if isinstance(invoice, Invoice) else Invoice.model_validate(invoice)
    )
    saved = insert_invoice(validated)
    return saved.model_dump()

def read_invoice(invoice_id: str) -> dict[str, Any] | None:
    """Fetch a single invoice by invoice_id from PostgreSQL, or return None."""
    sql = """
        SELECT invoice_id, vendor, amount, status, approval
        FROM invoices
        WHERE invoice_id = %s
    """
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, (str(invoice_id),))
            row = cursor.fetchone()

    return _row_to_dict(row) if row is not None else None

def _row_to_dict(row: tuple[Any, ...]) -> dict[str, Any]:
    """Convert a database tuple row into an invoice dictionary."""
    return dict(zip(_COLUMNS, row))


def fetch_invoices() -> list[tuple[Any, ...]]:
    """Fetch and return all raw rows from the invoices table."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT invoice_id, vendor, amount, status, approval "
                "FROM invoices ORDER BY invoice_id"
            )
            return cursor.fetchall()


def load_invoices() -> list[dict[str, Any]]:
    """Fetch all invoices from PostgreSQL and return them as a list of dicts."""
    return [_row_to_dict(row) for row in fetch_invoices()]


def insert_invoice(invoice: Invoice) -> Invoice:
    """Insert a validated Invoice record into the invoices table and return it."""
    sql = """
        INSERT INTO invoices (invoice_id, vendor, amount, status, approval)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING invoice_id, vendor, amount, status, approval
    """
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                sql,
                (
                    invoice.invoice_id,
                    invoice.vendor,
                    invoice.amount,
                    invoice.status,
                    invoice.approval,
                ),
            )
            row = cursor.fetchone()

    return Invoice(**_row_to_dict(row))


def update_invoice(
    invoice_id: str,
    updated_invoice: Invoice | dict[str, Any],
) -> dict[str, Any] | None:
    """Update an existing invoice by invoice_id in PostgreSQL and return the updated dict, or None."""
    data = (
        updated_invoice.model_dump()
        if isinstance(updated_invoice, Invoice)
        else updated_invoice
    )
    validated = Invoice.model_validate({**data, "invoice_id": str(invoice_id)})

    sql = """
        UPDATE invoices
        SET vendor = %s, amount = %s, status = %s, approval = %s
        WHERE invoice_id = %s
        RETURNING invoice_id, vendor, amount, status, approval
    """
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                sql,
                (
                    validated.vendor,
                    validated.amount,
                    validated.status,
                    validated.approval,
                    validated.invoice_id,
                ),
            )
            row = cursor.fetchone()

    return _row_to_dict(row) if row is not None else None


def delete_invoice(invoice_id: str) -> dict[str, Any] | None:
    """Delete an invoice by invoice_id from PostgreSQL and return the deleted dict, or None."""
    sql = """
        DELETE FROM invoices
        WHERE invoice_id = %s
        RETURNING invoice_id, vendor, amount, status, approval
    """
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, (str(invoice_id),))
            row = cursor.fetchone()

    return _row_to_dict(row) if row is not None else None


if __name__ == "__main__":
    sample = Invoice(
        invoice_id="INV-101",
        vendor="ABC Ltd",
        amount=Decimal("85000.00"),
        status="PENDING",
        approval="MANAGER_REVIEW",
    )
    inserted = insert_invoice(sample)
    print(f"Inserted: {inserted.model_dump()}")

    for row in fetch_invoices():
        print(row)
