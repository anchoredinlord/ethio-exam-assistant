"""
Health check endpoint.

GET /health — returns application status and database connectivity.

This endpoint is used by:
- Render's health checks (keeps the dyno alive)
- Docker Compose health checks
- Manual verification after deployment
"""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.database.connection import check_database_connection

router = APIRouter()


@router.get("/health", tags=["Health"])
async def health_check() -> JSONResponse:
    """
    Returns application health status.
    Checks database connectivity and returns current configuration summary.
    """
    db_ok = await check_database_connection()

    status_code = 200 if db_ok else 503

    return JSONResponse(
        status_code=status_code,
        content={
            "status": "healthy" if db_ok else "degraded",
            "app": settings.app_name,
            "environment": settings.app_env,
            "database": "connected" if db_ok else "unreachable",
        },
    )
