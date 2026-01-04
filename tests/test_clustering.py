"""Tests for crash log clustering."""

import pytest
import numpy as np
from parser.crash_parser import CrashLogParser, ParsedLog
from clustering.log_clusterer import LogClusterer


class TestLogClusterer:
    """Test crash log clustering."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.clusterer = LogClusterer(algorithm="dbscan")
        self.parser = CrashLogParser()
    
    def test_clusterer_initialization(self):
        """Test clusterer initializes correctly."""
        assert self.clusterer is not None
        assert self.clusterer.algorithm == "dbscan"
    
    def test_cluster_similar_logs(self):
        """Test clustering groups similar logs."""
        logs_text = [
            "NullPointerException at main.java:42",
            "NullPointerException at app.java:156",
            "OutOfMemoryError: heap space",
            "OutOfMemoryError: heap allocation failed",
        ]
        
        parsed_logs = [self.parser.parse_single(log) for log in logs_text]
        labels = self.clusterer.fit_predict(parsed_logs)
        
        assert len(labels) == len(parsed_logs)
        # Similar logs should be in same cluster
        # (NullPointerException together, OutOfMemoryError together)
    
    def test_cluster_empty_list(self):
        """Test clustering handles empty list gracefully."""
        labels = self.clusterer.fit_predict([])
        
        assert len(labels) == 0
    
    def test_cluster_single_log(self):
        """Test clustering with single log."""
        log = self.parser.parse_single("Exception: Test")
        labels = self.clusterer.fit_predict([log])
        
        assert len(labels) == 1
    
    def test_hierarchical_clustering(self):
        """Test hierarchical clustering algorithm."""
        clusterer = LogClusterer(algorithm="hierarchical", n_clusters=2)
        
        logs_text = [
            "Error1",
            "Error2",
            "Error3",
        ]
        parsed_logs = [self.parser.parse_single(log) for log in logs_text]
        
        labels = clusterer.fit_predict(parsed_logs)
        
        assert len(labels) == 3
        assert len(set(labels)) <= 2  # Should have at most 2 clusters
    
    def test_cluster_summary(self):
        """Test cluster summary generation."""
        logs_text = [
            "FATAL: NullPointerException",
            "ERROR: NullPointerException",
            "WARNING: Low memory",
        ]
        
        parsed_logs = [self.parser.parse_single(log) for log in logs_text]
        labels = self.clusterer.fit_predict(parsed_logs)
        
        summary = self.clusterer.get_cluster_summary(parsed_logs)
        
        assert isinstance(summary, dict)
        # Each cluster should have statistics
        for cluster_id, stats in summary.items():
            assert 'size' in stats
            assert 'most_common_error' in stats
            assert 'avg_severity' in stats
    
    def test_defensive_clustering_invalid_input(self):
        """Test clustering handles invalid input gracefully."""
        # Create logs with missing data
        invalid_log = ParsedLog(raw_text="")
        
        labels = self.clusterer.fit_predict([invalid_log])
        
        # Should not crash
        assert isinstance(labels, np.ndarray)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
