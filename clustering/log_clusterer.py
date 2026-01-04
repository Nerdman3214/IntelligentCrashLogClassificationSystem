"""
Crash log clustering using machine learning.

Groups similar crash logs using DBSCAN and hierarchical clustering.
"""

from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.cluster import DBSCAN, AgglomerativeClustering
from sklearn.preprocessing import StandardScaler
import structlog

from parser.crash_parser import ParsedLog
from feature_extraction.text_features import TextFeatureExtractor
from feature_extraction.semantic_features import SemanticFeatureExtractor

logger = structlog.get_logger(__name__)


class LogClusterer:
    """Cluster similar crash logs."""
    
    def __init__(
        self,
        algorithm: str = "dbscan",
        eps: float = 0.5,
        min_samples: int = 2,
        n_clusters: Optional[int] = None,
    ):
        """
        Initialize log clusterer.
        
        Args:
            algorithm: Clustering algorithm ('dbscan' or 'hierarchical')
            eps: DBSCAN epsilon parameter
            min_samples: DBSCAN minimum samples
            n_clusters: Number of clusters for hierarchical clustering
        """
        self.algorithm = algorithm
        self.eps = eps
        self.min_samples = min_samples
        self.n_clusters = n_clusters
        
        self.text_extractor = TextFeatureExtractor()
        self.semantic_extractor = SemanticFeatureExtractor()
        self.scaler = StandardScaler()
        
        self.labels_: Optional[np.ndarray] = None
        self.features_: Optional[np.ndarray] = None
    
    def fit_predict(self, logs: List[ParsedLog]) -> np.ndarray:
        """
        Cluster crash logs.
        
        Args:
            logs: List of ParsedLog objects
            
        Returns:
            Cluster labels for each log
        """
        try:
            if not logs:
                logger.warning("No logs to cluster")
                return np.array([])
            
            # Extract features
            logger.info("Extracting features", n_logs=len(logs))
            text_features = self.text_extractor.extract_features(logs)
            
            # Optionally add semantic features
            # semantic_features = self.semantic_extractor.extract_embeddings(logs)
            # features = np.hstack([text_features, semantic_features])
            
            features = text_features
            
            # Normalize features
            features_scaled = self.scaler.fit_transform(features)
            self.features_ = features_scaled
            
            # Perform clustering
            if self.algorithm == "dbscan":
                labels = self._cluster_dbscan(features_scaled)
            elif self.algorithm == "hierarchical":
                labels = self._cluster_hierarchical(features_scaled)
            else:
                logger.error("Unknown clustering algorithm", algorithm=self.algorithm)
                return np.zeros(len(logs), dtype=int)
            
            self.labels_ = labels
            
            # Log clustering results
            n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
            n_noise = list(labels).count(-1) if -1 in labels else 0
            
            logger.info("Clustering complete",
                       algorithm=self.algorithm,
                       n_clusters=n_clusters,
                       n_noise=n_noise,
                       n_logs=len(logs))
            
            return labels
            
        except Exception as e:
            logger.error("Clustering failed", error=str(e))
            # Return all logs in single cluster rather than crashing
            return np.zeros(len(logs), dtype=int)
    
    def _cluster_dbscan(self, features: np.ndarray) -> np.ndarray:
        """Perform DBSCAN clustering."""
        try:
            clusterer = DBSCAN(
                eps=self.eps,
                min_samples=self.min_samples,
                metric='euclidean',
            )
            labels = clusterer.fit_predict(features)
            return labels
        except Exception as e:
            logger.error("DBSCAN clustering failed", error=str(e))
            return np.zeros(len(features), dtype=int)
    
    def _cluster_hierarchical(self, features: np.ndarray) -> np.ndarray:
        """Perform hierarchical clustering."""
        try:
            n_clusters = self.n_clusters or min(5, len(features))
            
            clusterer = AgglomerativeClustering(
                n_clusters=n_clusters,
                linkage='ward',
            )
            labels = clusterer.fit_predict(features)
            return labels
        except Exception as e:
            logger.error("Hierarchical clustering failed", error=str(e))
            return np.zeros(len(features), dtype=int)
    
    def get_cluster_summary(self, logs: List[ParsedLog]) -> Dict[int, Dict[str, Any]]:
        """
        Get summary of each cluster.
        
        Args:
            logs: Original list of ParsedLog objects
            
        Returns:
            Dictionary mapping cluster_id to summary stats
        """
        if self.labels_ is None:
            logger.warning("No clustering performed yet")
            return {}
        
        try:
            summaries = {}
            
            for cluster_id in set(self.labels_):
                mask = self.labels_ == cluster_id
                cluster_logs = [log for i, log in enumerate(logs) if mask[i]]
                
                # Compute cluster statistics
                error_types = [log.error_type for log in cluster_logs 
                              if log.error_type and log.error_type != "UNKNOWN"]
                
                most_common_error = max(set(error_types), key=error_types.count) if error_types else "UNKNOWN"
                
                severities = [log.severity for log in cluster_logs]
                avg_severity = self._compute_avg_severity(severities)
                
                summaries[int(cluster_id)] = {
                    'size': len(cluster_logs),
                    'most_common_error': most_common_error,
                    'avg_severity': avg_severity,
                    'severity_distribution': {
                        severity: severities.count(severity)
                        for severity in set(severities)
                    },
                }
            
            return summaries
            
        except Exception as e:
            logger.error("Cluster summary generation failed", error=str(e))
            return {}
    
    def _compute_avg_severity(self, severities: List[str]) -> str:
        """Compute average severity level."""
        severity_values = {'FATAL': 4, 'ERROR': 3, 'WARNING': 2, 'INFO': 1, 'UNKNOWN': 0}
        
        values = [severity_values.get(s, 0) for s in severities]
        avg = np.mean(values) if values else 0
        
        # Map back to severity level
        for severity, value in sorted(severity_values.items(), key=lambda x: -x[1]):
            if avg >= value:
                return severity
        
        return 'UNKNOWN'
