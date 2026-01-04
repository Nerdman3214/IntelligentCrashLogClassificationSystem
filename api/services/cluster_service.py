"""
Cluster Service

Business logic layer for cluster operations.

Apple Pattern:
- Service layer handles business logic
- Routes handle HTTP concerns
- Clean separation
"""

from typing import List, Tuple, Optional, Dict, Any
import hashlib
from datetime import datetime

from api.models.api_models import ClusterSummary, ClusterDetail
from schema.crash_event import CrashEvent
from clustering.vectorizer import CrashVectorizer
from clustering.dbscan_cluster import DBSCANClustering
from clustering.cluster_metrics import ClusterMetrics
from prioritization.impact_score import ImpactScorer
from observability.logging import get_logger

logger = get_logger(__name__)


class ClusterService:
    """
    Service for crash cluster operations.
    
    Apple Engineering:
    - Load data once
    - Cache results
    - Defensive operations
    """
    
    def __init__(self):
        """Initialize cluster service."""
        self._clusters_cache: Optional[List[ClusterSummary]] = None
        self._cluster_details_cache: Dict[int, ClusterDetail] = {}
        self._initialized = False
    
    def _ensure_initialized(self):
        """
        Lazy initialization of clusters.
        
        Apple Pattern:
        - Load data on first request
        - Cache for subsequent requests
        """
        if self._initialized:
            return
        
        logger.info("Initializing cluster service")
        
        # In production, this would load from database
        # For demo, we'll use synthetic data
        self._load_clusters()
        self._initialized = True
        
        logger.info("Cluster service initialized", extra={
            "cluster_count": len(self._clusters_cache) if self._clusters_cache else 0
        })
    
    def _load_clusters(self):
        """
        Load and cluster crash data.
        
        This is a simplified version. In production:
        - Load from database
        - Use caching layer (Redis)
        - Update periodically
        """
        # Generate sample data for demo
        events = self._generate_sample_crashes()
        
        if not events:
            self._clusters_cache = []
            return
        
        # Vectorize
        vectorizer = CrashVectorizer()
        X = vectorizer.fit_transform(events)
        
        # Cluster
        dbscan = DBSCANClustering(eps=0.5, min_samples=5)
        labels = dbscan.fit_predict(X)
        
        # Score and rank
        scorer = ImpactScorer()
        
        # Group by cluster
        clusters_dict = {}
        for event, label in zip(events, labels):
            if label == -1:
                continue  # Skip noise
            if label not in clusters_dict:
                clusters_dict[label] = []
            clusters_dict[label].append(event)
        
        # Create cluster summaries
        self._clusters_cache = []
        for cluster_id, cluster_events in clusters_dict.items():
            impact = scorer.score_cluster(cluster_events, events)
            
            # Get timestamps
            timestamps = [
                e.ingestion_timestamp for e in cluster_events
            ]
            first_seen = min(timestamps).isoformat()
            last_seen = max(timestamps).isoformat()
            
            # Get top exception
            exceptions = [e.exception_type for e in cluster_events]
            top_exception = max(set(exceptions), key=exceptions.count)
            
            # Count unique devices
            device_models = set(
                e.device_model for e in cluster_events
                if e.device_model
            )
            
            summary = ClusterSummary(
                cluster_id=cluster_id,
                impact_score=round(impact, 3),
                crash_count=len(cluster_events),
                affected_devices=len(device_models),
                top_exception=top_exception,
                first_seen=first_seen,
                last_seen=last_seen
            )
            
            self._clusters_cache.append(summary)
            
            # Create detail object
            os_versions = set(
                e.os_version for e in cluster_events
                if e.os_version
            )
            
            sample_stack = []
            if cluster_events and cluster_events[0].stack_trace:
                sample_stack = cluster_events[0].stack_trace[:5]
            
            detail = ClusterDetail(
                cluster_id=cluster_id,
                impact_score=round(impact, 3),
                crash_count=len(cluster_events),
                affected_devices=len(device_models),
                top_exception=top_exception,
                first_seen=first_seen,
                last_seen=last_seen,
                sample_stack=sample_stack,
                device_models=sorted(list(device_models)),
                os_versions=sorted(list(os_versions))
            )
            
            self._cluster_details_cache[cluster_id] = detail
        
        # Sort by impact
        self._clusters_cache.sort(
            key=lambda x: x.impact_score,
            reverse=True
        )
    
    def _generate_sample_crashes(self) -> List[CrashEvent]:
        """Generate sample crash data for demo."""
        events = []
        base_time = datetime.now()
        
        # Cluster 1: Launch crashes (high impact)
        for i in range(30):
            from datetime import timedelta
            events.append(CrashEvent(
                raw_log_hash=hashlib.sha256(
                    f"launch-{i}".encode()
                ).hexdigest(),
                platform="iOS",
                exception_type="EXC_BAD_ACCESS",
                signal="SIGSEGV",
                crashed_thread=0,
                process_name="MyApp",
                device_model=f"iPhone15,{i % 3}",
                os_version=f"iOS 17.{i % 2}",
                app_version="2.5.0",
                ingestion_timestamp=base_time - timedelta(hours=i),
                stack_trace=[
                    "AppDelegate.swift:67 - applicationDidFinishLaunching",
                    "CoreDataManager.swift:34 - initPersistentContainer"
                ],
                stack_depth=2
            ))
        
        # Cluster 2: Memory issues (moderate impact)
        for i in range(50):
            from datetime import timedelta
            events.append(CrashEvent(
                raw_log_hash=hashlib.sha256(
                    f"memory-{i}".encode()
                ).hexdigest(),
                platform="iOS",
                exception_type="NSInternalInconsistencyException",
                signal="UNKNOWN",
                crashed_thread=3,
                process_name="MyApp",
                device_model=f"iPhone{12 + (i % 4)},1",
                os_version=f"iOS 17.{i % 5}",
                app_version="2.5.0",
                ingestion_timestamp=base_time - timedelta(days=i % 7),
                stack_trace=[
                    "ImageProcessor.swift:156 - processLargeImage",
                    "CacheManager.swift:89 - storeImage"
                ],
                stack_depth=2
            ))
        
        # Cluster 3: UI crashes (low impact)
        for i in range(15):
            from datetime import timedelta
            events.append(CrashEvent(
                raw_log_hash=hashlib.sha256(
                    f"ui-{i}".encode()
                ).hexdigest(),
                platform="iOS",
                exception_type="NSRangeException",
                signal="UNKNOWN",
                crashed_thread=0,
                process_name="MyApp",
                device_model="iPad13,8",
                os_version="iOS 16.4",
                app_version="2.4.0",
                ingestion_timestamp=base_time - timedelta(days=20 + i),
                stack_trace=[
                    "TableViewController.swift:234 - didSelectRowAt"
                ],
                stack_depth=1
            ))
        
        return events
    
    def list_clusters(
        self,
        min_impact: Optional[float] = None,
        limit: int = 20,
        offset: int = 0
    ) -> Tuple[List[ClusterSummary], int]:
        """
        List clusters with pagination and filtering.
        
        Args:
            min_impact: Minimum impact score filter
            limit: Number of results
            offset: Pagination offset
            
        Returns:
            Tuple of (clusters, total_count)
        """
        self._ensure_initialized()
        
        # Filter by impact
        filtered = self._clusters_cache
        if min_impact is not None:
            filtered = [
                c for c in filtered
                if c.impact_score >= min_impact
            ]
        
        total = len(filtered)
        
        # Paginate
        paginated = filtered[offset:offset + limit]
        
        return paginated, total
    
    def get_cluster(self, cluster_id: int) -> Optional[ClusterDetail]:
        """
        Get cluster details by ID.
        
        Args:
            cluster_id: Cluster identifier
            
        Returns:
            ClusterDetail or None if not found
        """
        self._ensure_initialized()
        
        return self._cluster_details_cache.get(cluster_id)
