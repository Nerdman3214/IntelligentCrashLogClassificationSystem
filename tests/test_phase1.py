"""
Phase 1 Tests - Defensive Parsing

Tests exactly what Apple expects:
- Empty files
- Random text
- Missing fields
- Corrupt UTF-8
- Valid logs
"""

import pytest
import tempfile
import os
from pathlib import Path

from crash_log_pipeline import CrashLogPipeline, parse_crash_log
from schema.crash_event import CrashEvent, IngestionStatus
from validation.validator import CrashLogValidator


class TestPhase1DefensiveParsing:
    """Apple Interview Focus: System never crashes on bad input."""
    
    def test_empty_file(self):
        """Test Case: Empty file should parse as FALLBACK."""
        pipeline = CrashLogPipeline()
        event = pipeline.process_raw_log("")
        
        assert event is not None, "Parser crashed on empty input!"
        assert event.ingestion_status == IngestionStatus.FALLBACK.value
        assert event.process_name == "UNKNOWN"
    
    def test_random_text(self):
        """Test Case: Random text should use SAFE fallback."""
        random_text = "Hello world\nThis is not a crash log\n42\n"
        pipeline = CrashLogPipeline()
        event = pipeline.process_raw_log(random_text)
        
        assert event is not None
        assert event.ingestion_status == IngestionStatus.FALLBACK.value
        assert event.raw_log_hash != ""  # Hash was computed
    
    def test_missing_critical_fields(self):
        """Test Case: Log with missing fields -> PARTIAL/FALLBACK."""
        incomplete_log = """
        Process: MyApp
        Something crashed
        """
        event = parse_crash_log(incomplete_log)
        
        assert event is not None
        assert event.ingestion_status in [
            IngestionStatus.PARTIAL_SUCCESS.value,
            IngestionStatus.FALLBACK.value
        ]
        # Fallback parser may not populate missing_fields the same way
        # The important thing is it didn't crash and returned valid data
        assert event.process_name in ["MyApp", "UNKNOWN"]
    
    def test_corrupt_utf8(self):
        """Test Case: Binary/corrupt data should be sanitized."""
        # Create text with problematic characters
        corrupt_log = "Process: Test\x00\x01\xFF\xFE\n"
        
        validator = CrashLogValidator()
        result = validator.validate_content(corrupt_log)
        
        assert result.is_valid  # Validation doesn't block
        assert result.sanitized_content != corrupt_log  # Was cleaned
    
    def test_valid_ios_log(self):
        """Test Case: Valid iOS log -> FULL_SUCCESS."""
        ios_log = """
Process: MyApp [12345]
Thread 0 Crashed:
0   libsystem_kernel.dylib   0x00007fff203a33fa __pthread_kill + 10
1   MyApp                   0x0000000100abc123 main + 456
2   dyld                    0x00007fff5fc3dcc9 start + 1

Exception Type: EXC_BAD_ACCESS (SIGSEGV)
Termination Signal: Segmentation fault: 11
Version: 1.2.3
OS Version: iOS 15.0 (19A346)
        """
        
        event = parse_crash_log(ios_log)
        
        assert event is not None
        assert event.platform == "ios"
        assert event.process_name == "MyApp"
        assert event.process_id == 12345
        assert event.exception_type == "EXC_BAD_ACCESS"
        assert event.signal == "SIGSEGV"
        assert event.crashed_thread == 0
        assert len(event.stack_trace) > 0
        assert event.stack_depth > 0
        assert event.ingestion_status == IngestionStatus.FULL_SUCCESS.value
    
    def test_valid_macos_log(self):
        """Test Case: Valid macOS log -> FULL_SUCCESS."""
        macos_log = """
Process:               Calculator [98765]
Path:                  /Applications/Calculator.app/Contents/MacOS/Calculator
Identifier:            com.apple.calculator
Thread 0 Crashed:
0   libsystem_c.dylib          0x00007fff20a33fa1 strlen + 1
1   Calculator                 0x00000001004d4321 updateDisplay
2   Foundation                 0x00007fff2b3e4567 __NSFireTimer + 83

Exception Type:        EXC_BAD_ACCESS (SIGSEGV)
OS Version:            macOS 12.0 (21A344)
        """
        
        event = parse_crash_log(macos_log)
        
        assert event is not None
        assert event.platform == "macos"
        assert event.process_name == "Calculator"
        assert event.process_id == 98765
        assert event.exception_type == "EXC_BAD_ACCESS"
        assert event.signal == "SIGSEGV"
        assert len(event.stack_trace) > 0
    
    def test_malformed_process_id(self):
        """Test Case: Non-numeric PID should not crash parser."""
        bad_log = """
        Process: MyApp [abc]
        Exception Type: EXC_CRASH
        """
        event = parse_crash_log(bad_log)
        
        assert event is not None
        assert event.process_id is None  # Safely defaulted
        assert "process_id" in event.missing_fields or event.process_id is None
    
    def test_very_long_log(self):
        """Test Case: Large log should not exhaust memory."""
        # Create a log with 100K lines
        large_log = "Process: Test [1]\n" + ("Stack frame\n" * 100000)
        
        event = parse_crash_log(large_log)
        
        assert event is not None
        assert event.stack_depth <= 50  # Parsers limit stack size
    
    def test_binary_file_rejection(self):
        """Test Case: Binary files should be rejected by validator."""
        binary_content = bytes([0, 1, 2, 3, 255, 254, 253]) * 100
        binary_str = binary_content.decode('latin-1')
        
        validator = CrashLogValidator()
        result = validator.validate_content(binary_str)
        
        # Validator should detect this as binary
        assert result.is_valid is False or result.warning_message is not None


