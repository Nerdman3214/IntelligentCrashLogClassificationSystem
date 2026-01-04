"""
Feature extraction infrastructure for Phase 2.

Apple Engineering Pattern: Strategy Pattern
- All feature extractors share the same interface
- Composable, testable, defensive
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
from schema.crash_event import CrashEvent


class FeatureExtractor(ABC):
    """
    Base interface for all feature extractors.
    
    Apple Pattern: Every extractor must:
    1. Handle empty input gracefully
    2. Never crash on bad data
    3. Return structured output
    4. Be independently testable
    """
    
    @abstractmethod
    def extract(self, events: List[CrashEvent]) -> Dict[str, Any]:
        """
        Extract features from crash events.
        
        Args:
            events: List of normalized crash events from Phase 1
            
        Returns:
            Dictionary of features with descriptive keys
            
        Defensive: Must handle empty list, None values, missing fields
        """
        pass
    
    @abstractmethod
    def get_feature_names(self) -> List[str]:
        """
        Return list of feature names this extractor produces.
        
        For documentation and validation.
        """
        pass
    
    def validate_input(self, events: List[CrashEvent]) -> bool:
        """
        Validate input before processing.
        
        Apple Pattern: Fail fast on obviously bad input,
        but be lenient on recoverable issues.
        """
        if events is None:
            return False
        if not isinstance(events, list):
            return False
        return True
