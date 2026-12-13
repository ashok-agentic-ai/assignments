from typing import Any

from fastapi import FastAPI, HTTPException, status

from models import Invoice
from repository import load_invoices, save_invoices
from service import determine_approval, find_invoice

app = FastAPI(title="Invoice Approval API")


@app.get("/invoices", status_code=status.HTTP_200_OK)
def get_invoices() -> list[dict[str, Any]]:
    """Return all invoices, each enriched with its approval decision."""
    invoices = load_invoices()
    return [ {**invoice, "approval": determine_approval(invoice)} for invoice in invoices ]


@app.get("/invoices/{id}", status_code=status.HTTP_200_OK)
def get_invoice(id: int) -> dict[str, Any]:
    """Return a single invoice with its approval, or 404 if missing."""
    invoices = load_invoices()
    invoice = find_invoice(invoices, id)
    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice with id={id} not found.",
        )
    return {**invoice, "approval": determine_approval(invoice)}


@app.post("/invoices", status_code=status.HTTP_200_OK)
def create_invoice(invoice: Invoice) -> dict[str, Any]:
    """Validate and save a new invoice; return 400 if id already exists."""
    invoices = load_invoices()
    if find_invoice(invoices, invoice.id) is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invoice with id={invoice.id} already exists.",
        )

    new_record = invoice.model_dump()
    invoices.append(new_record)
    save_invoices(invoices)
    return {**new_record, "approval": determine_approval(new_record)}


@app.delete("/invoices/{id}", status_code=status.HTTP_200_OK)
def delete_invoice(id: int) -> dict[str, Any]:
    """Remove an invoice by id and save; return 404 if missing."""
    invoices = load_invoices()
    existing = find_invoice(invoices, id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice with id={id} not found.",
        )

    remaining = [inv for inv in invoices if inv.get("id") != id]
    save_invoices(remaining)
    return {"message": f"Invoice {id} deleted", "deleted": existing}
