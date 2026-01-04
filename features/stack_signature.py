"""
Stack Trace Signature Generation - Phase 2

CRITICAL Apple Feature: Deduplicate crashes across devices.

Same bug shows up on 1000 devices → single signature
This is industry-standard crash analytics.
"""

import hashlib
from typing import List, Dict, Any, Optional
from collections import Counter

from schema.crash_event import CrashEvent
from features import FeatureExtractor


class StackSignatureExtractor(FeatureExtractor):
    """
    Generate stable hash signatures from stack traces.
    
    Apple Use Case:
    - Same crash on 1000 devices = 1 signature
    - Group crashes by root cause
    - Prioritize by signature frequency
    
    Algorithm:
    1. Extract top N frames (default 3)
    2. Normalize addresses/offsets
    3. Hash the normalized stack
    4. Return stable signature
    """
    
    def __init__(self, top_n_frames: int = 3):
        """
        Initialize signature generator.
        
        Args:
            top_n_frames: Number of stack frames to include (default 3)
                         Apple typically uses 3-5 frames
        """
        self.top_n_frames = top_n_frames
    
    def extract(self, events: List[CrashEvent]) -> Dict[str, Any]:
        """
        Extract stack signatures from all events.
        
        Returns:
            - signatures: List of (event_id, signature) tuples
            - signature_counts: Frequency of each signature
            - unique_signatures: Number of unique crash types
        """
        if not self.validate_input(events):
            return self._empty_result()
        
        if not events:
            return self._empty_result()
        
        signatures = []
        for i, event in enumerate(events):
            sig = self.generate_signature(event)
            signatures.append({
                'event_index': i,
                'signature': sig,
                'process_name': event.process_name,
                'platform': event.platform
            })
        
        # Count signature frequencies
        sig_list = [s['signature'] for s in signatures]
        signature_counts = Counter(sig_list)
        
        features = {
            'signatures': signatures,
            'signature_counts': dict(signature_counts.most_common()),
            'unique_signatures': len(signature_counts),
            'most_common_signature': signature_counts.most_common(1)[0]
                                    if signature_counts else None,
        }
        
        return features
    
    def get_feature_names(self) -> List[str]:
        """Feature names for validation."""
        return [
            'signatures',
            'signature_counts',
            'unique_signatures',
            'most_common_signature',
        ]
    
    def generate_signature(self, event: CrashEvent) -> str:
        """
        Generate stable signature for a single crash.
        
        Apple Algorithm:
        1. Extract top N frames from stack trace
        2. Normalize (remove addresses, keep symbols)
        3. Hash with SHA256
        4. Return hex digest
        
        Defensive: Handles missing/empty stack traces.
        """
        if not event.stack_trace or len(event.stack_trace) == 0:
            # No stack trace → fallback signature
            return self._fallback_signature(event)
        
        # Extract top N frames
        top_frames = event.stack_trace[:self.top_n_frames]
        
        # Normalize each frame
        normalized_frames = [self._normalize_frame(f) for f in top_frames]
        
        # Combine into single string
        signature_input = '|'.join(normalized_frames)
        
        # Add exception type for better grouping
        signature_input += f"|{event.exception_type}"
        
        # Hash
        signature_hash = hashlib.sha256(
            signature_input.encode('utf-8')
        ).hexdigest()
        
        # Return first 16 chars (sufficient for uniqueness)
        return signature_hash[:16]
    
    def _normalize_frame(self, frame: str) -> str:
        """
        Normalize a stack frame for hashing.
        
        Remove:
        - Memory addresses (0x...)
        - Offsets (+ 123)
        - Whitespace variations
        
        Keep:
        - Library names
        - Function names
        - Frame order
        
        Example:
        '0  libsystem_kernel.dylib  0x00007fff203a33fa __pthread_kill + 10'
        →
        'libsystem_kernel.dylib::__pthread_kill'
        """
        import re
        
        # Remove leading frame number
        frame = re.sub(r'^\d+\s+', '', frame)
        
        # Remove hex addresses (e.g., 0x1234, +0x5678)
        frame = re.sub(r'[+\-]?0x[0-9a-fA-F]+', '', frame)
        
        # Remove standalone + or - and numbers
        frame = re.sub(r'\s*[+\-]\s*\d+', '', frame)
        frame = re.sub(r'\s+', ' ', frame).strip()
        
        # Extract library and function
        # Pattern: library function
        parts = frame.split()
        
        if len(parts) >= 2:
            library = parts[0]
            function = parts[1]
            return f"{library}::{function}"
        elif len(parts) == 1:
            return parts[0]
        
        # Fallback
        return frame if frame else "UNKNOWN"
    
    def _fallback_signature(self, event: CrashEvent) -> str:
        """
        Generate signature when stack trace is missing.
        
        Apple Pattern: Use exception type + process name.
        """
        sig_input = f"{event.exception_type}|{event.process_name}"
        return hashlib.sha256(sig_input.encode('utf-8')).hexdigest()[:16]
    
    def _empty_result(self) -> Dict[str, Any]:
        """Safe default for empty input."""
        return {
            'signatures': [],
            'signature_counts': {},
            'unique_signatures': 0,
            'most_common_signature': None,
        }
    
    def group_by_signature(self, events: List[CrashEvent]) -> Dict[str, List[int]]:
        """
        Group crash events by signature.
        
        Returns:
            Dictionary mapping signature → list of event indices
            
        Apple Use: "Show me all crashes with this signature"
        """
        groups = {}
        for i, event in enumerate(events):
            sig = self.generate_signature(event)
            if sig not in groups:
                groups[sig] = []
            groups[sig].append(i)
        return groups
    
    def get_signature_stats(self, events: List[CrashEvent]) -> List[Dict]:
        """
        Get statistics for each unique signature.
        
        Returns list sorted by frequency (most common first).
        
        Apple Dashboard: Top crash signatures to fix.
        """
        if not events:
            return []
        
        groups = self.group_by_signature(events)
        stats = []
        
        for signature, indices in groups.items():
            # Get representative event
            representative = events[indices[0]]
            
            # Collect platforms
            platforms = {events[i].platform for i in indices}
            
            # Collect processes
            processes = {events[i].process_name for i in indices}
            
            stats.append({
                'signature': signature,
                'count': len(indices),
                'platforms': list(platforms),
                'processes': list(processes),
                'exception_type': representative.exception_type,
                'sample_stack': representative.stack_trace[:5]
                               if representative.stack_trace else []
            })
        
        # Sort by count (most frequent first)
        return sorted(stats, key=lambda x: x['count'], reverse=True)
