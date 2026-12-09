from __future__ import annotations

import re
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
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


def _validate_completed_full_fee(
    course: CourseName, fee_paid: int, status: EnrollmentStatus
) -> None:
    max_fee = COURSE_FEES[course]
    if status == "Completed" and fee_paid != max_fee:
        raise ValueError(
            f"Enrollment can only be marked Completed when fee_paid equals "
            f"the full course fee for {course} ({max_fee})."
        )


class EnrollmentBaseRecord(BaseModel):
    """Shared base schema for enrollment API inputs (POST & PUT)."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    student_name: str = Field(min_length=1)
    email: str
    course: CourseName
    fee_paid: StrictInt = Field(ge=0)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_and_validate_email(value)

    @model_validator(mode="after")
    def validate_fee_against_course(self) -> "EnrollmentBaseRecord":
        max_fee = COURSE_FEES[self.course]
        if self.fee_paid > max_fee:
            raise ValueError(
                f"fee_paid ({self.fee_paid}) exceeds total fee for {self.course} ({max_fee})."
            )
        return self


class EnrollmentCreate(EnrollmentBaseRecord):
    """POST /enrollments request body. Status is always forced to Active by the service."""


class EnrollmentReplace(EnrollmentBaseRecord):
    """PUT /enrollments/{enrollment_id} request body requiring all editable fields."""

    status: EnrollmentStatus

    @model_validator(mode="after")
    def validate_completed_status(self) -> "EnrollmentReplace":
        _validate_completed_full_fee(self.course, self.fee_paid, self.status)
        return self


class EnrollmentPatch(BaseModel):
    """PATCH /enrollments/{enrollment_id} request body allowing partial updates."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    student_name: str | None = Field(default=None, min_length=1)
    email: str | None = None
    course: CourseName | None = None
    fee_paid: StrictInt | None = Field(default=None, ge=0)
    status: EnrollmentStatus | None = None

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_and_validate_email(value)

    @model_validator(mode="after")
    def reject_explicit_nulls(self) -> "EnrollmentPatch":
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"Field '{field_name}' cannot be null.")
        return self


class EnrollmentRecord(BaseModel):
    """Persistence & response model matching exact enrollments.csv header order."""

    model_config = ConfigDict(
        str_strip_whitespace=True, extra="forbid", from_attributes=True
    )

    enrollment_id: int = Field(gt=0)
    student_name: str = Field(min_length=1)
    email: str
    course: CourseName
    fee_paid: int = Field(ge=0)
    status: EnrollmentStatus

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_and_validate_email(value)

    @model_validator(mode="after")
    def validate_fee_and_status(self) -> "EnrollmentRecord":
        max_fee = COURSE_FEES[self.course]
        if self.fee_paid > max_fee:
            raise ValueError(
                f"fee_paid ({self.fee_paid}) exceeds total fee for {self.course} ({max_fee})."
            )
        _validate_completed_full_fee(self.course, self.fee_paid, self.status)
        return self


EnrollmentResponse = EnrollmentRecord
