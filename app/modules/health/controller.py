"""Health check controller."""
from fastapi import APIRouter
from app.modules.health import service
from app.modules.health.dtos import HealthResponse

router = APIRouter()


@router.get(
    "/healthz",
    response_model=HealthResponse,
    summary="Health check",
    description="Check application and MongoDB connection health status",
    tags=["health"]
)
async def health_check() -> HealthResponse:
    """
    Health check endpoint.
    
    Returns the status of the application and MongoDB connection.
    """
    health_data = await service.check_health()
    return HealthResponse(**health_data)
