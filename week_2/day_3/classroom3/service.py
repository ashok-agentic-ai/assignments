import json
from pathlib import Path
from pydantic import ValidationError
from models import Address, Invoice

DEFAULT_INVOICES_JSON = Path(__file__).parent / "data" / "invoices.json"

def load_valid_invoices(json_path: Path = DEFAULT_INVOICES_JSON) -> list[Invoice]:
    """Load and validate invoices from JSON, skipping records that fail validation."""
    with json_path.open("r", encoding="utf-8") as file:
        rows = json.load(file)

    invoices: list[Invoice] = []
    for row in rows:
        try:
            invoices.append(Invoice.model_validate(row))
        except ValidationError:
            print(ValidationError.title)
            continue

    return invoices


def get_address_by_invoice_id(
    invoice_id: str,
) -> Address | None:
    """Return the Address model for the given invoice_id, or None if not found."""
    json_path: Path = DEFAULT_INVOICES_JSON

    target_id = invoice_id.strip().upper()
    for invoice in load_valid_invoices(json_path):
        if invoice.invoice_id.upper() == target_id:
            return invoice.address
    return None


def append_invoice(
    invoice: Invoice | dict,
    json_path: Path = DEFAULT_INVOICES_JSON,
) -> Invoice:
    """Validate and append a new Invoice record to the JSON file."""
    validated = (
        invoice if isinstance(invoice, Invoice) else Invoice.model_validate(invoice)
    )

    if json_path.exists():
        with json_path.open("r", encoding="utf-8") as file:
            rows = json.load(file)
    else:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        rows = []

    target_id = validated.invoice_id.upper()
    if any(str(row.get("invoice_id", "")).strip().upper() == target_id for row in rows):
        raise ValueError(f"Invoice '{validated.invoice_id}' already exists.")

    rows.append(validated.model_dump(mode="json"))

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(rows, file, indent=4)

    return validated


if __name__ == "__main__":
    for test_id in ("INV-102", "INV-104", "INV-999"):
        address = get_address_by_invoice_id(test_id)
        if address:
            print(f"{test_id} -> {address.model_dump()}")
        else:
            print(f"{test_id} -> Not found (or invalid invoice record)")
