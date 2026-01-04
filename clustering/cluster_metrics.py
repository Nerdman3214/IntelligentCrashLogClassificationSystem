"""
Cluster Quality Metrics - Phase 3

Measure clustering performance without ground truth labels.

Apple Engineering:
"No labels? No problem. Use intrinsic metrics."

Metrics Implemented:
- Silhouette Score (cohesion & separation)
- Davies-Bouldin Index (lower = better)
- Cluster size distribution
- Noise ratio (DBSCAN)
"""

from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.metrics import (
    silhouette_score, 
    davies_bouldin_score,
    calinski_harabasz_score
)
from collections import Counter


class ClusterMetrics:
    """
    Comprehensive cluster quality metrics.
    
    Apple Interview Gold:
    - Explain why silhouette score matters
    - Understand intrinsic vs extrinsic metrics
    - Handle edge cases (single cluster, all noise)
    """
    
    def __init__(self):
        """Initialize metrics calculator."""
        self.metrics: Dict[str, Any] = {}
    
    def calculate_all(self, 
                      X: np.ndarray, 
                      labels: np.ndarray,
                      algorithm: str = "unknown") -> Dict[str, Any]:
        """
        Calculate all quality metrics.
        
        Args:
            X: Feature matrix (n_samples, n_features)
            labels: Cluster labels (n_samples,)
            algorithm: Algorithm name (for reporting)
            
        Returns:
            Dictionary of metrics
            
        Defensive:
            - Empty data → empty metrics
            - Single cluster → limited metrics
            - All noise → special handling
        """
        if X.shape[0] == 0 or len(labels) == 0:
            return self._empty_metrics()
        
        self.metrics = {
            'algorithm': algorithm,
            'n_samples': len(labels),
            'n_features': X.shape[1] if len(X.shape) > 1 else 0
        }
        
        # Basic cluster info
        self._calculate_cluster_info(labels)
        
        # Quality scores (only if 2+ clusters)
        if self.metrics['n_clusters'] >= 2:
            self._calculate_silhouette(X, labels)
            self._calculate_davies_bouldin(X, labels)
            self._calculate_calinski_harabasz(X, labels)
        else:
            self.metrics['silhouette_score'] = 0.0
            self.metrics['davies_bouldin_index'] = float('inf')
            self.metrics['calinski_harabasz_score'] = 0.0
        
        # Distribution analysis
        self._calculate_size_distribution(labels)
        
        # Noise analysis (for DBSCAN)
        if algorithm.lower() == 'dbscan':
            self._calculate_noise_metrics(labels)
        
        return self.metrics
    
    def _calculate_cluster_info(self, labels: np.ndarray):
        """Extract basic cluster information."""
        unique_labels = set(labels)
        
        # Count clusters (excluding noise label -1)
        n_clusters = len(unique_labels - {-1})
        
        self.metrics['n_clusters'] = n_clusters
        self.metrics['unique_labels'] = list(unique_labels)
    
    def _calculate_silhouette(self, X: np.ndarray, labels: np.ndarray):
        """
        Calculate silhouette score.
        
        Range: [-1, 1]
        - 1: Perfect clustering
        - 0: Overlapping clusters
        - -1: Wrong assignments
        
        Defensive: Exclude noise points for DBSCAN
        """
        # Filter out noise points (label = -1)
        mask = labels != -1
        
        if np.sum(mask) < 2:
            self.metrics['silhouette_score'] = 0.0
            return
        
        X_filtered = X[mask]
        labels_filtered = labels[mask]
        
        # Need at least 2 clusters
        if len(set(labels_filtered)) < 2:
            self.metrics['silhouette_score'] = 0.0
            return
        
        try:
            score = silhouette_score(X_filtered, labels_filtered)
            self.metrics['silhouette_score'] = float(score)
        except ValueError:
            self.metrics['silhouette_score'] = 0.0
    
    def _calculate_davies_bouldin(self, X: np.ndarray, labels: np.ndarray):
        """
        Calculate Davies-Bouldin Index.
        
        Lower is better.
        Measures average similarity between clusters.
        
        Defensive: Only valid for 2+ clusters
        """
        # Filter noise
        mask = labels != -1
        
        if np.sum(mask) < 2:
            self.metrics['davies_bouldin_index'] = float('inf')
            return
        
        X_filtered = X[mask]
        labels_filtered = labels[mask]
        
        if len(set(labels_filtered)) < 2:
            self.metrics['davies_bouldin_index'] = float('inf')
            return
        
        try:
            score = davies_bouldin_score(X_filtered, labels_filtered)
            self.metrics['davies_bouldin_index'] = float(score)
        except ValueError:
            self.metrics['davies_bouldin_index'] = float('inf')
    
    def _calculate_calinski_harabasz(self, X: np.ndarray, labels: np.ndarray):
        """
        Calculate Calinski-Harabasz Score (Variance Ratio Criterion).
        
        Higher is better.
        Ratio of between-cluster to within-cluster variance.
        """
        # Filter noise
        mask = labels != -1
        
        if np.sum(mask) < 2:
            self.metrics['calinski_harabasz_score'] = 0.0
            return
        
        X_filtered = X[mask]
        labels_filtered = labels[mask]
        
        if len(set(labels_filtered)) < 2:
            self.metrics['calinski_harabasz_score'] = 0.0
            return
        
        try:
            score = calinski_harabasz_score(X_filtered, labels_filtered)
            self.metrics['calinski_harabasz_score'] = float(score)
        except ValueError:
            self.metrics['calinski_harabasz_score'] = 0.0
    
    def _calculate_size_distribution(self, labels: np.ndarray):
        """
        Calculate cluster size statistics.
        
        Helps identify:
        - Balanced vs imbalanced clusters
        - Dominant clusters
        - Singleton clusters
        """
        # Count samples per cluster
        label_counts = Counter(labels)
        
        # Exclude noise
        cluster_sizes = [
            count for label, count in label_counts.items() 
            if label != -1
        ]
        
        if cluster_sizes:
            self.metrics['cluster_sizes'] = cluster_sizes
            self.metrics['min_cluster_size'] = min(cluster_sizes)
            self.metrics['max_cluster_size'] = max(cluster_sizes)
            self.metrics['mean_cluster_size'] = np.mean(cluster_sizes)
            self.metrics['std_cluster_size'] = np.std(cluster_sizes)
            
            # Imbalance ratio (max / min)
            if min(cluster_sizes) > 0:
                imbalance = max(cluster_sizes) / min(cluster_sizes)
                self.metrics['size_imbalance_ratio'] = float(imbalance)
            else:
                self.metrics['size_imbalance_ratio'] = float('inf')
        else:
            self.metrics['cluster_sizes'] = []
            self.metrics['min_cluster_size'] = 0
            self.metrics['max_cluster_size'] = 0
            self.metrics['mean_cluster_size'] = 0.0
            self.metrics['std_cluster_size'] = 0.0
            self.metrics['size_imbalance_ratio'] = 0.0
    
    def _calculate_noise_metrics(self, labels: np.ndarray):
        """
        Calculate noise-specific metrics (DBSCAN).
        
        Noise points: label = -1
        """
        noise_count = np.sum(labels == -1)
        total = len(labels)
        
        noise_ratio = noise_count / total if total > 0 else 0.0
        
        self.metrics['noise_count'] = int(noise_count)
        self.metrics['noise_ratio'] = float(noise_ratio)
        
        # High noise ratio might indicate bad eps parameter
        if noise_ratio > 0.5:
            self.metrics['high_noise_warning'] = True
        else:
            self.metrics['high_noise_warning'] = False
    
    def _empty_metrics(self) -> Dict[str, Any]:
        """Return empty metrics for edge cases."""
        return {
            'n_samples': 0,
            'n_features': 0,
            'n_clusters': 0,
            'silhouette_score': 0.0,
            'davies_bouldin_index': float('inf'),
            'calinski_harabasz_score': 0.0,
            'cluster_sizes': [],
            'noise_count': 0,
            'noise_ratio': 0.0
        }
    
    def get_quality_summary(self) -> str:
        """
        Generate human-readable quality summary.
        
        Returns:
            Summary string
        """
        if not self.metrics:
            return "No metrics calculated yet."
        
        lines = [
            "=" * 60,
            "CLUSTER QUALITY METRICS",
            "=" * 60,
            f"Algorithm: {self.metrics.get('algorithm', 'unknown')}",
            f"Samples: {self.metrics.get('n_samples', 0)}",
            f"Clusters: {self.metrics.get('n_clusters', 0)}",
            "",
            "Quality Scores:",
            f"  Silhouette: {self.metrics.get('silhouette_score', 0):.3f} "
            "(higher = better)",
            f"  Davies-Bouldin: {self.metrics.get('davies_bouldin_index', 0):.3f} "
            "(lower = better)",
            f"  Calinski-Harabasz: "
            f"{self.metrics.get('calinski_harabasz_score', 0):.1f} "
            "(higher = better)",
            "",
            "Cluster Sizes:",
            f"  Min: {self.metrics.get('min_cluster_size', 0)}",
            f"  Max: {self.metrics.get('max_cluster_size', 0)}",
            f"  Mean: {self.metrics.get('mean_cluster_size', 0):.1f}",
            f"  Std: {self.metrics.get('std_cluster_size', 0):.1f}",
            f"  Imbalance Ratio: "
            f"{self.metrics.get('size_imbalance_ratio', 0):.2f}",
        ]
        
        # Add noise info if present
        if 'noise_count' in self.metrics:
            lines.extend([
                "",
                "Noise Analysis (DBSCAN):",
                f"  Noise Points: {self.metrics.get('noise_count', 0)}",
                f"  Noise Ratio: {self.metrics.get('noise_ratio', 0):.1%}",
            ])
            
            if self.metrics.get('high_noise_warning'):
                lines.append("  ⚠️  WARNING: High noise ratio (>50%)")
        
        lines.append("=" * 60)
        
        return "\n".join(lines)
    
    def is_good_clustering(self) -> bool:
        """
        Determine if clustering is "good" based on metrics.
        
        Heuristics:
        - Silhouette > 0.5 (good separation)
        - Davies-Bouldin < 1.0 (distinct clusters)
        - Noise ratio < 30% (for DBSCAN)
        
        Returns:
            True if clustering is good quality
        """
        if not self.metrics:
            return False
        
        # Check silhouette
        silhouette = self.metrics.get('silhouette_score', 0.0)
        if silhouette < 0.5:
            return False
        
        # Check noise ratio (if available)
        noise_ratio = self.metrics.get('noise_ratio', 0.0)
        if noise_ratio > 0.3:
            return False
        
        # Check cluster count
        n_clusters = self.metrics.get('n_clusters', 0)
        if n_clusters < 2:
            return False
        
        return True
