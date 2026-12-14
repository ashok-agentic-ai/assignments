from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

EXPENSE_API_ROOT = Path(__file__).resolve().parent
if str(EXPENSE_API_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPENSE_API_ROOT))

from api.expense_router import router as expense_router
from dependencies import create_expense_service
from services.exceptions import DuplicateRecordError, RecordNotFoundError
from services.expense_service import ExpenseRepositoryProtocol


def create_app(repository: ExpenseRepositoryProtocol | None = None) -> FastAPI:
    """Create and configure the Expense Claims FastAPI application."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.expense_service = create_expense_service(repository)
        yield

    app = FastAPI(
        title="Expense Claims API",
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
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": str(exc)},
        )

    app.include_router(expense_router)
    return app


app = create_app()
