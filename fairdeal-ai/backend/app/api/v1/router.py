"""Top-level API v1 router aggregator."""

from fastapi import APIRouter

from app.api.v1 import analytics, auth, dashboard, data_health, findings, system, transactions

api_router = APIRouter()
api_router.include_router(system.router)
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(transactions.router)
api_router.include_router(findings.router)
api_router.include_router(analytics.router)
api_router.include_router(data_health.router)
