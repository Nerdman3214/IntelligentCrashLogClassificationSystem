"""
Health Check Endpoint

Apple Standard:
- /health for monitoring
- Used by load balancers
- Used by CI/CD pipelines
"""

import time
from fastapi import APIRouter, Request

from api.models.api_models import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse,
            summary="Health check endpoint",
            description="Returns service health status, version, and uptime")
async def health_check(request: Request) -> HealthResponse:
    """
    Health check endpoint for monitoring and load balancers.
    
    Apple Pattern:
    - Always returns 200 OK (unless service is completely down)
    - Includes version for deployment tracking
    - Includes uptime for restart detection
    
    Returns:
        HealthResponse with status, version, and uptime
    """
    app_state = request.app.state.app_state
    
    uptime = time.time() - app_state["start_time"]
    
    return HealthResponse(
        status="OK",
        version=app_state["version"],
        uptime_seconds=round(uptime, 2)
    )


@router.get("/metrics",
            summary="API metrics endpoint",
            description="Returns API usage metrics and performance stats")
async def get_metrics(request: Request) -> dict:
    """
    Get API metrics.
    
    Apple Observability:
    - Request counts
    - Latency stats
    - Error rates
    
    Returns:
        Metrics summary
    """
    app_state = request.app.state.app_state
    metrics = app_state["metrics"]
    
    return metrics.get_summary()
