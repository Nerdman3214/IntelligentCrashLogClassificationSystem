"""
macOS Crash Log Parser.

Handles macOS crash reports, which are similar to iOS but with
platform-specific differences.

Example:
    Process:               MyApp [12345]
    Path:                  /Applications/MyApp.app/Contents/MacOS/MyApp
    Identifier:            com.company.myapp
    Exception Type:        EXC_BAD_ACCESS (SIGSEGV)
"""

import re
from typing import Dict
from schema.base_parser import BaseParser
from schema.crash_event import Platform


class macOSParser(BaseParser):
    """
    Parser for macOS crash logs.
    
    Very similar to iOS parser but with macOS-specific fields.
    """
    
    PROCESS_PATTERN = r'Process:\s+(.+?)\s+\[(\d+)\]'
    PATH_PATTERN = r'Path:\s+(.+)'
    EXCEPTION_PATTERN = r'Exception Type:\s+(.+?)(?:\s+\(|\n)'
    SIGNAL_IN_EXCEPTION = r'Exception Type:.*?\(([A-Z]+)\)'
    THREAD_PATTERN = r'Thread (\d+)\s+Crashed'
    STACK_START_PATTERN = r'Thread \d+\s+Crashed'
    VERSION_PATTERN = r'Version:\s+(.+)'
    OS_VERSION_PATTERN = r'OS Version:\s+(?:macOS|Mac OS X)\s+(.+?)\s+\('
    
    def can_parse(self, raw_log: str) -> bool:
        """Fast macOS detection."""
        macos_markers = [
            'OS Version: macOS',
            'OS Version: Mac OS X',
            'Path: /Applications',
            'com.apple.main-thread',
            'Identifier: com.apple.'
        ]
        # Only match if we have macOS markers and NOT iOS markers
        has_macos = any(marker in raw_log for marker in macos_markers)
        has_ios = 'OS Version: iOS' in raw_log or 'iOS' in raw_log
        return has_macos and not has_ios
    
    def _extract_fields(self, raw_log: str) -> Dict:
        """Extract macOS-specific fields."""
        fields = {
            'platform': Platform.MACOS.value
        }
        
        # Process name and PID
        match = re.search(self.PROCESS_PATTERN, raw_log)
        if match:
            fields['process_name'] = match.group(1).strip()
            fields['process_id'] = int(match.group(2))
        else:
            self._add_missing('process_name')
            self._add_missing('process_id')
        
        # Exception type
        exception = self._safe_extract_string(
            raw_log, self.EXCEPTION_PATTERN, group=1
        )
        if exception != "UNKNOWN":
            fields['exception_type'] = exception.strip()
        
        # Signal (often in parentheses after exception)
        signal_match = re.search(self.SIGNAL_IN_EXCEPTION, raw_log)
        if signal_match:
            fields['signal'] = signal_match.group(1)
        else:
            fields['signal'] = "UNKNOWN"
            self._add_missing('signal')
        
        # Crashed thread
        crashed_thread = self._safe_extract_int(
            raw_log, self.THREAD_PATTERN, group=1
        )
        if crashed_thread is not None:
            fields['crashed_thread'] = crashed_thread
        
        # Stack trace
        stack_lines = self._safe_extract_lines(
            raw_log, self.STACK_START_PATTERN, max_lines=50
        )
        if stack_lines:
            fields['stack_trace'] = stack_lines
            fields['stack_depth'] = len(stack_lines)
        
        # App version
        app_version = self._safe_extract_string(
            raw_log, self.VERSION_PATTERN, group=1
        )
        if app_version != "UNKNOWN":
            fields['app_version'] = app_version
        
        # OS version
        os_version = self._safe_extract_string(
            raw_log, self.OS_VERSION_PATTERN, group=1
        )
        if os_version != "UNKNOWN":
            fields['os_version'] = f"macOS {os_version}"
        
        # Optional: Binary path (macOS-specific)
        path = self._safe_extract_string(raw_log, self.PATH_PATTERN, group=1)
        if path != "UNKNOWN":
            fields['error_message'] = f"Binary: {path}"
        
        return fields
