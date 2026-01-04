"""
Base Parser - Foundation for all platform-specific parsers.

Apple Principle: Never crash. Always return a valid CrashEvent.
Even if it's mostly UNKNOWN fields, it's still structured data.
"""

import re
from abc import ABC, abstractmethod
from typing import Optional, Dict, List
from schema.crash_event import CrashEvent, IngestionStatus, Platform


class BaseParser(ABC):
    """
    Abstract base parser with Apple-style defensive patterns.
    
    Design Philosophy:
    1. Every method has a safe default
    2. Extraction failures are logged, not fatal
    3. Return partial results rather than nothing
    4. Track what went wrong for debugging
    """
    
    def __init__(self):
        self.warnings: List[str] = []
        self.missing_fields: List[str] = []
    
    @abstractmethod
    def can_parse(self, raw_log: str) -> bool:
        """
        Quick check if this parser can handle the log.
        
        Apple Pattern: Fast rejection for wrong platform.
        Should complete in microseconds.
        """
        pass
    
    def parse(self, raw_log: str) -> CrashEvent:
        """
        Main entry point. NEVER crashes.
        
        Apple Interview Point: This is the ultimate safety net.
        No matter what goes wrong, you get a CrashEvent back.
        """
        try:
            # Reset state
            self.warnings = []
            self.missing_fields = []
            
            # Extract fields defensively
            fields = self._extract_fields(raw_log)
            
            # Determine ingestion status
            status = self._determine_status(fields)
            fields['ingestion_status'] = status.value
            fields['missing_fields'] = self.missing_fields
            fields['parser_warnings'] = self.warnings
            
            return CrashEvent.from_raw_log(raw_log, **fields)
            
        except Exception as e:
            # Ultimate fallback - should never reach here
            self._add_warning(f"Critical parse failure: {str(e)}")
            return CrashEvent.from_raw_log(
                raw_log,
                ingestion_status=IngestionStatus.FAILED.value,
                parser_warnings=[f"Parser exception: {str(e)}"]
            )
    
    @abstractmethod
    def _extract_fields(self, raw_log: str) -> Dict:
        """
        Platform-specific field extraction.
        
        Subclasses implement this with platform knowledge.
        Must be defensive - never crash on bad input.
        """
        pass
    
    def _determine_status(self, fields: Dict) -> IngestionStatus:
        """
        Determine ingestion status based on what we extracted.
        
        Apple Logic: Not binary. Describe what was achieved.
        """
        if not fields or len(fields) <= 2:  # Only hash + status
            return IngestionStatus.FALLBACK
        
        critical_fields = {'process_name', 'exception_type', 'stack_trace'}
        found_critical = sum(1 for f in critical_fields if f in fields
                           and fields[f] not in [None, "UNKNOWN", []])
        
        if found_critical == len(critical_fields):
            return IngestionStatus.FULL_SUCCESS
        elif found_critical > 0:
            return IngestionStatus.PARTIAL_SUCCESS
        else:
            return IngestionStatus.FALLBACK
    
    # === Defensive Extraction Helpers ===
    
    def _safe_extract_int(self, text: str, pattern: str,
                         group: int = 1) -> Optional[int]:
        """
        Extract integer with NO exceptions.
        
        Returns None if anything goes wrong.
        """
        try:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                return int(match.group(group))
            self._add_missing(f"Pattern not found: {pattern[:30]}...")
            return None
        except (ValueError, IndexError, AttributeError) as e:
            self._add_warning(f"Int extraction failed: {str(e)}")
            return None
    
    def _safe_extract_string(self, text: str, pattern: str,
                            group: int = 1) -> str:
        """
        Extract string with safe default.
        
        Returns "UNKNOWN" if extraction fails.
        """
        try:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                result = match.group(group).strip()
                return result if result else "UNKNOWN"
            self._add_missing(f"Pattern not found: {pattern[:30]}...")
            return "UNKNOWN"
        except (IndexError, AttributeError) as e:
            self._add_warning(f"String extraction failed: {str(e)}")
            return "UNKNOWN"
    
    def _safe_extract_lines(self, text: str, start_pattern: str,
                           max_lines: int = 50) -> List[str]:
        """
        Extract multiple lines (for stack traces) safely.
        
        Returns empty list if extraction fails.
        """
        try:
            lines = text.split('\n')
            result = []
            capturing = False
            
            for line in lines:
                if re.search(start_pattern, line, re.IGNORECASE):
                    capturing = True
                    continue
                
                if capturing:
                    # Stop at blank line or obvious section boundary
                    if not line.strip() or line.startswith('==='):
                        break
                    result.append(line.strip())
                    if len(result) >= max_lines:
                        break
            
            if not result:
                self._add_missing(f"No stack trace from: {start_pattern}")
            return result
            
        except Exception as e:
            self._add_warning(f"Stack trace extraction failed: {str(e)}")
            return []
    
    def _add_warning(self, message: str):
        """Track non-fatal parsing issues."""
        self.warnings.append(message)
    
    def _add_missing(self, field: str):
        """Track fields that couldn't be extracted."""
        self.missing_fields.append(field)
    
    @staticmethod
    def _sanitize_text(text: str) -> str:
        """
        Sanitize potentially corrupt text.
        
        Apple Pattern: Handle encoding issues gracefully.
        """
        try:
            # Try to decode/encode to clean up
            cleaned = text.encode('utf-8', errors='ignore').decode('utf-8')
            # Remove null bytes and other control characters
            cleaned = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', cleaned)
            return cleaned
        except Exception:
            # If even sanitization fails, return empty string
            return ""
