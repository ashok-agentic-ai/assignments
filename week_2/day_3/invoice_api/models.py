from typing import Optional

from pydantic import BaseModel, Field


class Invoice(BaseModel):
    id: int
    vendor: Optional[str] = None
    amount: float = Field(gt=0)
    status: str = "PENDING"


class InvoicePatch(BaseModel):
    vendor: Optional[str] = None
    amount: Optional[float] = Field(default=None, gt=0)
    status: Optional[str] = None
