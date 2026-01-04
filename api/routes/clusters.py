"""
Cluster Endpoints

Apple Pattern:
- List with pagination/filtering
- Detail view by ID
- Defensive error handling
"""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Request

from api.models.api_models import (
    ClusterListResponse,
    ClusterDetail,
    ErrorResponse
)
from api.dependencies import get_cluster_service
from observability.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("",
            response_model=ClusterListResponse,
            summary="List crash clusters",
            description="Returns paginated list of crash clusters with "
                       "optional filtering by impact score",
            responses={
                400: {"model": ErrorResponse,
                     "description": "Invalid query parameters"},
                503: {"model": ErrorResponse,
                     "description": "Service temporarily unavailable"}
            })
async def list_clusters(
    request: Request,
    min_impact: Optional[float] = Query(
        None,
        ge=0.0,
        le=1.0,
        description="Minimum impact score (0.0 to 1.0)"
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
) -> ClusterListResponse:
    """
    List crash clusters with pagination and filtering.
    
    Apple Engineering:
    - Pagination for large datasets
    - Filtering for targeted queries
    - Defensive parameter validation
    
    Args:
        min_impact: Minimum impact score filter
        limit: Results per page
        offset: Pagination offset
        
    Returns:
        Paginated cluster list
        
    Raises:
        HTTPException: 400 for invalid params, 503 for service errors
    """
    request_id = getattr(request.state, "request_id", "unknown")
    
    try:
        # Get cluster service
        cluster_service = get_cluster_service()
        
        # Get clusters with filters
        clusters, total = cluster_service.list_clusters(
            min_impact=min_impact,
            limit=limit,
            offset=offset
        )
        
        logger.info("Clusters listed", extra={
            "request_id": request_id,
            "total": total,
            "returned": len(clusters),
            "filters": {"min_impact": min_impact}
        })
        
        return ClusterListResponse(
            clusters=clusters,
            total=total,
            limit=limit,
            offset=offset
        )
        
    except ValueError as e:
        # Client error (bad parameters)
        logger.warning("Invalid cluster list request", extra={
            "request_id": request_id,
            "error": str(e)
        })
        raise HTTPException(
            status_code=400,
            detail=f"Invalid parameters: {str(e)}"
        )
    
    except Exception as e:
        # Server error
        logger.error("Cluster list failed", extra={
            "request_id": request_id,
            "error": str(e)
        }, exc_info=True)
        raise HTTPException(
            status_code=503,
            detail="Service temporarily unavailable"
        )


@router.get("/{cluster_id}",
            response_model=ClusterDetail,
            summary="Get cluster details",
            description="Returns detailed information about a specific "
                       "crash cluster",
            responses={
                404: {"model": ErrorResponse,
                     "description": "Cluster not found"},
                503: {"model": ErrorResponse,
                     "description": "Service temporarily unavailable"}
            })
async def get_cluster(
    request: Request,
    cluster_id: int
) -> ClusterDetail:
    """
    Get detailed information about a specific cluster.
    
    Apple Pattern:
    - Resource by ID
    - 404 when not found
    - Full detail in response
    
    Args:
        cluster_id: Cluster identifier
        
    Returns:
        Detailed cluster information
        
    Raises:
        HTTPException: 404 if not found, 503 for service errors
    """
    request_id = getattr(request.state, "request_id", "unknown")
    
    try:
        # Get cluster service
        cluster_service = get_cluster_service()
        
        # Get cluster detail
        cluster = cluster_service.get_cluster(cluster_id)
        
        if cluster is None:
            logger.warning("Cluster not found", extra={
                "request_id": request_id,
                "cluster_id": cluster_id
            })
            raise HTTPException(
                status_code=404,
                detail=f"Cluster {cluster_id} not found"
            )
        
        logger.info("Cluster retrieved", extra={
            "request_id": request_id,
            "cluster_id": cluster_id
        })
        
        return cluster
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    
    except Exception as e:
        # Server error
        logger.error("Cluster retrieval failed", extra={
            "request_id": request_id,
            "cluster_id": cluster_id,
            "error": str(e)
        }, exc_info=True)
        raise HTTPException(
            status_code=503,
            detail="Service temporarily unavailable"
        )
