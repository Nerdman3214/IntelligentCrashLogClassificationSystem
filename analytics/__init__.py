"""
Analytics aggregation module for Phase 2.
"""

from .aggregations import FeatureAggregator
from .summaries import generate_summary_report

__all__ = ['FeatureAggregator', 'generate_summary_report']
