"""
Service Layer Dependencies

Apple Pattern:
- Dependency injection
- Testable services
- Singleton instances
"""

from functools import lru_cache
from api.services.cluster_service import ClusterService
from api.services.crash_service import CrashService


@lru_cache()
def get_cluster_service() -> ClusterService:
    """
    Get cluster service instance (singleton).
    
    Returns:
        ClusterService instance
    """
    return ClusterService()


@lru_cache()
def get_crash_service() -> CrashService:
    """
    Get crash service instance (singleton).
    
    Returns:
        CrashService instance
    """
    return CrashService()
