from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from ..dependencies import get_enrollment_service
from ..schemas.enrollment_dto import (
    CourseName,
    EnrollmentCreate,
    EnrollmentPatch,
    EnrollmentReplace,
    EnrollmentResponse,
    EnrollmentStatus,
)
from ..services.enrollment_service import EnrollmentService

router = APIRouter(prefix="/enrollments", tags=["Enrollments"])


@router.get("", response_model=list[EnrollmentResponse], status_code=status.HTTP_200_OK)
def list_enrollments(
    course: CourseName | None = Query(default=None, description="Filter by course name"),
    enrollment_status: EnrollmentStatus | None = Query(
        default=None, alias="status", description="Filter by enrollment status"
    ),
    search: str | None = Query(
        default=None, description="Case-insensitive partial match on student_name"
    ),
    service: EnrollmentService = Depends(get_enrollment_service),
) -> list[EnrollmentResponse]:
    """Return all enrollments matching all optional filters (AND logic)."""
    records = service.list_enrollments(
        course=course,
        status=enrollment_status,
        search=search,
    )
    return [EnrollmentResponse.model_validate(record) for record in records]


@router.get(
    "/{enrollment_id}",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_200_OK,
)
def get_enrollment(
    enrollment_id: int,
    service: EnrollmentService = Depends(get_enrollment_service),
) -> EnrollmentResponse:
    """Return a single enrollment by ID, or 404 if not found."""
    record = service.get_enrollment(enrollment_id)
    return EnrollmentResponse.model_validate(record)


@router.post(
    "",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_enrollment(
    payload: EnrollmentCreate,
    service: EnrollmentService = Depends(get_enrollment_service),
) -> EnrollmentResponse:
    """Create a new Active enrollment with a server-generated enrollment_id."""
    record = service.create_enrollment(payload)
    return EnrollmentResponse.model_validate(record)


@router.put(
    "/{enrollment_id}",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_200_OK,
)
def replace_enrollment(
    enrollment_id: int,
    payload: EnrollmentReplace,
    service: EnrollmentService = Depends(get_enrollment_service),
) -> EnrollmentResponse:
    """Replace all editable fields of an existing enrollment, preserving enrollment_id."""
    record = service.replace_enrollment(enrollment_id, payload)
    return EnrollmentResponse.model_validate(record)


@router.patch(
    "/{enrollment_id}",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_200_OK,
)
def patch_enrollment(
    enrollment_id: int,
    payload: EnrollmentPatch,
    service: EnrollmentService = Depends(get_enrollment_service),
) -> EnrollmentResponse:
    """Partially update an existing enrollment, validating merged rules."""
    record = service.patch_enrollment(enrollment_id, payload)
    return EnrollmentResponse.model_validate(record)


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
