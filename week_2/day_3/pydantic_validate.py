from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

DEFAULT_PRODUCTS_JSON = Path(__file__).parent / "data" / "products.json"


class ProductListing(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    
    product_id: int = Field(gt=0, description="Positive product ID")
    amount: int = Field(gt=0, description="Price/amount must be greater than 0")
    quantity: int = Field(ge=0, description="Stock quantity cannot be negative")
    rating: int | None = Field(
        default=None, ge=1, le=5, description="Optional rating from 1 to 5"
    )
    description: str = Field(min_length=1, description="Non-empty product description")

def validate_products_from_json(json_path: Path = DEFAULT_PRODUCTS_JSON) -> None:
    """Read product rows from JSON, validate each row, and print results/errors."""
    with json_path.open("r", encoding="utf-8") as file:
        rows = json.load(file)

    valid_count = 0
    invalid_count = 0

    print(f"=== VALIDATING JSON FILE: {json_path.name} ===")
    for idx, row in enumerate(rows, start=1):
        try:
            product = ProductListing.model_validate(row)
            valid_count += 1
            print(f"[VALID]   Row {idx}: {product.model_dump()}")
        except ValidationError as exc:
            errors = [
                f"{'.'.join(str(part) for part in err['loc'])}: {err['msg']}"
                for err in exc.errors()
            ]
            print(f"[INVALID] Row {idx}: {row}")
            for err_msg in errors:
                print(f"            -> {err_msg}")

    print(
        f"\nSummary: Total={len(rows)} | Valid={valid_count} | Invalid={invalid_count}"
    )

def read_products_from_json(json_path: Path = DEFAULT_PRODUCTS_JSON) -> None:
    """Read product rows from JSON, validate each row, and print results/errors."""

    with json_path.open("r", encoding="utf-8") as file:
        rows = json.load(file)

    for idx, row in enumerate(rows, start=1):
        try:
            product = ProductListing.model_validate(row)
            print(f"[VALID]  => Row {idx}: {product.model_dump()}")
        except ValidationError as exc:
            errors = [
                f"{'.'.join(str(part) for part in err['loc'])}: {err['msg']}"
                for err in exc.errors()
            ]
            print(f"[INVALID] => Row {idx}: {row}")
            for err_msg in errors:
                print(f"            -> {err_msg}")

if __name__ == "__main__":
    read_products_from_json()
