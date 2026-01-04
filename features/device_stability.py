"""
Device Stability Metrics - Phase 2

Measures stability per device, process, or platform.

Apple Use: Identify problematic configurations.
"""

from typing import List, Dict, Any
from collections import defaultdict

from schema.crash_event import CrashEvent
from features import FeatureExtractor


class DeviceStabilityExtractor(FeatureExtractor):
    """
    Calculate stability scores and severity heuristics.
    
    Apple Pattern: Rule-based severity (no ML yet).
    """
    
    def extract(self, events: List[CrashEvent]) -> Dict[str, Any]:
        """Extract stability and severity features."""
        if not self.validate_input(events):
            return self._empty_result()
        
        if not events:
            return self._empty_result()
        
        features = {
            'severity_distribution': self._calculate_severity_distribution(events),
            'stability_by_platform': self._calculate_platform_stability(events),
            'critical_crash_count': self._count_critical_crashes(events),
            'high_severity_processes': self._identify_unstable_processes(events),
        }
        
        return features
    
    def get_feature_names(self) -> List[str]:
        """Feature names for validation."""
        return [
            'severity_distribution',
            'stability_by_platform',
            'critical_crash_count',
            'high_severity_processes',
        ]
    
    def calculate_severity(self, event: CrashEvent) -> str:
        """
        Calculate crash severity using Apple heuristics.
        
        Rules:
        - EXC_BAD_ACCESS → HIGH
        - SIGSEGV/SIGBUS → HIGH
        - Main thread (0) crash → +1 severity
        - Deep stack (>20) → MEDIUM
        - Unknown → LOW
        
        Returns: "CRITICAL", "HIGH", "MEDIUM", "LOW"
        """
        severity_score = 0
        
        # Exception type scoring
        critical_exceptions = {
            'EXC_BAD_ACCESS', 'EXC_CRASH', 'SIGKILL'
        }
        high_exceptions = {
            'SIGSEGV', 'SIGBUS', 'SIGABRT', 'EXC_BAD_INSTRUCTION'
        }
        
        if event.exception_type in critical_exceptions:
            severity_score += 3
        elif event.exception_type in high_exceptions:
            severity_score += 2
        
        # Signal scoring
        critical_signals = {'SIGSEGV', 'SIGBUS', 'SIGKILL'}
        if event.signal in critical_signals:
            severity_score += 2
        
        # Main thread crash (more serious)
        if event.crashed_thread == 0:
            severity_score += 1
        
        # Deep stack (complex failure)
        if event.stack_depth and event.stack_depth > 20:
            severity_score += 1
        
        # Convert score to severity level
        if severity_score >= 5:
            return "CRITICAL"
        elif severity_score >= 3:
            return "HIGH"
        elif severity_score >= 1:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _calculate_severity_distribution(self, events: List[CrashEvent]) -> Dict[str, int]:
        """Count crashes by severity level."""
        distribution = defaultdict(int)
        
        for event in events:
            severity = self.calculate_severity(event)
            distribution[severity] += 1
        
        return dict(distribution)
    
    def _calculate_platform_stability(self, events: List[CrashEvent]) -> Dict[str, Dict]:
        """
        Calculate stability metrics per platform.
        
        Returns crash counts and severity breakdown per platform.
        """
        platform_stats = defaultdict(lambda: {
            'total_crashes': 0,
            'critical': 0,
            'high': 0,
            'medium': 0,
            'low': 0
        })
        
        for event in events:
            platform = event.platform
            severity = self.calculate_severity(event)
            
            platform_stats[platform]['total_crashes'] += 1
            platform_stats[platform][severity.lower()] += 1
        
        return dict(platform_stats)
    
    def _count_critical_crashes(self, events: List[CrashEvent]) -> int:
        """Count number of CRITICAL severity crashes."""
        return sum(1 for e in events
                  if self.calculate_severity(e) == "CRITICAL")
    
    def _identify_unstable_processes(self, events: List[CrashEvent],
                                    threshold: int = 3) -> List[Dict]:
        """
        Identify processes with multiple high-severity crashes.
        
        Apple Use: "What apps should we fix first?"
        """
        process_severity = defaultdict(lambda: {
            'critical': 0,
            'high': 0,
            'total': 0
        })
        
        for event in events:
            if event.process_name == "UNKNOWN":
                continue
            
            severity = self.calculate_severity(event)
            process = event.process_name
            
            process_severity[process]['total'] += 1
            if severity == "CRITICAL":
                process_severity[process]['critical'] += 1
            elif severity == "HIGH":
                process_severity[process]['high'] += 1
        
        # Filter processes with high-severity crashes
        unstable = []
        for process, stats in process_severity.items():
            if stats['critical'] >= threshold or stats['high'] >= threshold:
                unstable.append({
                    'process': process,
                    'critical_crashes': stats['critical'],
                    'high_crashes': stats['high'],
                    'total_crashes': stats['total']
                })
        
        # Sort by severity (critical first)
        return sorted(unstable,
                     key=lambda x: (x['critical_crashes'], x['high_crashes']),
                     reverse=True)
    
    def _empty_result(self) -> Dict[str, Any]:
        """Safe default for empty input."""
        return {
            'severity_distribution': {},
            'stability_by_platform': {},
            'critical_crash_count': 0,
            'high_severity_processes': [],
        }
