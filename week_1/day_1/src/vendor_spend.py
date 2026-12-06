def calculate_vendor_totals(invoices: list[dict]) -> dict[str, int]:
    """Calculate total invoice amount for each vendor."""
    total_by_vendor: dict[str, int] = {}

    for invoice in invoices:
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


def print_vendor_report(
    total_by_vendor: dict[str, int],
    top_vendor: str | None,
    highest_total: int,
) -> None:
    """Print each vendor's total spend and the highest-spending vendor."""
    for vendor, total in total_by_vendor.items():
        print(f"{vendor}: {total}")

    print(f"\nHighest spend vendor: {top_vendor} ({highest_total})")


def main() -> None:
    # The invoice data
    invoices = [
        {"id": "INV-101", "vendor": "ABC Ltd", "amount": 85000},
        {"id": "INV-102", "vendor": "XYZ Corp", "amount": 142500},
        {"id": "INV-103", "vendor": "ABC Ltd", "amount": 550000},
        {"id": "INV-104", "vendor": "Delta Ltd", "amount": 25000},
        {"id": "INV-105", "vendor": "XYZ Corp", "amount": 47500},
        {"id": "INV-106", "vendor": "ABC Ltd", "amount": 120000},
        {"id": "INV-107", "vendor": "ABC Ltd", "amount": 100000},
    ]

    total_by_vendor = calculate_vendor_totals(invoices)
    top_vendor, highest_total = find_top_vendor(total_by_vendor)
    print_vendor_report(total_by_vendor, top_vendor, highest_total)


if __name__ == "__main__":
    main()
