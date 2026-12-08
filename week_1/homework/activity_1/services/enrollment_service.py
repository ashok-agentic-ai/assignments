from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

HOMEWORK_ROOT = Path(__file__).resolve().parents[2]
if str(HOMEWORK_ROOT) not in sys.path:
    sys.path.insert(0, str(HOMEWORK_ROOT))

from filestore.storage.csv_repository import CSVRepository
from filestore.storage.exceptions import RecordNotFoundError

from ..schemas.enrollment_dto import (
    COURSE_FEES,
    CourseName,
    EnrollmentCreate,
    EnrollmentPatch,
    EnrollmentRecord,
    EnrollmentReplace,
    EnrollmentStatus,
)
from .exceptions import BusinessRuleError


class EnrollmentService:
    """Service layer encapsulating all Course Enrollment business rules."""

    def __init__(self, repository: CSVRepository[EnrollmentRecord]) -> None:
        self.repository = repository

    def list_enrollments(
        self,
        course: CourseName | None = None,
        status: EnrollmentStatus | None = None,
        search: str | None = None,
    ) -> list[EnrollmentRecord]:
        """Return all enrollments matching all provided filters (AND logic)."""
        records = self.repository.get_all()

        if course is not None:
            records = [r for r in records if r.course == course]

        if status is not None:
            records = [r for r in records if r.status == status]

        if search is not None and search.strip():
            term = search.strip().lower()
            records = [r for r in records if term in r.student_name.lower()]

        return records

    def get_enrollment(self, enrollment_id: int) -> EnrollmentRecord:
        """Return a single enrollment by ID or raise RecordNotFoundError."""
        record = self.repository.get_by_id(enrollment_id)
        if record is None:
            raise RecordNotFoundError(
                f"Enrollment with enrollment_id={enrollment_id} not found."
            )
        return record

    def create_enrollment(self, payload: EnrollmentCreate) -> EnrollmentRecord:
        """Create a new enrollment; status always starts as Active."""
        data = {
            **payload.model_dump(),
            "status": "Active",
        }
        return self.repository.create(data)

    def _validate_state_and_fees(
        self,
        existing: EnrollmentRecord,
        target_course: CourseName,
        target_fee_paid: int,
        target_status: EnrollmentStatus,
    ) -> None:
        """Enforce status transition and course-fee business rules."""
        # Rule 7: Cancelled is terminal
        if existing.status == "Cancelled" and target_status != "Cancelled":
            raise BusinessRuleError(
                "A Cancelled enrollment cannot be changed back to Active or Completed."
            )

        # Rule 4: fee_paid cannot exceed the selected course's total fee
        max_fee = COURSE_FEES[target_course]
        if target_fee_paid > max_fee:
            raise BusinessRuleError(
                f"fee_paid ({target_fee_paid}) exceeds total fee for "
                f"{target_course} ({max_fee})."
            )

        # Rule 6: Completed requires full course fee
        if target_status == "Completed" and target_fee_paid != max_fee:
            raise BusinessRuleError(
                f"Enrollment can only be marked Completed when fee_paid equals "
                f"the full course fee for {target_course} ({max_fee})."
            )

    def replace_enrollment(
        self,
        enrollment_id: int,
        payload: EnrollmentReplace,
    ) -> EnrollmentRecord:
        """Full replacement (PUT) preserving enrollment_id."""
        existing = self.get_enrollment(enrollment_id)
        self._validate_state_and_fees(
            existing=existing,
            target_course=payload.course,
            target_fee_paid=payload.fee_paid,
            target_status=payload.status,
        )
        return self.repository.update(enrollment_id, payload.model_dump())

    def patch_enrollment(
        self,
        enrollment_id: int,
        payload: EnrollmentPatch,
    ) -> EnrollmentRecord:
        """Partial update (PATCH) validating merged course, fee_paid, and status."""
        existing = self.get_enrollment(enrollment_id)
        updates: dict[str, Any] = payload.model_dump(exclude_unset=True)

        if not updates:
            return existing

        target_course: CourseName = updates.get("course", existing.course)
        target_fee_paid: int = updates.get("fee_paid", existing.fee_paid)
        target_status: EnrollmentStatus = updates.get("status", existing.status)

        self._validate_state_and_fees(
            existing=existing,
            target_course=target_course,
            target_fee_paid=target_fee_paid,
            target_status=target_status,
        )
        return self.repository.update(enrollment_id, updates)

    def delete_enrollment(self, enrollment_id: int) -> EnrollmentRecord:
        """Permanently delete an enrollment row from the CSV file."""
        return self.repository.delete(enrollment_id)
