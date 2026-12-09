from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

CourseName = Literal["Python", "Playwright", "FastAPI"]
EnrollmentStatus = Literal["Active", "Completed", "Cancelled"]

COURSE_FEES: dict[CourseName, int] = {
    "Python": 12000,
    "Playwright": 15000,
    "FastAPI": 10000,
}

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_and_validate_email(value: str) -> str:
    normalized = value.strip().lower()
    if not _EMAIL_RE.match(normalized):
        raise ValueError(f"Invalid email address: {value!r}")
    return normalized


class EnrollmentRecord(BaseModel):
    """Unified enrollment schema used for CSV persistence, API requests (POST/PUT/PATCH), and responses."""

    model_config = ConfigDict(
        str_strip_whitespace=True, extra="forbid", from_attributes=True
    )

    enrollment_id: int | None = Field(default=None, gt=0)
    student_name: str | None = Field(default=None, min_length=1)
    email: str | None = None
    course: CourseName | None = None
    fee_paid: int | None = Field(default=None, ge=0)
    status: EnrollmentStatus | None = None

    @field_validator("fee_paid", mode="before")
    @classmethod
    def validate_fee_is_integer(cls, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, bool) or isinstance(value, float):
            raise ValueError("fee_paid must be an integer.")
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped or not stripped.lstrip("-").isdigit():
                raise ValueError("fee_paid must be an integer.")
            return int(stripped)
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_and_validate_email(value)

    @model_validator(mode="after")
    def validate_fields_and_rules(self) -> "EnrollmentRecord":
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"Field '{field_name}' cannot be null.")

        if self.course is not None and self.fee_paid is not None:
            max_fee = COURSE_FEES[self.course]
            if self.fee_paid > max_fee:
                raise ValueError(
                    f"fee_paid ({self.fee_paid}) exceeds total fee for {self.course} ({max_fee})."
                )
            if self.status == "Completed" and self.fee_paid != max_fee:
                raise ValueError(
                    f"Enrollment can only be marked Completed when fee_paid equals "
                    f"the full course fee for {self.course} ({max_fee})."
                )
        return self
