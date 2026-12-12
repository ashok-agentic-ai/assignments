from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

InvoiceStatus = Literal["PENDING", "PAID"]


class Address(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    street: str = Field(min_length=1)
    city: str = Field(min_length=1)
    state: str = Field(min_length=2, max_length=2)
    zip: str = Field(pattern=r"^\d{5}$")


class Invoice(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    invoice_id: str = Field(min_length=1)
    vendor_name: str = Field(min_length=1)
    amount: float = Field(gt=0)
    status: InvoiceStatus
    address: Address
