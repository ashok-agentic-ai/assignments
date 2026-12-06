VENDOR_BUDGET_LIMIT = 500000
CONCENTRATION_RISK_THRESHOLD = 50.0


def validate_invoice(invoice: dict) -> None:
    """Validate invoice amount, raising ValueError for NULL, empty, or negative values."""
    invoice_id = invoice.get("id", "UNKNOWN")
    amount = invoice.get("amount")

    if amount is None:
        raise ValueError(f"{invoice_id}: Amount is NULL (None)")
    if isinstance(amount, str) and amount.strip() == "":
        raise ValueError(f"{invoice_id}: Amount is empty ('')")
    if not isinstance(amount, (int, float)) or isinstance(amount, bool):
        raise ValueError(f"{invoice_id}: Amount must be numeric ({amount!r})")
    if amount < 0:
        raise ValueError(f"{invoice_id}: Amount cannot be negative ({amount})")


def filter_valid_invoices(invoices: list[dict]) -> tuple[list[dict], list[dict]]:
    """Separate valid invoices from invalid ones, recording exception details."""
    valid_invoices: list[dict] = []
    exceptions: list[dict] = []

    for invoice in invoices:
        try:
            if not isinstance(invoice, dict):
                raise TypeError(f"Invoice record must be a dict, got {type(invoice).__name__}")
            if not invoice.get("vendor"):
                raise KeyError(f"{invoice.get('id', 'UNKNOWN')}: Missing vendor name")
            validate_invoice(invoice)
            valid_invoices.append(invoice)
        except (ValueError, KeyError, TypeError) as exc:
            exceptions.append(
                {
                    "id": invoice.get("id", "UNKNOWN") if isinstance(invoice, dict) else "UNKNOWN",
                    "vendor": invoice.get("vendor", "UNKNOWN") if isinstance(invoice, dict) else "UNKNOWN",
                    "amount": invoice.get("amount") if isinstance(invoice, dict) else None,
                    "error": str(exc),
                }
            )

    return valid_invoices, exceptions


def calculate_vendor_totals(invoices: list[dict]) -> dict[str, int]:
    """Calculate total invoice amount for each vendor."""
    total_by_vendor: dict[str, int] = {}

    for invoice in invoices:
        validate_invoice(invoice)
        vendor = invoice["vendor"]
        amount = invoice["amount"]

        if vendor in total_by_vendor:
            total_by_vendor[vendor] += amount
        else:
            total_by_vendor[vendor] = amount

    return total_by_vendor


def find_top_vendor(total_by_vendor: dict[str, int]) -> tuple[str | None, int]:
    """Return the vendor with the highest total spend and its total."""
    top_vendor = None
    highest_total = 0

    for vendor, total in total_by_vendor.items():
        if top_vendor is None or total > highest_total:
            top_vendor = vendor
            highest_total = total

    return top_vendor, highest_total


def find_over_budget_vendors(
    total_by_vendor: dict[str, int],
    budget_limit: int = VENDOR_BUDGET_LIMIT,
) -> dict[str, int]:
    """Business Rule 1: Flag vendors whose total spend exceeds the budget limit."""
    over_budget: dict[str, int] = {}

    for vendor, total in total_by_vendor.items():
        if total > budget_limit:
            over_budget[vendor] = total - budget_limit

    return over_budget


def find_concentration_risks(
    total_by_vendor: dict[str, int],
    threshold_pct: float = CONCENTRATION_RISK_THRESHOLD,
) -> dict[str, float]:
    """Business Rule 2: Flag vendors whose share of total spend exceeds the risk threshold."""
    overall_spend = sum(total_by_vendor.values())
    if overall_spend == 0:
        return {}

    concentration_risks: dict[str, float] = {}
    for vendor, total in total_by_vendor.items():
        share_pct = round((total / overall_spend) * 100, 2)
        if share_pct > threshold_pct:
            concentration_risks[vendor] = share_pct

    return concentration_risks


def print_vendor_report(
    total_by_vendor: dict[str, int],
    top_vendor: str | None,
    highest_total: int,
    over_budget_vendors: dict[str, int],
    concentration_risks: dict[str, float],
    exceptions: list[dict],
) -> None:
    """Print vendor spend totals, business rule findings, and invoice exceptions."""
    print("Vendor Spend Totals:")
    for vendor, total in total_by_vendor.items():
        print(f"  {vendor}: {total}")

    print(f"\nHighest spend vendor: {top_vendor} ({highest_total})")

    print(f"\nBusiness Rule 1 - Over-Budget Vendors (Limit: {VENDOR_BUDGET_LIMIT}):")
    if over_budget_vendors:
        for vendor, overage in over_budget_vendors.items():
            print(f"  {vendor}: exceeded budget by {overage}")
    else:
        print("  None")

    print(
        f"\nBusiness Rule 2 - Vendor Concentration Risk "
        f"(Threshold: >{CONCENTRATION_RISK_THRESHOLD}% of total spend):"
    )
    if concentration_risks:
        for vendor, share_pct in concentration_risks.items():
            print(f"  {vendor}: {share_pct}% of total spend (high concentration risk)")
    else:
        print("  None")

    print("\nInvoice Exceptions:")
    if exceptions:
        for item in exceptions:
            print(f"  {item['error']}")
    else:
        print("  None")


def main() -> None:
    # The invoice data (including NULL, negative, and empty amount exception cases)
    invoices = [
        {"id": "INV-101", "vendor": "ABC Ltd", "amount": 85000},
        {"id": "INV-102", "vendor": "XYZ Corp", "amount": 142500},
        {"id": "INV-103", "vendor": "ABC Ltd", "amount": 550000},
        {"id": "INV-104", "vendor": "Delta Ltd", "amount": 25000},
        {"id": "INV-105", "vendor": "XYZ Corp", "amount": 47500},
        {"id": "INV-106", "vendor": "ABC Ltd", "amount": 120000},
        {"id": "INV-107", "vendor": "Delta Ltd", "amount": None},
        {"id": "INV-108", "vendor": "XYZ Corp", "amount": -15000},
        {"id": "INV-109", "vendor": "ABC Ltd", "amount": ""},
    ]

    try:
        valid_invoices, exceptions = filter_valid_invoices(invoices)
        total_by_vendor = calculate_vendor_totals(valid_invoices)
        top_vendor, highest_total = find_top_vendor(total_by_vendor)
        over_budget_vendors = find_over_budget_vendors(total_by_vendor)
        concentration_risks = find_concentration_risks(total_by_vendor)

        print_vendor_report(
            total_by_vendor,
            top_vendor,
            highest_total,
            over_budget_vendors,
            concentration_risks,
            exceptions,
        )
    except (ValueError, KeyError, TypeError) as exc:
        print(f"Data error while processing vendor spend: {exc}")
    except Exception as exc:
        print(f"Unexpected error while generating vendor spend report: {exc}")


if __name__ == "__main__":
    main()
