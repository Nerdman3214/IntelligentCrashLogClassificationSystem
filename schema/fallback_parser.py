"""
Fallback Parser - The ultimate safety net.

When no specific parser can handle the log, this ensures we
ALWAYS return something useful.

Apple Philosophy: Degraded service > no service.
"""

import re
from typing import Dict
from schema.base_parser import BaseParser
from schema.crash_event import Platform, IngestionStatus


class FallbackParser(BaseParser):
    """
    Last resort parser for unrecognized formats.
    
    Apple Interview Key Point:
    This is why the system NEVER crashes. No matter what garbage
    comes in, we extract what we can and return structured data.
    """
    
    def can_parse(self, raw_log: str) -> bool:
        """
        Fallback can "parse" anything.
        
        It's the parser of last resort.
        """
        return True  # Always accepts
    
    def _extract_fields(self, raw_log: str) -> Dict:
        """
        Extract whatever we can from unknown format.
        
        Uses heuristics and common patterns across all crash logs.
        """
        fields = {
            'platform': Platform.UNKNOWN.value
        }
        
        # Try to find ANYTHING that looks like a process name
        fields['process_name'] = self._guess_process_name(raw_log)
        
        # Try to find ANYTHING that looks like a PID
        pid = self._guess_pid(raw_log)
        if pid:
            fields['process_id'] = pid
        
        # Look for common exception keywords
        exception = self._guess_exception(raw_log)
        if exception:
            fields['exception_type'] = exception
        
        # Look for common signal names
        signal = self._guess_signal(raw_log)
        if signal:
            fields['signal'] = signal
        
        # Try to extract anything that looks like a stack trace
        stack_lines = self._guess_stack_trace(raw_log)
        if stack_lines:
            fields['stack_trace'] = stack_lines
            fields['stack_depth'] = len(stack_lines)
        
        # Store a snippet of the log as error_message for debugging
        fields['error_message'] = self._get_log_snippet(raw_log)
        
        return fields
    
    def _guess_process_name(self, raw_log: str) -> str:
        """
        Heuristic: Look for common process name patterns.
        """
        patterns = [
            r'Process:\s*([^\[\n]+)',  # Process: Name [PID]
            r'Program:\s*([^\n]+)',    # Program: Name
            r'Application:\s*([^\n]+)',  # Application: Name
            r'^([A-Za-z0-9_-]+)\s+crashed',  # Name crashed
        ]
        
        for pattern in patterns:
            match = re.search(pattern, raw_log, re.IGNORECASE | re.MULTILINE)
            if match:
                name = match.group(1).strip()
                if name and len(name) < 100:  # Sanity check
                    return name
        
        return "UNKNOWN"
    
    def _guess_pid(self, raw_log: str) -> int:
        """Heuristic: Look for PID patterns."""
        patterns = [
            r'\[(\d+)\]',  # [12345]
            r'PID:\s*(\d+)',  # PID: 12345
            r'pid=(\d+)',  # pid=12345
        ]
        
        for pattern in patterns:
            match = re.search(pattern, raw_log)
            if match:
                try:
                    pid = int(match.group(1))
                    if 0 < pid < 1000000:  # Sanity check
                        return pid
                except ValueError:
                    continue
        
        return None
    
    def _guess_exception(self, raw_log: str) -> str:
        """Look for exception-like keywords."""
        exception_keywords = [
            'EXC_BAD_ACCESS', 'EXC_CRASH', 'SIGSEGV', 'SIGABRT',
            'NullPointerException', 'SegmentationFault', 'AccessViolation',
            'Exception', 'Error', 'Fatal', 'Crash'
        ]
        
        for keyword in exception_keywords:
            if keyword.lower() in raw_log.lower():
                # Try to extract context around the keyword
                pattern = rf'({keyword}[^\n]*)'
                match = re.search(pattern, raw_log, re.IGNORECASE)
                if match:
                    return match.group(1).strip()
        
        return "UNKNOWN"
    
    def _guess_signal(self, raw_log: str) -> str:
        """Look for POSIX signal names."""
        signals = [
            'SIGSEGV', 'SIGABRT', 'SIGBUS', 'SIGILL',
            'SIGFPE', 'SIGKILL', 'SIGTERM', 'SIGTRAP'
        ]
        
        for signal in signals:
            if signal in raw_log:
                return signal
        
        return "UNKNOWN"
    
    def _guess_stack_trace(self, raw_log: str) -> list:
        """
        Heuristic: Find lines that look like stack frames.
        
        Stack frames usually have:
        - Numbers at the start (frame numbers)
        - Function/library names
        - Memory addresses (0x...)
        """
        lines = raw_log.split('\n')
        stack_lines = []
        
        for line in lines:
            line = line.strip()
            # Look for lines with hex addresses or frame numbers
            if (re.search(r'0x[0-9a-fA-F]+', line) or
                re.match(r'^\d+\s+', line)):
                stack_lines.append(line)
                if len(stack_lines) >= 30:  # Limit fallback stacks
                    break
        
        return stack_lines if stack_lines else []
    
    def _get_log_snippet(self, raw_log: str, max_length: int = 500) -> str:
        """
        Get a snippet of the raw log for debugging.
        
        Defensive: Handle very large logs.
        """
        cleaned = self._sanitize_text(raw_log)
        if len(cleaned) <= max_length:
            return cleaned
        return cleaned[:max_length] + "... (truncated)"
    
    def parse(self, raw_log: str) -> 'CrashEvent':
        """
        Override parse to force FALLBACK status.
        
        This parser never claims FULL_SUCCESS.
        """
        event = super().parse(raw_log)
        # Force fallback status if it somehow got upgraded
        if event.ingestion_status != IngestionStatus.FAILED.value:
            event.ingestion_status = IngestionStatus.FALLBACK.value
        return event
