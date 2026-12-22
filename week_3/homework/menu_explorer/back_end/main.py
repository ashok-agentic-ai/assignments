from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

BACKEND_ROOT = Path(__file__).resolve().parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from connection import init_db
from repository import PostgresMenuRepository
from router import router as menu_router
from service import (
    DuplicateMealError,
    MealNotFoundError,
    MenuRepositoryProtocol,
    MenuService,
)

ALLOWED_ORIGINS = [
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "null",
]


def create_app(
    repository: MenuRepositoryProtocol | None = None,
    *,
    initialize_db: bool = True,
) -> FastAPI:
    """Create and configure the Menu Explorer FastAPI application."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if repository is None and initialize_db:
            init_db()
        repo = repository if repository is not None else PostgresMenuRepository()
        app.state.menu_service = MenuService(repository=repo)
        yield

    app = FastAPI(
        title="Menu Explorer API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(DuplicateMealError)
    async def duplicate_meal_handler(
        request: Request, exc: DuplicateMealError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    @app.exception_handler(MealNotFoundError)
    async def meal_not_found_handler(
        request: Request, exc: MealNotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    app.include_router(menu_router)
    return app


app = create_app()
