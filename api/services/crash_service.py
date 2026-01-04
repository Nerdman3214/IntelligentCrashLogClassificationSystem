"""
Crash Service

Business logic layer for crash search operations.

Apple Pattern:
- Service layer handles queries
- Defensive filtering
- Pagination support
"""

from typing import List, Tuple, Dict, Any
from datetime import datetime

from api.models.api_models import CrashSummary
from schema.crash_event import CrashEvent
from api.services.cluster_service import ClusterService
from observability.logging import get_logger

logger = get_logger(__name__)


class CrashService:
    """
    Service for crash search operations.
    
    Defensive:
    - Validates filters
    - Handles empty results
    - Pagination support
    """
    
    def __init__(self):
        """Initialize crash service."""
        self._crashes_cache: List[CrashEvent] = []
        self._initialized = False
        self._cluster_service = ClusterService()
    
    def _ensure_initialized(self):
        """Lazy initialization of crash data."""
        if self._initialized:
            return
        
        logger.info("Initializing crash service")
        
        # Get crashes from cluster service (reuse same data)
        self._cluster_service._ensure_initialized()
        self._crashes_cache = self._cluster_service._generate_sample_crashes()
        
        self._initialized = True
        
        logger.info("Crash service initialized", extra={
            "crash_count": len(self._crashes_cache)
        })
    
    def search_crashes(
        self,
        filters: Dict[str, Any],
        limit: int = 20,
        offset: int = 0
    ) -> Tuple[List[CrashSummary], int]:
        """
        Search crashes with filtering.
        
        Args:
            filters: Filter criteria
            limit: Number of results
            offset: Pagination offset
            
        Returns:
            Tuple of (crashes, total_count)
        """
        self._ensure_initialized()
        
        # Apply filters
        filtered = self._crashes_cache
        
        if "exception_type" in filters:
            exception_type = filters["exception_type"]
            filtered = [
                c for c in filtered
                if c.exception_type == exception_type
            ]
        
        if "os_version" in filters:
            os_version = filters["os_version"]
            filtered = [
                c for c in filtered
                if c.os_version == os_version
            ]
        
        if "platform" in filters:
            platform = filters["platform"]
            filtered = [
                c for c in filtered
                if c.platform == platform
            ]
        
        # Time range filtering
        if "start_time" in filters:
            start = datetime.fromisoformat(
                filters["start_time"].replace("Z", "+00:00")
            )
            # Make timezone-naive for comparison
            start_naive = start.replace(tzinfo=None)
            filtered = [
                c for c in filtered
                if c.ingestion_timestamp >= start_naive
            ]
        
        if "end_time" in filters:
            end = datetime.fromisoformat(
                filters["end_time"].replace("Z", "+00:00")
            )
            # Make timezone-naive for comparison
            end_naive = end.replace(tzinfo=None)
            filtered = [
                c for c in filtered
                if c.ingestion_timestamp <= end_naive
            ]
        
        total = len(filtered)
        
        # Paginate
        paginated = filtered[offset:offset + limit]
        
        # Convert to CrashSummary
        summaries = [
            self._to_crash_summary(crash) for crash in paginated
        ]
        
        return summaries, total
    
    def _to_crash_summary(self, crash: CrashEvent) -> CrashSummary:
        """
        Convert CrashEvent to CrashSummary.
        
        Args:
            crash: CrashEvent object
            
        Returns:
            CrashSummary for API response
        """
        return CrashSummary(
            crash_hash=crash.raw_log_hash[:16],  # Short hash
            platform=crash.platform,
            exception_type=crash.exception_type,
            signal=crash.signal,
            crashed_thread=crash.crashed_thread,
            process_name=crash.process_name,
            device_model=crash.device_model,
            os_version=crash.os_version,
            app_version=crash.app_version,
            timestamp=crash.ingestion_timestamp.isoformat(),
            cluster_id=None  # TODO: Map to cluster
        )
