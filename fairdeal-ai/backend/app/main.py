"""FastAPI application entry point for FairDeal AI."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import func, select

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.core.security import hash_password
from app.models.audit import Finding, ManagerUser
from app.models.dealership import Store
from app.services.analysis_service import run_all_engines_and_persist
from app.services.import_service import import_all_dataset_files

logger = logging.getLogger("fairdeal")


def bootstrap_application() -> None:
    """Initialize schema, seed manager user from env if needed, and load initial dataset."""
    settings = get_settings()
    init_db()

    with SessionLocal() as db:
        if settings.initial_manager_username and settings.initial_manager_password:
            existing_user = db.scalar(
                select(ManagerUser).where(
                    ManagerUser.username == settings.initial_manager_username
                )
            )
            if existing_user is None:
                db.add(
                    ManagerUser(
                        username=settings.initial_manager_username,
                        full_name=settings.initial_manager_full_name,
                        role="Compliance Director",
                        password_hash=hash_password(settings.initial_manager_password),
                        created_at=datetime.now(timezone.utc).isoformat(),
                    )
                )
                db.commit()

        store_count = int(db.scalar(select(func.count()).select_from(Store)) or 0)
        if store_count == 0 and settings.dataset_dir.exists():
            logger.info("Importing initial CSV dataset from %s", settings.dataset_dir)
            import_all_dataset_files(db, dataset_dir=settings.dataset_dir, imported_by="startup")

        finding_count = int(db.scalar(select(func.count()).select_from(Finding)) or 0)
        store_count_after = int(db.scalar(select(func.count()).select_from(Store)) or 0)
        if finding_count == 0 and store_count_after > 0:
            logger.info("Running initial FairDeal AI compliance, anomaly, and fairness engines")
            run_all_engines_and_persist(db, triggered_by="startup")


def create_app(run_bootstrap: bool = True) -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def _lifespan(_app: FastAPI):
        if run_bootstrap:
            bootstrap_application()
        yield

    application = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        lifespan=_lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @application.exception_handler(Exception)
    async def safe_global_exception_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled server exception: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal error occurred. Check server logs."},
        )

    application.include_router(api_router, prefix=settings.api_prefix)
    return application


app = create_app()
