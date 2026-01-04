"""
Clustering module for grouping similar crash logs.

Phase 3 Components:
- CrashVectorizer: Convert crashes to numerical vectors
- DBSCANClustering: Density-based clustering (preferred)
- KMeansClustering: K-Means alternative
- ClusterMetrics: Quality assessment without labels
"""

# Base interface
from .base import ClusteringAlgorithm

# Phase 3 exports
from .vectorizer import CrashVectorizer
from .dbscan_cluster import DBSCANClustering, DBSCANAutoTune
from .kmeans_cluster import KMeansClustering, ElbowMethodSelector
from .cluster_metrics import ClusterMetrics

# Legacy (from earlier phases)
from .log_clusterer import LogClusterer
from .priority_detector import PriorityDetector

__all__ = [
    # Base
    "ClusteringAlgorithm",
    # Phase 3
    "CrashVectorizer",
    "DBSCANClustering",
    "DBSCANAutoTune",
    "KMeansClustering",
    "ElbowMethodSelector",
    "ClusterMetrics",
    # Legacy
    "LogClusterer",
    "PriorityDetector",
]
