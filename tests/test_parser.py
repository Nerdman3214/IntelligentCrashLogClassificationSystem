"""Unit tests for crash log parser."""

import pytest
from datetime import datetime
from parser.crash_parser import CrashLogParser, ParsedLog, ParserMetrics


class TestCrashLogParser:
    """Test defensive crash log parser."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.parser = CrashLogParser()
    
    def test_parser_initialization(self):
        """Test parser initializes correctly."""
        assert self.parser is not None
        assert isinstance(self.parser.metrics, ParserMetrics)
        assert self.parser.metrics.total_logs == 0
    
    def test_parse_valid_crash_log(self):
        """Test parsing a valid crash log."""
        log_text = """
        Exception Type: NullPointerException
        Exception Message: Null object reference
        Date/Time: 2025-01-15 14:32:11
        
        Stack trace:
          at com.example.App.main(App.java:42)
          at com.example.App.run(App.java:23)
        """
        
        result = self.parser.parse_single(log_text)
        
        assert isinstance(result, ParsedLog)
        assert result.error_type == "NullPointerException"
        assert "Null object reference" in result.error_message
        assert len(result.stack_trace) > 0
        assert result.severity != "UNKNOWN"
    
    def test_parse_malformed_log(self):
        """Test parser handles malformed logs gracefully."""
        malformed = "This is just random text with no structure"
        
        result = self.parser.parse_single(malformed)
        
        # Parser should never crash
        assert isinstance(result, ParsedLog)
        assert result.raw_text == malformed
        # May have parse errors but should still return an object
    
    def test_parse_empty_log(self):
        """Test parser handles empty input."""
        result = self.parser.parse_single("")
        
        assert isinstance(result, ParsedLog)
        assert result.raw_text == ""
    
    def test_parse_very_long_log(self):
        """Test parser handles extremely long logs."""
        long_text = "A" * 100000  # 100K characters
        
        result = self.parser.parse_single(long_text)
        
        assert isinstance(result, ParsedLog)
        assert result is not None
    
    def test_severity_detection(self):
        """Test severity level detection."""
        fatal_log = "FATAL ERROR: System crash"
        result = self.parser.parse_single(fatal_log)
        assert result.severity == "FATAL"
        
        warning_log = "WARNING: Low memory"
        result = self.parser.parse_single(warning_log)
        assert result.severity == "WARNING"
    
    def test_batch_parsing(self):
        """Test parsing multiple logs."""
        batch = """
        Exception: Error1
        ---
        Exception: Error2
        ---
        Exception: Error3
        """
        
        results = self.parser.parse_batch(batch)
        
        assert len(results) >= 3
        assert all(isinstance(r, ParsedLog) for r in results)
    
    def test_file_parsing_nonexistent(self):
        """Test parsing nonexistent file doesn't crash."""
        results = self.parser.parse_file("/nonexistent/file.txt")
        
        # Should return empty list, not crash
        assert results == []
    
    def test_metrics_tracking(self):
        """Test parser tracks metrics correctly."""
        self.parser.parse_single("Exception: Test")
        self.parser.parse_single("Another exception")
        
        metrics = self.parser.get_metrics()
        
        assert metrics.total_logs == 2
        assert metrics.total_logs == metrics.successful_parses + metrics.failed_parses
    
    def test_unicode_handling(self):
        """Test parser handles Unicode characters."""
        unicode_log = "Exception: 错误 émoji 🚀"
        
        result = self.parser.parse_single(unicode_log)
        
        assert isinstance(result, ParsedLog)
        assert result is not None
    
    def test_special_characters(self):
        """Test parser handles special characters."""
        special = "Exception: \x00\x01\x02 null bytes & special \n\r\t chars"
        
        result = self.parser.parse_single(special)
        
        assert isinstance(result, ParsedLog)
    
    def test_timestamp_extraction(self):
        """Test timestamp extraction from various formats."""
        formats = [
            "2025-01-15 14:32:11",
            "01/15/2025 14:32:11",
            "Jan 15 14:32:11",
        ]
        
        for fmt in formats:
            log = f"Date/Time: {fmt}\nException: Test"
            result = self.parser.parse_single(log)
            # Should attempt to extract timestamp
            # (may be None if format not recognized, but shouldn't crash)
            assert isinstance(result, ParsedLog)
    
    def test_stack_trace_extraction(self):
        """Test stack trace extraction."""
        log_with_stack = """
        Exception: Error
        Stack trace:
          at function1() line 10
          at function2() line 20
          at function3() line 30
        """
        
        result = self.parser.parse_single(log_with_stack)
        
        assert len(result.stack_trace) > 0
    
    def test_no_assumptions_about_format(self):
        """Test parser makes no assumptions about log format."""
        weird_formats = [
            "CRASH|Type:Error|Message:Failed",
            "<error><type>Exception</type><msg>Failed</msg></error>",
            "{'error': 'NullPointer', 'msg': 'Null ref'}",
        ]
        
        for fmt in weird_formats:
            result = self.parser.parse_single(fmt)
            # Should handle gracefully without crashing
            assert isinstance(result, ParsedLog)
    
    def test_defensive_never_crashes(self):
        """Test parser never crashes on any input."""
        dangerous_inputs = [
            None if False else "",  # Ensure it's a string
            "\x00" * 1000,
            "A" * 1000000,  # 1MB of text
            "Exception" * 100000,
            "{}[]()<>!@#$%^&*()",
        ]
        
        for inp in dangerous_inputs:
            result = self.parser.parse_single(inp)
            # Key requirement: must not raise exception
            assert isinstance(result, ParsedLog)


class TestParserMetrics:
    """Test parser metrics tracking."""
    
    def test_metrics_initialization(self):
        """Test metrics initialize correctly."""
        metrics = ParserMetrics()
        
        assert metrics.total_logs == 0
        assert metrics.successful_parses == 0
        assert metrics.failed_parses == 0
        assert metrics.success_rate == 0.0
    
    def test_success_rate_calculation(self):
        """Test success rate calculation."""
        metrics = ParserMetrics()
        metrics.total_logs = 10
        metrics.successful_parses = 8
        metrics.failed_parses = 2
        
        assert metrics.success_rate == 80.0
    
    def test_metrics_to_dict(self):
        """Test metrics serialization."""
        metrics = ParserMetrics()
        metrics.total_logs = 5
        metrics.successful_parses = 4
        
        data = metrics.to_dict()
        
        assert isinstance(data, dict)
        assert 'total_logs' in data
        assert 'success_rate' in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
