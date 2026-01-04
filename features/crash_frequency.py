"""
Crash Frequency Features - Phase 2

Extracts aggregated crash counts across different dimensions.

Apple Use Case: Detect regressions after OS/app updates.
"""

from typing import List, Dict, Any
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from schema.crash_event import CrashEvent
from features import FeatureExtractor


class CrashFrequencyExtractor(FeatureExtractor):
    """
    Extract crash frequency metrics.
    
    Features:
    - crashes_per_process: Which apps crash most?
    - crashes_per_platform: iOS vs macOS stability
    - crashes_per_os_version: Regression detection
    - crashes_per_day: Time-series analysis
    """
    
    def extract(self, events: List[CrashEvent]) -> Dict[str, Any]:
        """
        Extract frequency features defensively.
        
        Apple Principle: Empty data is not an error.
        """
        if not self.validate_input(events):
            return self._empty_result()
        
        if not events:
            return self._empty_result()
        
        features = {
            'total_crashes': len(events),
            'unique_processes': self._count_unique_processes(events),
            'crashes_per_process': self._crashes_per_process(events),
            'crashes_per_platform': self._crashes_per_platform(events),
            'crashes_per_os_version': self._crashes_per_os_version(events),
            'crashes_per_day': self._crashes_per_day(events),
            'crashes_per_exception_type': self._crashes_per_exception(events),
        }
        
        return features
    
    def get_feature_names(self) -> List[str]:
        """Feature names for validation."""
        return [
            'total_crashes',
            'unique_processes',
            'crashes_per_process',
            'crashes_per_platform',
            'crashes_per_os_version',
            'crashes_per_day',
            'crashes_per_exception_type',
        ]
    
    def _empty_result(self) -> Dict[str, Any]:
        """Safe default for empty input."""
        return {
            'total_crashes': 0,
            'unique_processes': 0,
            'crashes_per_process': {},
            'crashes_per_platform': {},
            'crashes_per_os_version': {},
            'crashes_per_day': {},
            'crashes_per_exception_type': {},
        }
    
    def _count_unique_processes(self, events: List[CrashEvent]) -> int:
        """Count unique process names."""
        processes = {e.process_name for e in events
                    if e.process_name != "UNKNOWN"}
        return len(processes)
    
    def _crashes_per_process(self, events: List[CrashEvent]) -> Dict[str, int]:
        """
        Count crashes per process.
        
        Apple Use: Identify which apps are unstable.
        """
        counter = Counter()
        for event in events:
            if event.process_name != "UNKNOWN":
                counter[event.process_name] += 1
        return dict(counter.most_common())
    
    def _crashes_per_platform(self, events: List[CrashEvent]) -> Dict[str, int]:
        """
        Count crashes per platform.
        
        Apple Use: iOS vs macOS stability comparison.
        """
        counter = Counter(e.platform for e in events)
        return dict(counter)
    
    def _crashes_per_os_version(self, events: List[CrashEvent]) -> Dict[str, int]:
        """
        Count crashes per OS version.
        
        Apple Use: Regression detection after updates.
        CRITICAL for release engineering.
        """
        counter = Counter()
        for event in events:
            os_ver = event.os_version or "unknown"
            counter[os_ver] += 1
        return dict(counter.most_common())
    
    def _crashes_per_day(self, events: List[CrashEvent]) -> Dict[str, int]:
        """
        Count crashes per day for time-series analysis.
        
        Defensive: Handle missing/invalid timestamps.
        """
        daily_counts = defaultdict(int)
        
        for event in events:
            try:
                # Extract date from ingestion timestamp
                if isinstance(event.ingestion_timestamp, datetime):
                    date_key = event.ingestion_timestamp.strftime('%Y-%m-%d')
                elif isinstance(event.ingestion_timestamp, str):
                    # Parse ISO format
                    dt = datetime.fromisoformat(
                        event.ingestion_timestamp.replace('Z', '+00:00')
                    )
                    date_key = dt.strftime('%Y-%m-%d')
                else:
                    date_key = "unknown"
            except (ValueError, AttributeError):
                # Fallback for invalid timestamps
                date_key = "unknown"
            
            daily_counts[date_key] += 1
        
        # Sort by date
        sorted_days = sorted(daily_counts.items())
        return dict(sorted_days)
    
    def _crashes_per_exception(self, events: List[CrashEvent]) -> Dict[str, int]:
        """
        Count crashes per exception type.
        
        Apple Use: Categorize failure modes.
        """
        counter = Counter()
        for event in events:
            exc_type = event.exception_type or "UNKNOWN"
            counter[exc_type] += 1
        return dict(counter.most_common())
    
    def get_top_crashing_processes(self, events: List[CrashEvent],
                                   top_n: int = 10) -> List[tuple]:
        """
        Get top N crashing processes.
        
        Apple UX: Show engineers what to fix first.
        """
        crashes = self._crashes_per_process(events)
        return sorted(crashes.items(), key=lambda x: x[1], reverse=True)[:top_n]
