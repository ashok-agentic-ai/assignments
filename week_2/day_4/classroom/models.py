from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class Invoice(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    invoice_id: str = Field(min_length=1, max_length=20)
    vendor: str = Field(min_length=1, max_length=100)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    status: str = Field(default="PENDING", min_length=1, max_length=30)
    approval: Optional[str] = Field(default=None, min_length=1, max_length=30)


class InvoicePatch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    vendor: Optional[str] = Field(default=None, min_length=1, max_length=100)
    amount: Optional[Decimal] = Field(
        default=None, gt=0, max_digits=12, decimal_places=2
    )
    status: Optional[str] = Field(default=None, min_length=1, max_length=30)
    approval: Optional[str] = Field(default=None, min_length=1, max_length=30)
