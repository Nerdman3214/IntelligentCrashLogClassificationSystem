"""
Crash Event Schema - Apple-style normalized format.

This module defines the canonical format for ALL crash logs,
regardless of platform or input format.

Key Apple Principles:
- Every field has a safe default
- Missing data is explicitly tracked
- Hash raw logs, don't store plaintext indefinitely
- Status is descriptive, not binary
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional
from datetime import datetime
import hashlib


class IngestionStatus(Enum):
    """
    Apple-style ingestion status.
    
    NOT binary success/failure - describes what was achieved.
    """
    FULL_SUCCESS = "FULL_SUCCESS"      # All fields extracted successfully
    PARTIAL_SUCCESS = "PARTIAL_SUCCESS"  # Some fields missing/defaulted
    FALLBACK = "FALLBACK"              # Fallback parser used, minimal data
    FAILED = "FAILED"                  # Complete parsing failure


class Platform(Enum):
    """Supported platforms."""
    IOS = "ios"
    MACOS = "macos"
    ANDROID = "android"
    LINUX = "linux"
    WINDOWS = "windows"
    UNKNOWN = "unknown"


@dataclass
class CrashEvent:
    """
    Normalized crash event - the single source of truth.
    
    Every crash log, regardless of source, becomes this exact structure.
    Apple Interview Key Point: This schema enables ML later because
    it's consistent, even when input is chaotic.
    """
    
    # === Process Information ===
    process_name: str = "UNKNOWN"
    process_id: Optional[int] = None
    
    # === Platform ===
    platform: str = Platform.UNKNOWN.value
    
    # === Exception Details ===
    exception_type: str = "UNKNOWN"
    signal: str = "UNKNOWN"
    crashed_thread: Optional[int] = None
    
    # === Stack Information ===
    stack_depth: int = 0
    stack_trace: List[str] = field(default_factory=list)
    
    # === Metadata ===
    raw_log_hash: str = ""  # SHA256 of original log
    ingestion_status: str = IngestionStatus.FAILED.value
    ingestion_timestamp: datetime = field(default_factory=datetime.utcnow)
    
    # === Optional Fields ===
    error_message: Optional[str] = None
    app_version: Optional[str] = None
    os_version: Optional[str] = None
    device_model: Optional[str] = None
    
    # === Defensive Metadata ===
    missing_fields: List[str] = field(default_factory=list)  # Track what we couldn't extract
    parser_warnings: List[str] = field(default_factory=list)  # Non-fatal issues
    
    @classmethod
    def from_raw_log(cls, raw_log: str, **parsed_fields) -> "CrashEvent":
        """
        Factory method to create CrashEvent from raw log.
        
        Apple Pattern: Always hash the raw log immediately.
        Don't store full plaintext forever - privacy + storage.
        """
        log_hash = hashlib.sha256(raw_log.encode('utf-8', errors='ignore')).hexdigest()
        
        return cls(
            raw_log_hash=log_hash,
            **parsed_fields
        )
    
    def to_dict(self) -> Dict:
        """
        Convert to dictionary for JSON serialization.
        
        Defensive: Handle datetime serialization safely.
        """
        result = {}
        for key, value in self.__dict__.items():
            if isinstance(value, datetime):
                result[key] = value.isoformat()
            elif isinstance(value, Enum):
                result[key] = value.value
            else:
                result[key] = value
        return result
    
    def is_complete(self) -> bool:
        """Check if this is a complete parse (no missing critical fields)."""
        return self.ingestion_status == IngestionStatus.FULL_SUCCESS.value
    
    def get_severity_score(self) -> int:
        """
        Compute severity score (0-10) based on signal type.
        
        Apple Insight: Some crashes are objectively worse than others.
        """
        critical_signals = {"SIGSEGV", "SIGBUS", "SIGKILL", "EXC_BAD_ACCESS"}
        critical_exceptions = {"EXC_BAD_ACCESS", "EXC_CRASH", "NSInvalidArgumentException"}
        
        score = 0
        
        if self.signal in critical_signals:
            score += 5
        if self.exception_type in critical_exceptions:
            score += 3
        if self.stack_depth > 20:
            score += 1  # Deep stacks often indicate complex failures
        if self.crashed_thread == 0:
            score += 1  # Main thread crashes are often more serious
            
        return min(score, 10)  # Cap at 10
