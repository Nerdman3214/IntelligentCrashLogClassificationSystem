"""
Defensive Crash Log Parser

Key Principles:
- Never crashes on malformed input
- Logs all parsing failures
- No assumptions about format
- Graceful degradation
"""

import re
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
from pathlib import Path

import structlog

# Configure structured logging
logger = structlog.get_logger(__name__)


@dataclass
class ParsedLog:
    """Represents a parsed crash log entry."""
    
    raw_text: str
    timestamp: Optional[datetime] = None
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    stack_trace: List[str] = field(default_factory=list)
    severity: str = "UNKNOWN"
    app_version: Optional[str] = None
    platform: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    parse_errors: List[str] = field(default_factory=list)
    is_valid: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "raw_text": self.raw_text,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "stack_trace": self.stack_trace,
            "severity": self.severity,
            "app_version": self.app_version,
            "platform": self.platform,
            "metadata": self.metadata,
            "parse_errors": self.parse_errors,
            "is_valid": self.is_valid,
        }


@dataclass
class ParserMetrics:
    """Tracks parser performance and error metrics."""
    
    total_logs: int = 0
    successful_parses: int = 0
    failed_parses: int = 0
    malformed_entries: int = 0
    unknown_patterns: int = 0
    
    @property
    def success_rate(self) -> float:
        """Calculate parse success rate."""
        if self.total_logs == 0:
            return 0.0
        return (self.successful_parses / self.total_logs) * 100
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary."""
        return {
            "total_logs": self.total_logs,
            "successful_parses": self.successful_parses,
            "failed_parses": self.failed_parses,
            "malformed_entries": self.malformed_entries,
            "unknown_patterns": self.unknown_patterns,
            "success_rate": round(self.success_rate, 2),
        }


class CrashLogParser:
    """
    Defensive crash log parser that never crashes.
    
    Handles multiple log formats:
    - Apple crash reports
    - Android logcat
    - Generic exception logs
    - Custom application logs
    """
    
    # Common patterns (defensive - all optional)
    TIMESTAMP_PATTERNS = [
        r'\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}',
        r'\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}',
        r'\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}',
    ]
    
    ERROR_TYPE_PATTERNS = [
        r'Exception Type:\s*(\w+)',
        r'(\w+Exception)',
        r'(\w+Error)',
        r'FATAL EXCEPTION:\s*(\w+)',
    ]
    
    SEVERITY_KEYWORDS = {
        'FATAL': ['fatal', 'crash', 'abort', 'sigsegv', 'sigkill'],
        'ERROR': ['error', 'exception', 'failed'],
        'WARNING': ['warning', 'warn'],
        'INFO': ['info', 'notice'],
    }
    
    def __init__(self):
        """Initialize the defensive parser."""
        self.metrics = ParserMetrics()
        self.malformed_logs: List[Dict[str, Any]] = []
        logger.info("CrashLogParser initialized", parser_version="1.0.0")
    
    def parse_file(self, file_path: str) -> List[ParsedLog]:
        """
        Parse crash logs from file with full defensive handling.
        
        Args:
            file_path: Path to crash log file
            
        Returns:
            List of ParsedLog objects (never fails)
        """
        try:
            path = Path(file_path)
            if not path.exists():
                logger.warning("File not found", file_path=file_path)
                return []
            
            with open(path, 'r', encoding='utf-8', errors='replace') as f:
                content = f.read()
            
            return self.parse_batch(content)
            
        except Exception as e:
            logger.error("File read error", file_path=file_path, error=str(e))
            self.metrics.failed_parses += 1
            return []
    
    def parse_batch(self, content: str) -> List[ParsedLog]:
        """
        Parse multiple crash logs from text content.
        
        Args:
            content: Raw text containing crash logs
            
        Returns:
            List of ParsedLog objects (never fails)
        """
        try:
            # Split on common delimiters defensively
            entries = self._split_log_entries(content)
            
            parsed_logs = []
            for entry in entries:
                if entry.strip():
                    parsed = self.parse_single(entry)
                    parsed_logs.append(parsed)
            
            logger.info("Batch parsing complete", 
                       total=len(parsed_logs),
                       success_rate=self.metrics.success_rate)
            
            return parsed_logs
            
        except Exception as e:
            logger.error("Batch parsing error", error=str(e))
            return []
    
    def parse_single(self, log_entry: str) -> ParsedLog:
        """
        Parse a single crash log entry with defensive handling.
        
        Never raises exceptions - always returns a ParsedLog object.
        
        Args:
            log_entry: Single crash log entry text
            
        Returns:
            ParsedLog object (always valid, may have parse_errors)
        """
        self.metrics.total_logs += 1
        
        parsed = ParsedLog(raw_text=log_entry)
        
        try:
            # Extract timestamp (optional)
            parsed.timestamp = self._extract_timestamp(log_entry, parsed)
            
            # Extract error type (optional)
            parsed.error_type = self._extract_error_type(log_entry, parsed)
            
            # Extract error message (optional)
            parsed.error_message = self._extract_error_message(log_entry, parsed)
            
            # Extract stack trace (optional)
            parsed.stack_trace = self._extract_stack_trace(log_entry, parsed)
            
            # Determine severity (always succeeds)
            parsed.severity = self._determine_severity(log_entry)
            
            # Extract metadata (optional)
            parsed.metadata = self._extract_metadata(log_entry, parsed)
            
            # Validate completeness
            if not parsed.parse_errors:
                self.metrics.successful_parses += 1
            else:
                self.metrics.failed_parses += 1
                self._log_malformed_entry(parsed)
            
            if parsed.error_type == "UNKNOWN":
                self.metrics.unknown_patterns += 1
            
        except Exception as e:
            # Ultimate safety net - should never happen
            logger.error("Unexpected parsing error", error=str(e))
            parsed.parse_errors.append(f"Critical parse error: {str(e)}")
            parsed.is_valid = False
            self.metrics.failed_parses += 1
        
        return parsed
    
    def _split_log_entries(self, content: str) -> List[str]:
        """Split content into individual log entries defensively."""
        try:
            # Try common delimiters
            if '---' in content:
                return content.split('---')
            elif '\n\n\n' in content:
                return content.split('\n\n\n')
            elif content.count('\n\n') > 2:
                return content.split('\n\n')
            else:
                # Treat as single entry
                return [content]
        except Exception as e:
            logger.warning("Entry splitting failed", error=str(e))
            return [content]
    
    def _extract_timestamp(self, text: str, parsed: ParsedLog) -> Optional[datetime]:
        """Defensively extract timestamp."""
        try:
            for pattern in self.TIMESTAMP_PATTERNS:
                match = re.search(pattern, text)
                if match:
                    timestamp_str = match.group(0)
                    # Try multiple datetime formats
                    for fmt in ['%Y-%m-%d %H:%M:%S', '%m/%d/%Y %H:%M:%S', 
                                '%b %d %H:%M:%S']:
                        try:
                            return datetime.strptime(timestamp_str, fmt)
                        except ValueError:
                            continue
        except Exception as e:
            parsed.parse_errors.append(f"Timestamp extraction failed: {str(e)}")
        
        return None
    
    def _extract_error_type(self, text: str, parsed: ParsedLog) -> str:
        """Defensively extract error type."""
        try:
            for pattern in self.ERROR_TYPE_PATTERNS:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    return match.group(1)
        except Exception as e:
            parsed.parse_errors.append(f"Error type extraction failed: {str(e)}")
        
        return "UNKNOWN"
    
    def _extract_error_message(self, text: str, parsed: ParsedLog) -> Optional[str]:
        """Defensively extract error message."""
        try:
            # Look for common message patterns
            patterns = [
                r'Exception Message:\s*(.+)',
                r'Reason:\s*(.+)',
                r'Message:\s*(.+)',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    return match.group(1).strip()
            
            # Fallback: first line containing "error" or "exception"
            for line in text.split('\n'):
                if any(keyword in line.lower() for keyword in ['error', 'exception', 'crash']):
                    return line.strip()[:200]  # Limit length
                    
        except Exception as e:
            parsed.parse_errors.append(f"Message extraction failed: {str(e)}")
        
        return None
    
    def _extract_stack_trace(self, text: str, parsed: ParsedLog) -> List[str]:
        """Defensively extract stack trace."""
        try:
            stack_lines = []
            in_stack = False
            
            for line in text.split('\n'):
                # Detect stack trace patterns
                if any(indicator in line for indicator in ['at ', '  File ', 'Stack trace:', 'Traceback']):
                    in_stack = True
                
                if in_stack:
                    if line.strip():
                        stack_lines.append(line.strip())
                    else:
                        # Empty line might end stack trace
                        if len(stack_lines) > 2:
                            break
            
            return stack_lines[:50]  # Limit stack trace length
            
        except Exception as e:
            parsed.parse_errors.append(f"Stack trace extraction failed: {str(e)}")
        
        return []
    
    def _determine_severity(self, text: str) -> str:
        """Determine severity level (always succeeds)."""
        try:
            text_lower = text.lower()
            
            for severity, keywords in self.SEVERITY_KEYWORDS.items():
                if any(keyword in text_lower for keyword in keywords):
                    return severity
            
        except Exception:
            pass
        
        return "UNKNOWN"
    
    def _extract_metadata(self, text: str, parsed: ParsedLog) -> Dict[str, Any]:
        """Defensively extract additional metadata."""
        metadata = {}
        
        try:
            # Extract version
            version_match = re.search(r'Version:\s*([0-9.]+)', text, re.IGNORECASE)
            if version_match:
                metadata['version'] = version_match.group(1)
            
            # Extract platform
            platform_patterns = ['iOS', 'Android', 'Windows', 'Linux', 'macOS']
            for platform in platform_patterns:
                if platform.lower() in text.lower():
                    metadata['platform'] = platform
                    break
            
        except Exception as e:
            parsed.parse_errors.append(f"Metadata extraction failed: {str(e)}")
        
        return metadata
    
    def _log_malformed_entry(self, parsed: ParsedLog) -> None:
        """Log malformed entries for investigation."""
        try:
            self.metrics.malformed_entries += 1
            
            self.malformed_logs.append({
                'timestamp': datetime.now().isoformat(),
                'raw_text': parsed.raw_text[:500],  # Truncate
                'errors': parsed.parse_errors,
            })
            
            logger.warning("Malformed log entry detected",
                          error_count=len(parsed.parse_errors),
                          errors=parsed.parse_errors[:3])
            
        except Exception as e:
            logger.error("Failed to log malformed entry", error=str(e))
    
    def get_metrics(self) -> ParserMetrics:
        """Get current parser metrics."""
        return self.metrics
    
    def get_malformed_logs(self) -> List[Dict[str, Any]]:
        """Get list of malformed log entries."""
        return self.malformed_logs.copy()
