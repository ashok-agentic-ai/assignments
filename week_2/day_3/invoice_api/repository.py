import json
from pathlib import Path
from typing import Any

DATA_FILE: Path = Path(__file__).parent / "data" / "invoices.json"


def load_invoices() -> list[dict[str, Any]]:
    """Read data/invoices.json and return a list of dicts, or [] if missing."""
    if not DATA_FILE.exists():
        return []

    with open(DATA_FILE, mode="r", encoding="utf-8") as file:
        return json.load(file)


def write_invoices(invoices: list[dict[str, Any]]) -> None:
    """Write the list of invoice dicts to data/invoices.json with indent=2."""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, mode="w", encoding="utf-8") as file:
        json.dump(invoices, file, indent=2)


def read_invoice(invoice_id: int) -> dict[str, Any] | None:
    """Return a single invoice dict matching invoice_id, or None if not found."""
    for invoice in load_invoices():
        if invoice.get("id") == invoice_id:
            return invoice
    return None


def create_invoice(invoice: dict[str, Any]) -> dict[str, Any]:
    """Append a new invoice dict to storage and persist."""
    invoices = load_invoices()
    invoices.append(invoice)
    write_invoices(invoices)
    return invoice


def update_invoice(
    invoice_id: int,
    updated_invoice: dict[str, Any],
) -> dict[str, Any] | None:
    """Replace an existing invoice dict matching invoice_id and persist, or return None."""
    invoices = load_invoices()
    for idx, invoice in enumerate(invoices):
        if invoice.get("id") == invoice_id:
            invoices[idx] = updated_invoice
            write_invoices(invoices)
            return updated_invoice
    return None


def delete_invoice(invoice_id: int) -> dict[str, Any] | None:
    """Delete an invoice dict matching invoice_id and persist, or return None."""
    invoices = load_invoices()
    remaining: list[dict[str, Any]] = []
    deleted: dict[str, Any] | None = None

    for invoice in invoices:
        if invoice.get("id") == invoice_id and deleted is None:
            deleted = invoice
        else:
            remaining.append(invoice)

    if deleted is None:
        return None

    write_invoices(remaining)
    return deleted
