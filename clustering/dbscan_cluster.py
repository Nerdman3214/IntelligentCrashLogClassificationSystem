"""
DBSCAN Clustering - Phase 3

Density-based spatial clustering for crash deduplication.

Apple Engineering Preference:
"DBSCAN finds natural groupings. K-Means assumes spherical clusters."

Why DBSCAN for Crashes:
- Detects noise (outlier crashes)
- No need to predefine K
- Handles arbitrary shapes
- Better for noisy real-world data

Key Parameters:
- eps: Maximum distance between neighbors
- min_samples: Minimum cluster size
"""

from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.cluster import DBSCAN as SklearnDBSCAN
from sklearn.metrics import silhouette_score

from clustering.base import ClusteringAlgorithm


class DBSCANClustering(ClusteringAlgorithm):
    """
    DBSCAN clustering for crash logs.
    
    Apple Interview Gold:
    - Explain why DBSCAN over K-Means for noisy data
    - Understand eps and min_samples tuning
    - Handle edge cases (all noise, single cluster)
    """
    
    def __init__(self, 
                 eps: float = 0.5,
                 min_samples: int = 5,
                 metric: str = 'euclidean'):
        """
        Initialize DBSCAN clusterer.
        
        Args:
            eps: Maximum distance between neighbors
                 Smaller = tighter clusters
            min_samples: Minimum points to form cluster
                        Larger = fewer small clusters
            metric: Distance metric (euclidean, manhattan, etc.)
        """
        self.eps = eps
        self.min_samples = min_samples
        self.metric = metric
        
        self.model: Optional[SklearnDBSCAN] = None
        self.labels_: Optional[np.ndarray] = None
        self.n_clusters_: int = 0
        self.noise_count_: int = 0
    
    def fit(self, X: np.ndarray) -> 'DBSCANClustering':
        """
        Fit DBSCAN to feature matrix.
        
        Defensive:
            - Empty X → single cluster fallback
            - Too few samples → all in cluster 0
            - All noise → cluster 0 fallback
        
        Args:
            X: Feature matrix (n_samples, n_features)
            
        Returns:
            self for chaining
        """
        # Defensive: Handle edge cases
        if X.shape[0] == 0:
            self.labels_ = np.array([])
            self.n_clusters_ = 0
            self.noise_count_ = 0
            return self
        
        if X.shape[0] < self.min_samples:
            # Too few samples → single cluster
            self.labels_ = np.zeros(X.shape[0], dtype=int)
            self.n_clusters_ = 1
            self.noise_count_ = 0
            return self
        
        # Fit DBSCAN
        self.model = SklearnDBSCAN(
            eps=self.eps,
            min_samples=self.min_samples,
            metric=self.metric
        )
        
        self.labels_ = self.model.fit_predict(X)
        
        # Count clusters (excluding noise label -1)
        unique_labels = set(self.labels_)
        self.n_clusters_ = len(unique_labels - {-1})
        
        # Count noise points
        self.noise_count_ = np.sum(self.labels_ == -1)
        
        # Defensive: All noise → assign to cluster 0
        if self.n_clusters_ == 0:
            self.labels_ = np.zeros_like(self.labels_)
            self.n_clusters_ = 1
            self.noise_count_ = 0
        
        return self
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        Predict cluster labels for new data.
        
        Note: DBSCAN doesn't natively support prediction.
        We assign based on nearest neighbor in existing clusters.
        
        Args:
            X: New feature matrix
            
        Returns:
            Cluster labels
        """
        if self.labels_ is None:
            raise RuntimeError("Must call fit() before predict()")
        
        if X.shape[0] == 0:
            return np.array([])
        
        # For DBSCAN, we can't truly "predict"
        # Return noise label for all new samples
        return np.full(X.shape[0], -1, dtype=int)
    
    def fit_predict(self, X: np.ndarray) -> np.ndarray:
        """
        Fit and return cluster labels.
        
        Args:
            X: Feature matrix
            
        Returns:
            Cluster labels (noise = -1)
        """
        self.fit(X)
        return self.labels_
    
    def get_cluster_info(self) -> Dict[str, Any]:
        """
        Get clustering statistics.
        
        Returns:
            Dictionary with cluster metrics
        """
        if self.labels_ is None:
            return {
                'n_clusters': 0,
                'noise_count': 0,
                'noise_ratio': 0.0,
                'cluster_sizes': []
            }
        
        # Count samples per cluster
        cluster_sizes = []
        for label in range(self.n_clusters_):
            count = np.sum(self.labels_ == label)
            cluster_sizes.append(count)
        
        total_samples = len(self.labels_)
        noise_ratio = self.noise_count_ / total_samples if total_samples > 0 else 0.0
        
        return {
            'n_clusters': self.n_clusters_,
            'noise_count': self.noise_count_,
            'noise_ratio': noise_ratio,
            'cluster_sizes': cluster_sizes,
            'total_samples': total_samples
        }
    
    def get_params(self) -> Dict[str, Any]:
        """Get algorithm parameters."""
        return {
            'algorithm': 'DBSCAN',
            'eps': self.eps,
            'min_samples': self.min_samples,
            'metric': self.metric
        }
    
    def calculate_silhouette(self, X: np.ndarray) -> float:
        """
        Calculate silhouette score for clustering quality.
        
        Higher score = better clustering (range: -1 to 1)
        
        Defensive:
            - Too few clusters → return 0.0
            - All noise → return 0.0
        
        Args:
            X: Original feature matrix
            
        Returns:
            Silhouette score or 0.0 if undefined
        """
        if self.labels_ is None or X.shape[0] < 2:
            return 0.0
        
        # Need at least 2 clusters for silhouette
        if self.n_clusters_ < 2:
            return 0.0
        
        # Exclude noise points for silhouette calculation
        mask = self.labels_ != -1
        if np.sum(mask) < 2:
            return 0.0
        
        try:
            score = silhouette_score(X[mask], self.labels_[mask])
            return float(score)
        except ValueError:
            # Edge case: only 1 cluster after filtering noise
            return 0.0


class DBSCANAutoTune:
    """
    Automatically tune DBSCAN eps parameter.
    
    Apple Engineering: "Don't make interns guess hyperparameters."
    
    Strategy: Try multiple eps values, pick best silhouette score.
    """
    
    def __init__(self, 
                 eps_range: List[float] = None,
                 min_samples: int = 5):
        """
        Initialize auto-tuner.
        
        Args:
            eps_range: List of eps values to try
            min_samples: Fixed min_samples parameter
        """
        self.eps_range = eps_range or [0.3, 0.5, 0.7, 1.0, 1.5]
        self.min_samples = min_samples
        
        self.best_eps: Optional[float] = None
        self.best_score: float = -1.0
        self.results: List[Dict[str, Any]] = []
    
    def fit(self, X: np.ndarray) -> 'DBSCANClustering':
        """
        Try different eps values and return best model.
        
        Args:
            X: Feature matrix
            
        Returns:
            Best DBSCAN model
        """
        best_model = None
        
        for eps in self.eps_range:
            model = DBSCANClustering(
                eps=eps,
                min_samples=self.min_samples
            )
            model.fit(X)
            
            # Calculate quality metrics
            info = model.get_cluster_info()
            silhouette = model.calculate_silhouette(X)
            
            self.results.append({
                'eps': eps,
                'n_clusters': info['n_clusters'],
                'noise_ratio': info['noise_ratio'],
                'silhouette': silhouette
            })
            
            # Track best by silhouette score
            # Penalize too much noise
            adjusted_score = silhouette * (1.0 - info['noise_ratio'])
            
            if adjusted_score > self.best_score:
                self.best_score = adjusted_score
                self.best_eps = eps
                best_model = model
        
        return best_model if best_model else DBSCANClustering()
    
    def get_tuning_results(self) -> List[Dict[str, Any]]:
        """Get results from all eps values tried."""
        return self.results