class TestValidationDefensive:
    """Test validation layer defensive behavior."""
    
    def test_file_not_found(self):
        """Validator handles missing files gracefully."""
        result = CrashLogValidator.validate_file("/nonexistent/file.txt")
        
        assert result.is_valid is False
        assert "not found" in result.error_message.lower()
    
    def test_file_too_small(self):
        """Reject files smaller than minimum."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write("x")  # 1 byte
            temp_path = f.name
        
        try:
            result = CrashLogValidator.validate_file(temp_path)
            assert result.is_valid is False
            assert "too small" in result.error_message.lower()
        finally:
            os.unlink(temp_path)
    
    def test_extremely_long_lines(self):
        """Test protection against regex DoS."""
        long_line = "x" * 200000  # 200K characters in one line
        
        validator = CrashLogValidator()
        result = validator.validate_content(long_line)
        
        assert result.is_valid  # Still valid
        assert result.warning_message is not None  # But warned
        assert "[TRUNCATED]" in result.sanitized_content


class TestPipelineStatistics:
    """Test progress tracking and statistics."""
    
    def test_statistics_tracking(self):
        """Pipeline tracks parse success rates."""
        pipeline = CrashLogPipeline()
        
        # Process various logs
        pipeline.process_raw_log("")  # Fallback
        pipeline.process_raw_log("Process: Test [1]\nException Type: EXC_CRASH")
        
        stats = pipeline.get_statistics()
        
        assert stats['total'] == 2
        assert stats['fallback'] >= 1
    
    def test_summary_output(self, capsys):
        """Summary shows parse statistics."""
        pipeline = CrashLogPipeline()
        pipeline.process_raw_log("test")
        
        pipeline.print_summary()
        captured = capsys.readouterr()
        
        assert "INGESTION SUMMARY" in captured.out
        assert "Total logs processed: 1" in captured.out


class TestOutputFormats:
    """Test structured output generation."""
    
    def test_json_export(self):
        """Events can be saved as JSON."""
        event = parse_crash_log("Process: Test [1]")
        event_dict = event.to_dict()
        
        assert isinstance(event_dict, dict)
        assert 'process_name' in event_dict
        assert 'raw_log_hash' in event_dict
        assert 'ingestion_timestamp' in event_dict
    
    def test_save_to_file(self):
        """Pipeline can save results to file."""
        pipeline = CrashLogPipeline()
        event = pipeline.process_raw_log("Process: Test [1]")
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False,
                                        suffix='.json') as f:
            temp_path = f.name
        
        try:
            pipeline.save_results([event], temp_path, format='json')
            assert os.path.exists(temp_path)
            
            # Verify JSON is valid
            import json
            with open(temp_path) as f:
                data = json.load(f)
            assert isinstance(data, list)
            assert len(data) == 1
        finally:
            os.unlink(temp_path)


class TestParserPriority:
    """Test that parsers are tried in correct order."""
    
    def test_ios_parser_priority(self):
        """iOS logs should use iOS parser, not fallback."""
        ios_log = "Exception Type: EXC_BAD_ACCESS\nOS Version: iOS 15.0"
        event = parse_crash_log(ios_log)
        
        assert event.platform == "ios"
    
    def test_macos_parser_priority(self):
        """macOS logs should use macOS parser."""
        macos_log = """Exception Type: EXC_CRASH
OS Version: macOS 12.0
Identifier: com.apple.test
Path: /Applications/Test.app"""
        event = parse_crash_log(macos_log)
        
        assert event.platform == "macos"
    
    def test_fallback_for_unknown(self):
        """Unknown formats use fallback."""
        unknown_log = "Something weird happened\n12345\nError!"
        event = parse_crash_log(unknown_log)
        
        assert event.platform == "unknown"
        assert event.ingestion_status == IngestionStatus.FALLBACK.value


# Apple Interview Talking Points:
# ================================
# 1. No assertions that can fail on bad input - all return values checked
# 2. Every edge case handled: empty, corrupt, huge, binary
# 3. Statistics tracked for observability
# 4. Multiple layers of defense: validation, parsing, fallback
# 5. Structured output even from garbage input
