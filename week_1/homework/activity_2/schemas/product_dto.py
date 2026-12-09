from __future__ import annotations

import math
from decimal import Decimal
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    field_validator,
    model_validator,
)


def _validate_unit_price(value: Any, *, allow_str: bool) -> float:
    """Validate unit_price > 0 with up to 2 decimal places, rejecting booleans."""
    if isinstance(value, bool):
        raise ValueError("unit_price must be a number, not a boolean.")
    if not allow_str and not isinstance(value, (int, float)):
        raise ValueError("unit_price must be a number.")
    try:
        numeric = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("unit_price must be a valid number.") from exc

    if not math.isfinite(numeric) or numeric <= 0:
        raise ValueError("unit_price must be greater than 0.")

    normalized = Decimal(str(numeric)).normalize()
    exponent = normalized.as_tuple().exponent
    if isinstance(exponent, int) and exponent < -2:
        raise ValueError("unit_price allows at most two decimal places.")
    return numeric


class ProductRecord(BaseModel):
    """Persistence model matching exact inventory.csv header order."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    product_id: int = Field(gt=0)
    product_name: str = Field(min_length=1)
    category: str = Field(min_length=1)
    unit_price: float = Field(gt=0)
    quantity: int = Field(ge=0)
    reorder_level: int = Field(ge=0)

    @field_validator("unit_price", mode="before")
    @classmethod
    def validate_price(cls, value: Any) -> float:
        return _validate_unit_price(value, allow_str=True)


class ProductCreate(BaseModel):
    """POST /products request body."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    product_name: str = Field(min_length=1)
    category: str = Field(min_length=1)
    unit_price: float = Field(gt=0)
    quantity: StrictInt = Field(ge=0)
    reorder_level: StrictInt = Field(ge=0)

    @field_validator("unit_price", mode="before")
    @classmethod
    def validate_price(cls, value: Any) -> float:
        return _validate_unit_price(value, allow_str=False)


class ProductReplace(BaseModel):
    """PUT /products/{product_id} request body requiring all 5 editable fields."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    product_name: str = Field(min_length=1)
    category: str = Field(min_length=1)
    unit_price: float = Field(gt=0)
    quantity: StrictInt = Field(ge=0)
    reorder_level: StrictInt = Field(ge=0)

    @field_validator("unit_price", mode="before")
    @classmethod
    def validate_price(cls, value: Any) -> float:
        return _validate_unit_price(value, allow_str=False)


class ProductPatch(BaseModel):
    """PATCH /products/{product_id} request body allowing partial updates."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    product_name: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, min_length=1)
    unit_price: float | None = Field(default=None, gt=0)
    quantity: StrictInt | None = Field(default=None, ge=0)
    reorder_level: StrictInt | None = Field(default=None, ge=0)

    @field_validator("unit_price", mode="before")
    @classmethod
    def validate_price(cls, value: Any) -> float | None:
        if value is None:
            return None
        return _validate_unit_price(value, allow_str=False)

    @model_validator(mode="after")
    def reject_explicit_nulls(self) -> "ProductPatch":
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"Field '{field_name}' cannot be null.")
        return self


class StockAdjustmentRequest(BaseModel):
    """POST /products/{product_id}/sell and /restock request body."""

    model_config = ConfigDict(extra="forbid")

    quantity: StrictInt = Field(gt=0)


class ProductResponse(BaseModel):
    """Standard product response matching inventory.csv fields."""

    model_config = ConfigDict(from_attributes=True)

    product_id: int
    product_name: str
    category: str
    unit_price: float
    quantity: int
    reorder_level: int


class SellResponse(BaseModel):
    """POST /products/{product_id}/sell response."""

    product_id: int
    sold_quantity: int
    remaining_quantity: int
    total_amount: float


class RestockResponse(BaseModel):
    """POST /products/{product_id}/restock response."""

    product_id: int
    added_quantity: int
    new_quantity: int
