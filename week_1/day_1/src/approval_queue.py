def get_approver(amount: int) -> str:
    """Return the required approver based on the invoice amount."""
    if amount > 500000:
        return "Finance Controller"
    elif amount > 100000:
        return "Manager"
    else:
        return "Standard Process"


def process_approval_queue(invoices: list[dict]) -> list[str]:
    """Assign an approver to each invoice and return IDs of escalated invoices."""
    escalated = []

    for invoice in invoices:
        approver = get_approver(invoice["amount"])
        invoice["approver"] = approver

        if approver != "Standard Process":
            escalated.append(invoice["id"])

    return escalated


def print_approval_summary(invoices: list[dict], escalated: list[str]) -> None:
    """Print each invoice's approver and the escalated summary."""
    for invoice in invoices:
        print(f"{invoice['id']} -> {invoice['approver']}")

    print(f"\nEscalated invoices: {escalated}")
    print(f"Total escalated: {len(escalated)}")


def main() -> None:
    # The invoice data
    invoices = [
        {"id": "INV-101", "vendor": "ABC Ltd", "amount": 850000},
        {"id": "INV-102", "vendor": "XYZ Corp", "amount": 142500},
        {"id": "INV-103", "vendor": "ABC Ltd", "amount": 550000},
        {"id": "INV-104", "vendor": "Delta Ltd", "amount": 25000},
        {"id": "INV-105", "vendor": "XYZ Corp", "amount": 47500},
        {"id": "INV-106", "vendor": "ABC Ltd", "amount": 120000},
    ]

    escalated = process_approval_queue(invoices)
    print_approval_summary(invoices, escalated)


if __name__ == "__main__":
    main()
