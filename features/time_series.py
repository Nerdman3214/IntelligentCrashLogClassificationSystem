"""
Time-Series Stability Metrics - Phase 2

Calculate temporal stability signals:
- Mean Time Between Crashes (MTBC)
- Crash rate changes (before/after release)
- Burst detection (sudden spike in crashes)

Apple Engineering: These metrics detect regressions BEFORE users complain.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from collections import defaultdict
import statistics

from schema.crash_event import CrashEvent
from features import FeatureExtractor


class TimeSeriesExtractor(FeatureExtractor):
    """
    Extract time-based stability metrics.
    
    CRITICAL for Apple Release Engineering:
    - Detect when new releases break things
    - Monitor stability trends
    - Alert on crash spikes
    """
    
    def extract(self, events: List[CrashEvent]) -> Dict[str, Any]:
        """
        Extract time-series features defensively.
        
        Handles:
        - Missing timestamps → fallback to now
        - Single crash → no division by zero
        - Empty data → safe defaults
        """
        if not self.validate_input(events):
            return self._empty_result()
        
        if not events:
            return self._empty_result()
        
        features = {
            'total_events': len(events),
            'time_span_days': self._calculate_time_span(events),
            'mtbc_hours': self._calculate_mtbc(events),
            'crashes_per_hour': self._calculate_crash_rate(events),
            'burst_detected': self._detect_burst(events),
            'daily_trend': self._calculate_daily_trend(events),
        }
        
        return features
    
    def get_feature_names(self) -> List[str]:
        """Feature names for validation."""
        return [
            'total_events',
            'time_span_days',
            'mtbc_hours',
            'crashes_per_hour',
            'burst_detected',
            'daily_trend',
        ]
    
    def _calculate_time_span(self, events: List[CrashEvent]) -> float:
        """
        Calculate time span covered by events.
        
        Returns days between first and last crash.
        Defensive: Handles invalid timestamps.
        """
        timestamps = self._extract_valid_timestamps(events)
        
        if len(timestamps) < 2:
            return 0.0
        
        time_span = max(timestamps) - min(timestamps)
        return time_span.total_seconds() / 86400  # Convert to days
    
    def _calculate_mtbc(self, events: List[CrashEvent]) -> float:
        """
        Calculate Mean Time Between Crashes.
        
        Formula: total_time / (crash_count - 1)
        
        Apple Pattern: NEVER divide by zero.
        """
        timestamps = self._extract_valid_timestamps(events)
        
        if len(timestamps) < 2:
            # Can't calculate MTBC with < 2 crashes
            return float('inf')
        
        time_span = max(timestamps) - min(timestamps)
        total_hours = time_span.total_seconds() / 3600
        
        # Number of intervals = crashes - 1
        intervals = len(timestamps) - 1
        
        # Defensive: Should never be zero, but just in case
        mtbc = total_hours / max(intervals, 1)
        
        return round(mtbc, 2)
    
    def _calculate_crash_rate(self, events: List[CrashEvent]) -> float:
        """
        Calculate crashes per hour.
        
        Defensive: Never divide by zero.
        """
        timestamps = self._extract_valid_timestamps(events)
        
        if not timestamps:
            return 0.0
        
        if len(timestamps) == 1:
            # Single crash, assume 1-hour window
            return 1.0
        
        time_span = max(timestamps) - min(timestamps)
        total_hours = time_span.total_seconds() / 3600
        
        # Defensive: Prevent division by zero
        if total_hours < 0.01:  # Less than 1 minute
            total_hours = 1.0
        
        rate = len(timestamps) / total_hours
        return round(rate, 4)
    
    def _detect_burst(self, events: List[CrashEvent],
                     threshold: float = 5.0) -> bool:
        """
        Detect crash bursts (sudden spikes).
        
        Algorithm:
        1. Calculate hourly crash rates
        2. If any hour exceeds threshold → burst detected
        
        Apple Use: Alert engineers on sudden instability.
        """
        timestamps = self._extract_valid_timestamps(events)
        
        if len(timestamps) < 2:
            return False
        
        # Group crashes by hour
        hourly_counts = defaultdict(int)
        
        for ts in timestamps:
            hour_key = ts.replace(minute=0, second=0, microsecond=0)
            hourly_counts[hour_key] += 1
        
        # Check if any hour exceeds threshold
        max_hourly = max(hourly_counts.values())
        return max_hourly >= threshold
    
    def _calculate_daily_trend(self, events: List[CrashEvent]) -> Dict[str, Any]:
        """
        Calculate daily crash trend.
        
        Returns:
        - increasing: True if crashes trending up
        - average_per_day: Mean crashes per day
        - std_dev: Standard deviation (variability)
        """
        timestamps = self._extract_valid_timestamps(events)
        
        if not timestamps:
            return {
                'increasing': False,
                'average_per_day': 0.0,
                'std_dev': 0.0
            }
        
        # Group by day
        daily_counts = defaultdict(int)
        for ts in timestamps:
            day_key = ts.date()
            daily_counts[day_key] += 1
        
        counts = list(daily_counts.values())
        
        if len(counts) < 2:
            return {
                'increasing': False,
                'average_per_day': counts[0] if counts else 0.0,
                'std_dev': 0.0
            }
        
        # Calculate trend (simple: compare first half vs second half)
        mid = len(counts) // 2
        first_half_avg = statistics.mean(counts[:mid])
        second_half_avg = statistics.mean(counts[mid:])
        
        return {
            'increasing': second_half_avg > first_half_avg,
            'average_per_day': round(statistics.mean(counts), 2),
            'std_dev': round(statistics.stdev(counts), 2)
                      if len(counts) > 1 else 0.0
        }
    
    def _extract_valid_timestamps(self, events: List[CrashEvent]) -> List[datetime]:
        """
        Extract valid timestamps from events.
        
        Apple Defensive Pattern: Handle all timestamp formats.
        """
        timestamps = []
        
        for event in events:
            ts = self._parse_timestamp(event.ingestion_timestamp)
            if ts:
                timestamps.append(ts)
        
        return sorted(timestamps)
    
    def _parse_timestamp(self, ts_value: Any) -> Optional[datetime]:
        """
        Parse timestamp from various formats.
        
        Defensive: Never crash on bad input.
        """
        if ts_value is None:
            return None
        
        # Already a datetime
        if isinstance(ts_value, datetime):
            return ts_value
        
        # String format (ISO)
        if isinstance(ts_value, str):
            try:
                return datetime.fromisoformat(ts_value.replace('Z', '+00:00'))
            except (ValueError, AttributeError):
                return None
        
        return None
    
    def _empty_result(self) -> Dict[str, Any]:
        """Safe default for empty input."""
        return {
            'total_events': 0,
            'time_span_days': 0.0,
            'mtbc_hours': float('inf'),
            'crashes_per_hour': 0.0,
            'burst_detected': False,
            'daily_trend': {
                'increasing': False,
                'average_per_day': 0.0,
                'std_dev': 0.0
            }
        }
    
    def calculate_crash_rate_delta(self,
                                   before_events: List[CrashEvent],
                                   after_events: List[CrashEvent]) -> Dict[str, Any]:
        """
        Calculate crash rate change before/after release.
        
        CRITICAL Apple Use Case:
        "Did our new release make things worse?"
        
        Returns:
        - before_rate: Crashes/hour before
        - after_rate: Crashes/hour after
        - delta: Change in rate
        - regression_detected: True if rate increased
        """
        before_rate = self._calculate_crash_rate(before_events)
        after_rate = self._calculate_crash_rate(after_events)
        
        delta = after_rate - before_rate
        
        # Regression if rate increased by > 20%
        regression = (after_rate > before_rate * 1.2)
        
        return {
            'before_rate': before_rate,
            'after_rate': after_rate,
            'delta': round(delta, 4),
            'percent_change': round((delta / max(before_rate, 0.01)) * 100, 2),
            'regression_detected': regression
        }
