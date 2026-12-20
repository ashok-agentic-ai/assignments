from typing import Any

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from models import Invoice, InvoicePatch
from service import (
    add_invoice,
    get_all_invoices,
    get_invoice_by_id,
    modify_invoice,
    patch_invoice,
    remove_invoice,
)

app = FastAPI(title="Invoice Approval API")
app.add_middleware(
CORSMiddleware,
allow_origins=["*"],
allow_methods=["*"],
allow_headers=["*"],
)

@app.get("/invoices", status_code=status.HTTP_200_OK)
def get_invoices() -> list[dict[str, Any]]:
    """Return all invoices, each enriched with its approval decision."""
    return get_all_invoices()


@app.get("/invoices/{id}", status_code=status.HTTP_200_OK)
def get_invoice(id: int) -> dict[str, Any]:
    """Return a single invoice with its approval, or 404 if missing."""
    invoice = get_invoice_by_id(id)
    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice with id={id} not found.",
        )
    return invoice


@app.post("/invoices", status_code=status.HTTP_200_OK)
def create_invoice(invoice: Invoice) -> dict[str, Any]:
    """Validate and save a new invoice; return 400 if id already exists."""
    try:
        return add_invoice(invoice)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@app.put("/invoices/{id}", status_code=status.HTTP_200_OK)
def replace_invoice(id: int, invoice: Invoice) -> dict[str, Any]:
    """Replace all fields of an existing invoice (preserving id); return 404 if missing."""
    updated = modify_invoice(id, invoice)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice with id={id} not found.",
        )
    return updated


@app.patch("/invoices/{id}", status_code=status.HTTP_200_OK)
def update_invoice_partial(id: int, payload: InvoicePatch) -> dict[str, Any]:
    """Partially update an existing invoice; return 404 if missing."""
    updates = payload.model_dump(exclude_unset=True)
    updated = patch_invoice(id, updates)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice with id={id} not found.",
        )
    return updated


@app.delete("/invoices/{id}", status_code=status.HTTP_200_OK)
def delete_invoice(id: int) -> dict[str, Any]:
    """Remove an invoice by id and save; return 404 if missing."""
    deleted = remove_invoice(id)
    if deleted is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice with id={id} not found.",
        )
    return {"message": f"Invoice {id} deleted", "deleted": deleted}
