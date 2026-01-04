"""
Priority detection for crash logs.

Identifies critical crashes that need immediate attention.
"""

from typing import List, Dict, Any
import numpy as np
import structlog

from parser.crash_parser import ParsedLog

logger = structlog.get_logger(__name__)


class PriorityDetector:
    """Detect high-priority crash logs."""
    
    CRITICAL_KEYWORDS = [
        'sigsegv', 'sigkill', 'sigabrt', 'fatal', 'abort',
        'out of memory', 'oom', 'stack overflow', 'deadlock',
        'segmentation fault', 'null pointer', 'access violation',
    ]
    
    HIGH_PRIORITY_ERRORS = [
        'NullPointerException', 'SegmentationFault', 'OutOfMemoryError',
        'StackOverflowError', 'AssertionError', 'FatalError',
    ]
    
    def __init__(self, threshold_score: float = 7.0):
        """
        Initialize priority detector.
        
        Args:
            threshold_score: Minimum score for high priority (0-10 scale)
        """
        self.threshold_score = threshold_score
    
    def detect_priority(self, logs: List[ParsedLog]) -> List[Dict[str, Any]]:
        """
        Detect priority levels for crash logs.
        
        Args:
            logs: List of ParsedLog objects
            
        Returns:
            List of dicts with priority info for each log
        """
        try:
            priorities = []
            
            for log in logs:
                score = self._calculate_priority_score(log)
                
                priority_info = {
                    'log': log,
                    'priority_score': score,
                    'priority_level': self._score_to_level(score),
                    'reasons': self._get_priority_reasons(log, score),
                }
                
                priorities.append(priority_info)
            
            # Sort by priority score
            priorities.sort(key=lambda x: x['priority_score'], reverse=True)
            
            logger.info("Priority detection complete",
                       total=len(logs),
                       high_priority=sum(1 for p in priorities 
                                        if p['priority_level'] == 'CRITICAL'))
            
            return priorities
            
        except Exception as e:
            logger.error("Priority detection failed", error=str(e))
            return []
    
    def _calculate_priority_score(self, log: ParsedLog) -> float:
        """Calculate priority score (0-10 scale)."""
        score = 0.0
        
        try:
            # Severity contribution
            severity_scores = {
                'FATAL': 4.0,
                'ERROR': 2.5,
                'WARNING': 1.0,
                'INFO': 0.5,
                'UNKNOWN': 0.0,
            }
            score += severity_scores.get(log.severity, 0)
            
            # Critical keyword detection
            text_lower = log.raw_text.lower()
            critical_count = sum(1 for keyword in self.CRITICAL_KEYWORDS 
                               if keyword in text_lower)
            score += min(critical_count * 1.5, 4.0)
            
            # High-priority error types
            if log.error_type in self.HIGH_PRIORITY_ERRORS:
                score += 2.0
            
            # Stack trace depth (deep traces often indicate serious issues)
            if len(log.stack_trace) > 10:
                score += 1.0
            
            # Parse errors reduce priority (might be noise)
            if log.parse_errors:
                score -= min(len(log.parse_errors) * 0.5, 2.0)
            
            # Cap score at 10
            score = min(max(score, 0), 10)
            
        except Exception as e:
            logger.error("Priority score calculation failed", error=str(e))
            score = 5.0  # Default medium priority
        
        return round(score, 2)
    
    def _score_to_level(self, score: float) -> str:
        """Convert numeric score to priority level."""
        if score >= 8.0:
            return 'CRITICAL'
        elif score >= 6.0:
            return 'HIGH'
        elif score >= 4.0:
            return 'MEDIUM'
        elif score >= 2.0:
            return 'LOW'
        else:
            return 'MINIMAL'
    
    def _get_priority_reasons(self, log: ParsedLog, score: float) -> List[str]:
        """Get human-readable reasons for priority level."""
        reasons = []
        
        try:
            # Severity reason
            if log.severity in ['FATAL', 'ERROR']:
                reasons.append(f"Severity: {log.severity}")
            
            # Critical keywords
            text_lower = log.raw_text.lower()
            found_keywords = [kw for kw in self.CRITICAL_KEYWORDS 
                            if kw in text_lower]
            if found_keywords:
                reasons.append(f"Critical keywords: {', '.join(found_keywords[:3])}")
            
            # Error type
            if log.error_type in self.HIGH_PRIORITY_ERRORS:
                reasons.append(f"Critical error type: {log.error_type}")
            
            # Stack depth
            if len(log.stack_trace) > 10:
                reasons.append(f"Deep stack trace ({len(log.stack_trace)} frames)")
            
            # Parse issues
            if log.parse_errors:
                reasons.append(f"Parse errors detected ({len(log.parse_errors)})")
            
        except Exception as e:
            logger.error("Reason extraction failed", error=str(e))
        
        return reasons
    
    def get_high_priority_logs(
        self, 
        priorities: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Filter to only high-priority logs."""
        return [p for p in priorities 
                if p['priority_score'] >= self.threshold_score]
