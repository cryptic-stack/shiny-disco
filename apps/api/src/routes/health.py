"""Health check routes."""

from fastapi import APIRouter

from src.config.settings import settings
from src.schemas.schema import HealthResponse

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    tags=["health"],
    summary="Health check",
)
async def health_check() -> HealthResponse:
    """Check if API is healthy."""
    return HealthResponse(environment=settings.app_env)
