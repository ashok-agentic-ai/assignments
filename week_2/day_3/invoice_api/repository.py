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


def save_invoices(invoices: list[dict[str, Any]]) -> None:
    """Write the list of invoice dicts to data/invoices.json with indent=2."""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, mode="w", encoding="utf-8") as file:
        json.dump(invoices, file, indent=2)
