"""Feature extraction module for crash logs."""

from .text_features import TextFeatureExtractor
from .semantic_features import SemanticFeatureExtractor

__all__ = ["TextFeatureExtractor", "SemanticFeatureExtractor"]
