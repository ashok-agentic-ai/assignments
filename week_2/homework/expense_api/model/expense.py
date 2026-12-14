from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

ApprovalStatus = Literal[
    "AUTO_APPROVE",
    "MANAGER_REVIEW",
    "FINANCE_REVIEW",
    "INVALID",
]


class Expense(BaseModel):
    """Pydantic v2 schema for an expense claim."""

    model_config = ConfigDict(str_strip_whitespace=True)

    id: int
    employee: Optional[str] = None
    category: str = Field(min_length=1)
    amount: float = Field(gt=0)
    status: str = "PENDING"


class ExpenseUpdate(BaseModel):
    """Request schema for bonus PUT /expenses/{id} updates."""

    model_config = ConfigDict(str_strip_whitespace=True)

    employee: Optional[str] = None
    category: str = Field(min_length=1)
    amount: float = Field(gt=0)
    status: str = "PENDING"
