from __future__ import annotations

import sys
from pathlib import Path

from fastapi import Request

HOMEWORK_ROOT = Path(__file__).resolve().parents[1]
if str(HOMEWORK_ROOT) not in sys.path:
    sys.path.insert(0, str(HOMEWORK_ROOT))

from filestore.storage.csv_repository import CSVRepository

from .schemas.enrollment_dto import EnrollmentRecord
from .services.enrollment_service import EnrollmentService

DEFAULT_CSV_PATH = Path(__file__).resolve().parent / "data" / "enrollments.csv"


def create_enrollment_repository(
    csv_path: Path = DEFAULT_CSV_PATH,
) -> CSVRepository[EnrollmentRecord]:
    """Create a CSVRepository for enrollments (auto-creates CSV only if missing)."""
    return CSVRepository(
        file_path=csv_path,
        model=EnrollmentRecord,
        id_field="enrollment_id",
        unique_fields=["email"],
    )


def create_enrollment_service(
    csv_path: Path = DEFAULT_CSV_PATH,
) -> EnrollmentService:
    """Build an EnrollmentService backed by CSVRepository."""
    repository = create_enrollment_repository(csv_path)
    return EnrollmentService(repository=repository)


def get_enrollment_service(request: Request) -> EnrollmentService:
    """FastAPI dependency returning the app-scoped EnrollmentService."""
    return request.app.state.enrollment_service
