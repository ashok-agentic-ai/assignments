from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from ..dependencies import get_enrollment_service
from ..schemas.enrollment_dto import (
    CourseName,
    EnrollmentRecord,
    EnrollmentStatus,
)
from ..services.enrollment_service import EnrollmentService

router = APIRouter(prefix="/enrollments", tags=["Enrollments"])


@router.get("", response_model=list[EnrollmentRecord], status_code=status.HTTP_200_OK)
def list_enrollments(
    course: CourseName | None = Query(default=None, description="Filter by course name"),
    enrollment_status: EnrollmentStatus | None = Query(
        default=None, alias="status", description="Filter by enrollment status"
    ),
    search: str | None = Query(
        default=None, description="Case-insensitive partial match on student_name"
    ),
    service: EnrollmentService = Depends(get_enrollment_service),
) -> list[EnrollmentRecord]:
    """Return all enrollments matching all optional filters (AND logic)."""
    return service.list_enrollments(
        course=course,
        status=enrollment_status,
        search=search,
    )


@router.get(
    "/{enrollment_id}",
    response_model=EnrollmentRecord,
    status_code=status.HTTP_200_OK,
)
def get_enrollment(
    enrollment_id: int,
    service: EnrollmentService = Depends(get_enrollment_service),
) -> EnrollmentRecord:
    """Return a single enrollment by ID, or 404 if not found."""
    return service.get_enrollment(enrollment_id)


@router.post(
    "",
    response_model=EnrollmentRecord,
    status_code=status.HTTP_201_CREATED,
)
def create_enrollment(
    payload: EnrollmentRecord,
    service: EnrollmentService = Depends(get_enrollment_service),
) -> EnrollmentRecord:
    """Create a new Active enrollment with a server-generated enrollment_id."""
    return service.create_enrollment(payload)


@router.put(
    "/{enrollment_id}",
    response_model=EnrollmentRecord,
    status_code=status.HTTP_200_OK,
)
def replace_enrollment(
    enrollment_id: int,
    payload: EnrollmentRecord,
    service: EnrollmentService = Depends(get_enrollment_service),
) -> EnrollmentRecord:
    """Replace all editable fields of an existing enrollment, preserving enrollment_id."""
    return service.replace_enrollment(enrollment_id, payload)


@router.patch(
    "/{enrollment_id}",
    response_model=EnrollmentRecord,
    status_code=status.HTTP_200_OK,
)
def patch_enrollment(
    enrollment_id: int,
    payload: EnrollmentRecord,
    service: EnrollmentService = Depends(get_enrollment_service),
) -> EnrollmentRecord:
    """Partially update an existing enrollment, validating merged rules."""
    return service.patch_enrollment(enrollment_id, payload)


@router.delete(
    "/{enrollment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_enrollment(
    enrollment_id: int,
    service: EnrollmentService = Depends(get_enrollment_service),
) -> Response:
    """Permanently delete an enrollment row from enrollments.csv."""
    service.delete_enrollment(enrollment_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
