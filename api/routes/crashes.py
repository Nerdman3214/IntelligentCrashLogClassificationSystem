"""
Crash Search Endpoint

Apple Data Engineering:
- Complex filtering
- Time range queries
- Pagination
- Defensive query parsing
"""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Request

from api.models.api_models import CrashListResponse, ErrorResponse
from api.dependencies import get_crash_service
from observability.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("",
            response_model=CrashListResponse,
            summary="Search crash events",
            description="Search and filter crash events by exception type, "
                       "OS version, time range, and other criteria",
            responses={
                400: {"model": ErrorResponse,
                     "description": "Invalid query parameters"},
                503: {"model": ErrorResponse,
                     "description": "Service temporarily unavailable"}
            })
async def search_crashes(
    request: Request,
    exception_type: Optional[str] = Query(
        None,
        description="Filter by exception type"
    ),
    os_version: Optional[str] = Query(
        None,
        description="Filter by OS version"
    ),
    platform: Optional[str] = Query(
        None,
        description="Filter by platform (iOS, macOS, etc.)"
    ),
    start_time: Optional[str] = Query(
        None,
        description="Start of time range (ISO 8601 format)"
    ),
    end_time: Optional[str] = Query(
        None,
        description="End of time range (ISO 8601 format)"
    ),
    cluster_id: Optional[int] = Query(
        None,
        description="Filter by cluster ID"
    ),
    limit: int = Query(
        20,
        ge=1,
        le=100,
        description="Number of results per page (max 100)"
    ),
    offset: int = Query(
        0,
        ge=0,
        description="Offset for pagination"
    )
) -> CrashListResponse:
    """
    Search crash events with complex filtering.
    
    Apple Engineering:
    - Multiple filter dimensions
    - Time range queries
    - Pagination for large result sets
    - Defensive query validation
    
    Args:
        exception_type: Filter by exception type
        os_version: Filter by OS version
        platform: Filter by platform
        start_time: Start of time range
        end_time: End of time range
        cluster_id: Filter by cluster ID
        limit: Results per page
        offset: Pagination offset
        
    Returns:
        Paginated crash list with applied filters
        
    Raises:
        HTTPException: 400 for invalid params, 503 for service errors
    """
    request_id = getattr(request.state, "request_id", "unknown")
    
    # Build filters dict
    filters = {}
    if exception_type:
        filters["exception_type"] = exception_type
    if os_version:
        filters["os_version"] = os_version
    if platform:
        filters["platform"] = platform
    if cluster_id is not None:
        filters["cluster_id"] = cluster_id
    
    # Parse time range
    try:
        if start_time:
            # Validate ISO 8601 format
            datetime.fromisoformat(start_time.replace("Z", "+00:00"))
            filters["start_time"] = start_time
        
        if end_time:
            datetime.fromisoformat(end_time.replace("Z", "+00:00"))
            filters["end_time"] = end_time
            
    except ValueError as e:
        logger.warning("Invalid time format", extra={
            "request_id": request_id,
            "start_time": start_time,
            "end_time": end_time,
            "error": str(e)
        })
        raise HTTPException(
            status_code=400,
            detail="Invalid time format. Use ISO 8601 (e.g., "
                  "2026-01-03T10:00:00Z)"
        )
    
    try:
        # Get crash service
        crash_service = get_crash_service()
        
        # Search crashes
        crashes, total = crash_service.search_crashes(
            filters=filters,
            limit=limit,
            offset=offset
        )
        
        logger.info("Crash search completed", extra={
            "request_id": request_id,
            "total": total,
            "returned": len(crashes),
            "filters": filters
        })
        
        return CrashListResponse(
            crashes=crashes,
            total=total,
            limit=limit,
            offset=offset,
            filters=filters
        )
        
    except ValueError as e:
        # Client error (bad parameters)
        logger.warning("Invalid crash search request", extra={
            "request_id": request_id,
            "error": str(e)
        })
        raise HTTPException(
            status_code=400,
            detail=f"Invalid parameters: {str(e)}"
        )
    
    except Exception as e:
        # Server error
        logger.error("Crash search failed", extra={
            "request_id": request_id,
            "error": str(e)
        }, exc_info=True)
        raise HTTPException(
            status_code=503,
            detail="Service temporarily unavailable"
        )
