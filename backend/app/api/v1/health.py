"""Health-check and readiness API endpoints."""

from fastapi import APIRouter, Depends

from app.schemas.health import HealthResponse, ReadinessResponse
from app.services.health_service import HealthService, get_health_service

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Liveness health check")
def health_check(service: HealthService = Depends(get_health_service)) -> HealthResponse:
    """Return service liveness metadata."""
    return service.get_liveness()


@router.get("/health/ready", response_model=ReadinessResponse, summary="Database readiness check")
def readiness_check(service: HealthService = Depends(get_health_service)) -> ReadinessResponse:
    """Check live connectivity to configured databases."""
    return service.get_readiness()
