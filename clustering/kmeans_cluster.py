"""
K-Means Clustering - Phase 3

Alternative clustering algorithm for crash grouping.

Apple Engineering Note:
"K-Means works when you know roughly how many crash types to expect."

When to use K-Means vs DBSCAN:
- K-Means: Large datasets, known K, spherical clusters
- DBSCAN: Unknown K, arbitrary shapes, noisy data

For crash logs: DBSCAN usually better, but K-Means is faster.
"""

from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.cluster import KMeans as SklearnKMeans
from sklearn.metrics import silhouette_score

from clustering.base import ClusteringAlgorithm


class KMeansClustering(ClusteringAlgorithm):
    """
    K-Means clustering for crash logs.
    
    Apple Interview Points:
    - Explain K-Means vs DBSCAN tradeoffs
    - Understand elbow method for choosing K
    - Handle edge cases (K > n_samples)
    """
    
    def __init__(self, 
                 n_clusters: int = 5,
                 random_state: int = 42,
                 max_iter: int = 300):
        """
        Initialize K-Means clusterer.
        
        Args:
            n_clusters: Number of clusters (must specify)
            random_state: For reproducibility
            max_iter: Maximum iterations
        """
        self.n_clusters = n_clusters
        self.random_state = random_state
        self.max_iter = max_iter
        
        self.model: Optional[SklearnKMeans] = None
        self.labels_: Optional[np.ndarray] = None
        self.cluster_centers_: Optional[np.ndarray] = None
    
    def fit(self, X: np.ndarray) -> 'KMeansClustering':
        """
        Fit K-Means to feature matrix.
        
        Defensive:
            - Empty X → single cluster
            - K > n_samples → reduce K
            - Single sample → single cluster
        
        Args:
            X: Feature matrix (n_samples, n_features)
            
        Returns:
            self for chaining
        """
        # Defensive: Handle edge cases
        if X.shape[0] == 0:
            self.labels_ = np.array([])
            self.cluster_centers_ = np.array([])
            return self
        
        if X.shape[0] == 1:
            # Single sample → single cluster
            self.labels_ = np.array([0])
            self.cluster_centers_ = X
            return self
        
        # Defensive: K must not exceed n_samples
        effective_k = min(self.n_clusters, X.shape[0])
        
        # Fit K-Means
        self.model = SklearnKMeans(
            n_clusters=effective_k,
            random_state=self.random_state,
            max_iter=self.max_iter,
            n_init=10  # Try 10 initializations for stability
        )
        
        self.labels_ = self.model.fit_predict(X)
        self.cluster_centers_ = self.model.cluster_centers_
        
        return self
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        Predict cluster labels for new data.
        
        Args:
            X: New feature matrix
            
        Returns:
            Cluster labels
        """
        if self.model is None:
            raise RuntimeError("Must call fit() before predict()")
        
        if X.shape[0] == 0:
            return np.array([])
        
        return self.model.predict(X)
    
    def fit_predict(self, X: np.ndarray) -> np.ndarray:
        """
        Fit and return cluster labels.
        
        Args:
            X: Feature matrix
            
        Returns:
            Cluster labels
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
                'cluster_sizes': [],
                'inertia': 0.0
            }
        
        # Count samples per cluster
        cluster_sizes = []
        for label in range(self.n_clusters):
            count = np.sum(self.labels_ == label)
            cluster_sizes.append(count)
        
        inertia = self.model.inertia_ if self.model else 0.0
        
        return {
            'n_clusters': self.n_clusters,
            'cluster_sizes': cluster_sizes,
            'inertia': inertia,
            'total_samples': len(self.labels_)
        }
    
    def get_params(self) -> Dict[str, Any]:
        """Get algorithm parameters."""
        return {
            'algorithm': 'K-Means',
            'n_clusters': self.n_clusters,
            'random_state': self.random_state,
            'max_iter': self.max_iter
        }
    
    def calculate_silhouette(self, X: np.ndarray) -> float:
        """
        Calculate silhouette score for clustering quality.
        
        Higher score = better clustering (range: -1 to 1)
        
        Defensive:
            - Too few samples → return 0.0
            - Single cluster → return 0.0
        
        Args:
            X: Original feature matrix
            
        Returns:
            Silhouette score or 0.0 if undefined
        """
        if self.labels_ is None or X.shape[0] < 2:
            return 0.0
        
        # Need at least 2 clusters for silhouette
        unique_labels = len(np.unique(self.labels_))
        if unique_labels < 2:
            return 0.0
        
        try:
            score = silhouette_score(X, self.labels_)
            return float(score)
        except ValueError:
            return 0.0


class ElbowMethodSelector:
    """
    Choose optimal K using elbow method.
    
    Apple Engineering: "Let data decide K, not guesswork."
    
    Strategy: Try K=2..10, plot inertia, find elbow.
    """
    
    def __init__(self, 
                 k_range: List[int] = None,
                 random_state: int = 42):
        """
        Initialize elbow method selector.
        
        Args:
            k_range: List of K values to try
            random_state: For reproducibility
        """
        self.k_range = k_range or list(range(2, 11))
        self.random_state = random_state
        
        self.inertias: List[float] = []
        self.silhouettes: List[float] = []
        self.best_k: Optional[int] = None
    
    def fit(self, X: np.ndarray) -> 'KMeansClustering':
        """
        Try different K values and return best model.
        
        "Best" is highest silhouette score.
        
        Args:
            X: Feature matrix
            
        Returns:
            Best K-Means model
        """
        best_model = None
        best_score = -1.0
        
        for k in self.k_range:
            if k > X.shape[0]:
                continue  # Skip if K > n_samples
            
            model = KMeansClustering(
                n_clusters=k,
                random_state=self.random_state
            )
            model.fit(X)
            
            # Calculate metrics
            info = model.get_cluster_info()
            silhouette = model.calculate_silhouette(X)
            
            self.inertias.append(info['inertia'])
            self.silhouettes.append(silhouette)
            
            # Track best by silhouette
            if silhouette > best_score:
                best_score = silhouette
                self.best_k = k
                best_model = model
        
        return best_model if best_model else KMeansClustering(n_clusters=2)
    
    def get_elbow_data(self) -> Dict[str, List]:
        """
        Get data for elbow plot.
        
        Returns:
            k_values, inertias, silhouettes
        """
        return {
            'k_values': self.k_range[:len(self.inertias)],
            'inertias': self.inertias,
            'silhouettes': self.silhouettes,
            'best_k': self.best_k
        }
