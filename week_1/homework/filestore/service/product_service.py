from typing import Any
from storage import CSVRepository, ValidationError, parse_bool


def validate_product(record: dict[str, Any]) -> None:
    if not str(record.get("name", "")).strip():
        raise ValidationError("Product name cannot be empty.")
    if not isinstance(record.get("price"), (int, float)) or record["price"] < 0:
        raise ValidationError("Price must be a non-negative number.")
    if not isinstance(record.get("in_stock"), bool):
        raise ValidationError("in_stock must be a boolean.")


def create_product_repo() -> CSVRepository:
    return CSVRepository(
        file_path="data/products.csv",
        fieldnames=["id", "name", "price", "in_stock"],
        schema={
            "id": int,
            "name": str,
            "price": float,
            "in_stock": parse_bool,
        },
        validator=validate_product,
    )