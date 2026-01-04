"""
Base interface for clustering algorithms.

Defines the contract all clustering implementations must follow.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any
import numpy as np


class ClusteringAlgorithm(ABC):
    """
    Abstract base class for clustering algorithms.
    
    All clustering implementations (DBSCAN, K-Means, etc.) must
    inherit from this class and implement the required methods.
    """
    
    @abstractmethod
    def fit(self, X: np.ndarray):
        """
        Fit the clustering algorithm to data.
        
        Args:
            X: Feature matrix (n_samples, n_features)
        """
        pass
    
    @abstractmethod
    def fit_predict(self, X: np.ndarray) -> np.ndarray:
        """
        Fit to data and return cluster labels.
        
        Args:
            X: Feature matrix (n_samples, n_features)
            
        Returns:
            Cluster labels for each sample
        """
        pass
    
    @abstractmethod
    def get_cluster_info(self) -> Dict[str, Any]:
        """
        Get information about the clustering results.
        
        Returns:
            Dictionary with cluster statistics
        """
        pass
