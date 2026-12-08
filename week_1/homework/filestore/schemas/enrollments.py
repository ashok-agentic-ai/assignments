import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

CourseName = Literal["Python", "Playwright", "FastAPI"]
EnrollmentStatus = Literal["Active", "Completed", "Cancelled"]

COURSE_FEES: dict[CourseName, float] = {
    "Python": 12000.0,
    "Playwright": 15000.0,
    "FastAPI": 10000.0,
}

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Enrollment(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    enrollment_id: int = Field(gt=0)
    student_name: str = Field(min_length=1)
    email: str
    course: CourseName
    fee_paid: float = Field(ge=0)
    status: EnrollmentStatus

    @field_validator("email")
    @classmethod
    def validate_and_normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not _EMAIL_RE.match(normalized):
            raise ValueError(f"Invalid email address: {value!r}")
        return normalized

    @model_validator(mode="after")
    def validate_fee_against_course(self) -> "Enrollment":
        max_fee = COURSE_FEES[self.course]
        if self.fee_paid > max_fee:
            raise ValueError(
                f"fee_paid ({self.fee_paid}) exceeds total fee for {self.course} ({max_fee})."
            )
        return self

    @property
    def balance_due(self) -> float:
        """Helper for API responses without adding a column to the CSV."""
        return COURSE_FEES[self.course] - self.fee_paid