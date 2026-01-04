"""Tests for priority detection."""

import pytest
from parser.crash_parser import CrashLogParser
from clustering.priority_detector import PriorityDetector


class TestPriorityDetector:
    """Test crash log priority detection."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.detector = PriorityDetector(threshold_score=7.0)
        self.parser = CrashLogParser()
    
    def test_detector_initialization(self):
        """Test detector initializes correctly."""
        assert self.detector is not None
        assert self.detector.threshold_score == 7.0
    
    def test_critical_crash_detection(self):
        """Test detection of critical crashes."""
        critical_log = "FATAL ERROR: SIGSEGV Segmentation fault"
        parsed = self.parser.parse_single(critical_log)
        
        priorities = self.detector.detect_priority([parsed])
        
        assert len(priorities) == 1
        assert priorities[0]['priority_level'] in ['CRITICAL', 'HIGH']
        assert priorities[0]['priority_score'] >= 6.0
    
    def test_low_priority_detection(self):
        """Test detection of low-priority logs."""
        info_log = "INFO: Application started successfully"
        parsed = self.parser.parse_single(info_log)
        
        priorities = self.detector.detect_priority([parsed])
        
        assert len(priorities) == 1
        assert priorities[0]['priority_level'] in ['LOW', 'MINIMAL']
    
    def test_priority_sorting(self):
        """Test priorities are sorted correctly."""
        logs_text = [
            "INFO: Normal operation",
            "FATAL: Crash detected",
            "WARNING: Low memory",
        ]
        
        parsed_logs = [self.parser.parse_single(log) for log in logs_text]
        priorities = self.detector.detect_priority(parsed_logs)
        
        # Should be sorted by priority score (descending)
        scores = [p['priority_score'] for p in priorities]
        assert scores == sorted(scores, reverse=True)
    
    def test_priority_reasons(self):
        """Test priority reasons are generated."""
        fatal_log = "FATAL: OutOfMemoryError - heap space"
        parsed = self.parser.parse_single(fatal_log)
        
        priorities = self.detector.detect_priority([parsed])
        
        assert len(priorities[0]['reasons']) > 0
    
    def test_high_priority_filter(self):
        """Test filtering high-priority logs."""
        logs_text = [
            "INFO: Started",
            "FATAL: Crash",
            "ERROR: Failed",
        ]
        
        parsed_logs = [self.parser.parse_single(log) for log in logs_text]
        priorities = self.detector.detect_priority(parsed_logs)
        
        high_priority = self.detector.get_high_priority_logs(priorities)
        
        # Should contain only logs above threshold
        assert all(p['priority_score'] >= 7.0 for p in high_priority)
    
    def test_defensive_priority_detection(self):
        """Test priority detection handles edge cases."""
        edge_cases = [
            "",
            "Random text",
            "A" * 10000,
        ]
        
        for case in edge_cases:
            parsed = self.parser.parse_single(case)
            priorities = self.detector.detect_priority([parsed])
            
            # Should not crash
            assert isinstance(priorities, list)
            assert len(priorities) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
