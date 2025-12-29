"""Health check endpoint."""

from fastapi import APIRouter, status
from sqlalchemy import text

from app.db import get_session_factory
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Health Check",
    description="Check service and database health status.",
)
async def health_check() -> HealthResponse:
    """
    Perform health check.
    
    Checks:
    - Service is running
    - Database connection is healthy
    """
    database_status = "ok"

    try:
        session_factory = get_session_factory()
        async with session_factory() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        database_status = "error"

    return HealthResponse(
        status="ok" if database_status == "ok" else "degraded",
        database=database_status,
        version="1.0.0",
    )


