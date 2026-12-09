from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from pydantic import ValidationError as PydanticValidationError

HOMEWORK_ROOT = Path(__file__).resolve().parents[1]
if str(HOMEWORK_ROOT) not in sys.path:
    sys.path.insert(0, str(HOMEWORK_ROOT))

from filestore.storage.exceptions import DuplicateRecordError, RecordNotFoundError

from .api.enrollments_router import router as enrollments_router
from .dependencies import DEFAULT_CSV_PATH, create_enrollment_service
from .services.exceptions import BusinessRuleError, MissingFieldError


def create_app(csv_path: Path | None = None) -> FastAPI:
    """Create and configure the Course Enrollment FastAPI application."""
    target_csv = csv_path or DEFAULT_CSV_PATH

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Auto-creates enrollments.csv with header only if it does not exist,
        # and persists data/counter across server restarts.
        app.state.enrollment_service = create_enrollment_service(target_csv)
        yield

    app = FastAPI(
        title="Course Enrollment Management API",
        version="1.0.0",
        lifespan=lifespan,
    )

    @app.exception_handler(RecordNotFoundError)
    async def record_not_found_handler(
        request: Request, exc: RecordNotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @app.exception_handler(DuplicateRecordError)
    async def duplicate_record_handler(
        request: Request, exc: DuplicateRecordError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    @app.exception_handler(BusinessRuleError)
    async def business_rule_handler(
        request: Request, exc: BusinessRuleError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": str(exc)},
        )

    @app.exception_handler(MissingFieldError)
    async def missing_field_handler(
        request: Request, exc: MissingFieldError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": str(exc)},
        )

    @app.exception_handler(PydanticValidationError)
    async def pydantic_validation_handler(
        request: Request, exc: PydanticValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exc.errors()},
        )

    app.include_router(enrollments_router)
    return app


app = create_app()
