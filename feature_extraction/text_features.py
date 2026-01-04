"""
Text feature extraction from crash logs.

Extracts statistical and linguistic features for clustering.
"""

import re
from typing import List, Dict, Any
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
import structlog

from parser.crash_parser import ParsedLog

logger = structlog.get_logger(__name__)


class TextFeatureExtractor:
    """Extract text-based features from crash logs."""
    
    def __init__(self, max_features: int = 500):
        """
        Initialize text feature extractor.
        
        Args:
            max_features: Maximum number of TF-IDF features
        """
        self.max_features = max_features
        self.vectorizer = TfidfVectorizer(
            max_features=max_features,
            stop_words='english',
            ngram_range=(1, 2),
            min_df=1,
        )
        self.is_fitted = False
    
    def extract_features(self, logs: List[ParsedLog]) -> np.ndarray:
        """
        Extract features from parsed logs.
        
        Args:
            logs: List of ParsedLog objects
            
        Returns:
            Feature matrix (n_samples, n_features)
        """
        try:
            if not logs:
                logger.warning("No logs to extract features from")
                return np.array([])
            
            # Combine text fields for each log
            texts = [self._combine_text(log) for log in logs]
            
            # Extract TF-IDF features
            if not self.is_fitted:
                features = self.vectorizer.fit_transform(texts)
                self.is_fitted = True
            else:
                features = self.vectorizer.transform(texts)
            
            # Add statistical features
            stat_features = np.array([self._extract_statistical_features(log) 
                                      for log in logs])
            
            # Combine features
            combined = np.hstack([features.toarray(), stat_features])
            
            logger.info("Feature extraction complete",
                       n_samples=len(logs),
                       n_features=combined.shape[1])
            
            return combined
            
        except Exception as e:
            logger.error("Feature extraction failed", error=str(e))
            # Return zero features rather than crashing
            return np.zeros((len(logs), self.max_features + 10))
    
    def _combine_text(self, log: ParsedLog) -> str:
        """Combine relevant text fields from a log."""
        parts = []
        
        if log.error_type:
            parts.append(log.error_type)
        
        if log.error_message:
            parts.append(log.error_message)
        
        if log.stack_trace:
            # Use only function/method names from stack trace
            stack_text = ' '.join(self._extract_symbols(log.stack_trace))
            parts.append(stack_text)
        
        return ' '.join(parts) if parts else log.raw_text[:500]
    
    def _extract_symbols(self, stack_trace: List[str]) -> List[str]:
        """Extract function/method names from stack trace."""
        symbols = []
        
        for line in stack_trace:
            # Extract function names (simplified)
            matches = re.findall(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\(', line)
            symbols.extend(matches)
        
        return symbols
    
    def _extract_statistical_features(self, log: ParsedLog) -> np.ndarray:
        """Extract statistical features from log."""
        features = []
        
        # Stack trace depth
        features.append(len(log.stack_trace))
        
        # Error message length
        features.append(len(log.error_message) if log.error_message else 0)
        
        # Severity encoding
        severity_map = {'FATAL': 4, 'ERROR': 3, 'WARNING': 2, 'INFO': 1, 'UNKNOWN': 0}
        features.append(severity_map.get(log.severity, 0))
        
        # Has timestamp
        features.append(1 if log.timestamp else 0)
        
        # Parse error count
        features.append(len(log.parse_errors))
        
        # Raw text length (normalized)
        features.append(min(len(log.raw_text) / 1000, 10))
        
        # Number of lines
        features.append(log.raw_text.count('\n'))
        
        # Has error type
        features.append(1 if log.error_type and log.error_type != "UNKNOWN" else 0)
        
        # Has metadata
        features.append(len(log.metadata))
        
        # Is valid
        features.append(1 if log.is_valid else 0)
        
        return np.array(features, dtype=float)
    
    def get_feature_names(self) -> List[str]:
        """Get names of extracted features."""
        tfidf_names = self.vectorizer.get_feature_names_out().tolist() if self.is_fitted else []
        stat_names = [
            'stack_depth',
            'message_length',
            'severity',
            'has_timestamp',
            'parse_errors',
            'text_length_norm',
            'line_count',
            'has_error_type',
            'metadata_count',
            'is_valid',
        ]
        return tfidf_names + stat_names
