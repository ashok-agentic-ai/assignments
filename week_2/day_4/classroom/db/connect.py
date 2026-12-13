from __future__ import annotations

import os
import sys
from decimal import Decimal
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

CLASSROOM_ROOT = Path(__file__).resolve().parents[1]
if str(CLASSROOM_ROOT) not in sys.path:
    sys.path.insert(0, str(CLASSROOM_ROOT))

from models import Invoice

load_dotenv(Path(__file__).resolve().parent / ".env")
load_dotenv()


def get_connection():
    """Return a new psycopg2 connection using DATABASE_URL from .env."""
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set in environment or .env")
    return psycopg2.connect(url)


def fetch_invoices() -> list[tuple]:
    """Fetch and return all rows from the invoices table."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT invoice_id, vendor, amount, status, approval "
                "FROM invoices ORDER BY invoice_id"
            )
            return cursor.fetchall()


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

    return Invoice(
        invoice_id=row[0],
        vendor=row[1],
        amount=row[2],
        status=row[3],
        approval=row[4],
    )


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
