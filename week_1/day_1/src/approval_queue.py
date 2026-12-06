APPROVED_VENDORS = {"ABC Ltd", "XYZ Corp", "Delta Ltd"}


def is_approved_vendor(
    vendor: str,
    approved_vendors: set[str] = APPROVED_VENDORS,
) -> bool:
    """Return True if the vendor is on the approved vendor list."""
    return vendor in approved_vendors


def get_approver(
    amount: int,
    vendor: str | None = None,
    approved_vendors: set[str] = APPROVED_VENDORS,
) -> str:
    """Return the required approver based on vendor approval status and invoice amount."""
    if vendor is not None and not is_approved_vendor(vendor, approved_vendors):
        return "Vendor Compliance (Unapproved Vendor)"

    if amount > 500000:
        return "Finance Controller"
    elif amount > 100000:
        return "Manager"
    else:
        return "Standard Process"


def process_approval_queue(
    invoices: list[dict],
    approved_vendors: set[str] = APPROVED_VENDORS,
) -> tuple[list[str], list[str]]:
    """Assign vendor approval status and approver to each invoice.

    Returns a tuple of (escalated_invoice_ids, unapproved_vendor_invoice_ids).
    """
    escalated: list[str] = []
    unapproved_vendor_invoices: list[str] = []

    for invoice in invoices:
        vendor = invoice["vendor"]
        vendor_approved = is_approved_vendor(vendor, approved_vendors)
        approver = get_approver(invoice["amount"], vendor, approved_vendors)

        invoice["vendor_approved"] = vendor_approved
        invoice["approver"] = approver

        if not vendor_approved:
            unapproved_vendor_invoices.append(invoice["id"])

        if approver != "Standard Process":
            escalated.append(invoice["id"])

    return escalated, unapproved_vendor_invoices


def print_approval_summary(
    invoices: list[dict],
    escalated: list[str],
    unapproved_vendor_invoices: list[str],
) -> None:
    """Print each invoice's approver, escalated invoices, and unapproved vendor flags."""
    for invoice in invoices:
        status = "Approved Vendor" if invoice["vendor_approved"] else "Unapproved Vendor"
        print(f"{invoice['id']} ({invoice['vendor']} - {status}) -> {invoice['approver']}")

    print(f"\nEscalated invoices: {escalated}")
    print(f"Total escalated: {len(escalated)}")

    print(f"\nUnapproved vendor invoices: {unapproved_vendor_invoices}")
    print(f"Total unapproved vendor invoices: {len(unapproved_vendor_invoices)}")


def main() -> None:
    # The invoice data (including an invoice from an unapproved vendor)
    invoices = [
        {"id": "INV-101", "vendor": "ABC Ltd", "amount": 85000},
        {"id": "INV-102", "vendor": "XYZ Corp", "amount": 142500},
        {"id": "INV-103", "vendor": "ABC Ltd", "amount": 550000},
        {"id": "INV-104", "vendor": "Delta Ltd", "amount": 25000},
        {"id": "INV-105", "vendor": "XYZ Corp", "amount": 47500},
        {"id": "INV-106", "vendor": "ABC Ltd", "amount": 120000},
        {"id": "INV-107", "vendor": "Omega Supplies", "amount": 45000},
    ]

    escalated, unapproved_vendor_invoices = process_approval_queue(invoices)
    print_approval_summary(invoices, escalated, unapproved_vendor_invoices)


if __name__ == "__main__":
    main()
