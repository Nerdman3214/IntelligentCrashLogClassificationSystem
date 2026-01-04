"""
Feature Aggregation - Phase 2

Orchestrates all feature extractors and combines results.

Apple Pattern: Pipeline pattern - sequential processing with fail-soft.
"""

from typing import List, Dict, Any
import json
from pathlib import Path

from schema.crash_event import CrashEvent
from features.crash_frequency import CrashFrequencyExtractor
from features.stack_signature import StackSignatureExtractor
from features.time_series import TimeSeriesExtractor
from features.device_stability import DeviceStabilityExtractor


class FeatureAggregator:
    """
    Aggregates all Phase 2 features.
    
    Apple Engineering:
    - Runs all extractors
    - Combines results
    - Never fails on partial data
    - Produces structured output
    """
    
    def __init__(self):
        """Initialize all feature extractors."""
        self.extractors = {
            'frequency': CrashFrequencyExtractor(),
            'signatures': StackSignatureExtractor(top_n_frames=3),
            'time_series': TimeSeriesExtractor(),
            'stability': DeviceStabilityExtractor(),
        }
    
    def extract_all_features(self, events: List[CrashEvent]) -> Dict[str, Any]:
        """
        Run all feature extractors.
        
        Defensive: If one extractor fails, others still run.
        """
        if not events:
            return self._empty_features()
        
        features = {
            'metadata': {
                'total_events': len(events),
                'feature_extractors': list(self.extractors.keys())
            }
        }
        
        # Run each extractor
        for name, extractor in self.extractors.items():
            try:
                extracted = extractor.extract(events)
                features[name] = extracted
            except Exception as e:
                # Fail-soft: Log error but continue
                features[name] = {
                    'error': f"Extraction failed: {str(e)}",
                    'status': 'failed'
                }
        
        return features
    
    def save_features(self, features: Dict[str, Any],
                     output_path: str) -> None:
        """
        Save features to JSON file.
        
        Apple Pattern: Structured output for downstream consumption.
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w') as f:
            json.dump(features, f, indent=2, default=str)
        
        print(f"💾 Features saved to {output_path}")
    
    def get_feature_summary(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate high-level summary of extracted features.
        
        Apple UX: Show engineers what matters.
        """
        if not features or 'metadata' not in features:
            return {}
        
        summary = {
            'total_crashes': features['metadata']['total_events'],
        }
        
        # Frequency features
        if 'frequency' in features:
            freq = features['frequency']
            summary['unique_processes'] = freq.get('unique_processes', 0)
            summary['top_crashing_process'] = self._get_top_process(freq)
        
        # Signature features
        if 'signatures' in features:
            sigs = features['signatures']
            summary['unique_crash_signatures'] = sigs.get('unique_signatures', 0)
            summary['most_common_crash'] = sigs.get('most_common_signature')
        
        # Time-series features
        if 'time_series' in features:
            ts = features['time_series']
            summary['mtbc_hours'] = ts.get('mtbc_hours', 0)
            summary['burst_detected'] = ts.get('burst_detected', False)
        
        # Stability features
        if 'stability' in features:
            stab = features['stability']
            summary['critical_crashes'] = stab.get('critical_crash_count', 0)
        
        return summary
    
    def _get_top_process(self, freq_features: Dict) -> str:
        """Extract top crashing process from frequency features."""
        crashes_per_process = freq_features.get('crashes_per_process', {})
        if not crashes_per_process:
            return "N/A"
        
        # Return first process (already sorted by count)
        return list(crashes_per_process.keys())[0]
    
    def _empty_features(self) -> Dict[str, Any]:
        """Safe default for empty input."""
        return {
            'metadata': {
                'total_events': 0,
                'feature_extractors': []
            }
        }
