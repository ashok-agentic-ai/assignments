from typing import Any

from models import Invoice
import repository


def determine_approval(invoice: Invoice | dict[str, Any]) -> str:
    """Return the approval routing string for an invoice."""
    if isinstance(invoice, Invoice):
        vendor = invoice.vendor
        amount = invoice.amount
    else:
        vendor = invoice.get("vendor")
        amount = invoice.get("amount", 0)

    if vendor is None or str(vendor).strip() == "":
        return "INVALID"
    if amount > 100000:
        return "FINANCE_REVIEW"
    if amount >= 25000:
        return "MANAGER_REVIEW"
    return "STANDARD"


def get_all_invoices() -> list[dict[str, Any]]:
    """Return all invoices enriched with their approval decision."""
    return [
        {**invoice, "approval": determine_approval(invoice)}
        for invoice in repository.load_invoices()
    ]


def get_invoice_by_id(invoice_id: int) -> dict[str, Any] | None:
    """Return one invoice enriched with its approval decision, or None if missing."""
    invoice = repository.read_invoice(invoice_id)
    if invoice is None:
        return None
    return {**invoice, "approval": determine_approval(invoice)}


def add_invoice(invoice: Invoice) -> dict[str, Any]:
    """Validate uniqueness, persist a new invoice, and return it with its approval."""
    if repository.read_invoice(invoice.id) is not None:
        raise ValueError(f"Invoice with id={invoice.id} already exists.")

    saved = repository.create_invoice(invoice.model_dump())
    return {**saved, "approval": determine_approval(saved)}


def modify_invoice(invoice_id: int, invoice: Invoice) -> dict[str, Any] | None:
    """Replace an existing invoice (preserving invoice_id) and return it with approval."""
    payload = {**invoice.model_dump(), "id": invoice_id}
    updated = repository.update_invoice(invoice_id, payload)
    if updated is None:
        return None
    return {**updated, "approval": determine_approval(updated)}


def patch_invoice(
    invoice_id: int,
    updates: dict[str, Any],
) -> dict[str, Any] | None:
    """Partially update an existing invoice and return it with its approval."""
    existing = repository.read_invoice(invoice_id)
    if existing is None:
        return None

    merged = {**existing, **updates, "id": invoice_id}
    validated = Invoice.model_validate(merged)
    updated = repository.update_invoice(invoice_id, validated.model_dump())
    if updated is None:
        return None
    return {**updated, "approval": determine_approval(updated)}


def remove_invoice(invoice_id: int) -> dict[str, Any] | None:
    """Delete an invoice by id and return the deleted record, or None if missing."""
    return repository.delete_invoice(invoice_id)
