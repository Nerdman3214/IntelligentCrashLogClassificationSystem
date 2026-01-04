"""
Impact-Based Prioritization - Phase 3

Rank crash clusters by engineering impact.

Apple Engineering Philosophy:
"Fix what matters. Impact = Frequency × Severity × Reach × Recency"

This is NOT black-box ML.
Every weight is explainable to engineering leadership.

Impact Formula:
Impact = w1·frequency + w2·severity + w3·device_diversity + w4·recency

Weights can be tuned based on business priorities.
"""

from typing import List, Dict, Any, Optional
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass

from schema.crash_event import CrashEvent


@dataclass
class PrioritizationWeights:
    """
    Impact scoring weights.
    
    Apple Engineering: These are tunable based on release phase.
    
    Pre-release: Higher weight on severity
    Post-release: Higher weight on frequency
    """
    
    frequency: float = 0.35        # How often does it crash?
    severity: float = 0.30         # How bad is the crash?
    device_diversity: float = 0.20  # How many users affected?
    recency: float = 0.15          # Is it recent or old?
    
    def normalize(self):
        """Ensure weights sum to 1.0."""
        total = (self.frequency + self.severity + 
                 self.device_diversity + self.recency)
        if total > 0:
            self.frequency /= total
            self.severity /= total
            self.device_diversity /= total
            self.recency /= total


class ImpactScorer:
    """
    Calculate engineering impact for crash clusters.
    
    Apple Interview Gold:
    - Explain why impact scoring beats random triage
    - Understand weight tuning for different scenarios
    - Defend formula design choices
    """
    
    def __init__(self, weights: Optional[PrioritizationWeights] = None):
        """
        Initialize impact scorer.
        
        Args:
            weights: Custom weights or default
        """
        self.weights = weights or PrioritizationWeights()
        self.weights.normalize()
    
    def score_cluster(self, 
                      cluster_events: List[CrashEvent],
                      all_events: List[CrashEvent]) -> float:
        """
        Calculate impact score for a cluster.
        
        Args:
            cluster_events: Crashes in this cluster
            all_events: All crashes (for normalization)
            
        Returns:
            Impact score (0.0 to 1.0)
            
        Defensive:
            - Empty cluster → 0.0
            - Missing fields → safe defaults
        """
        if not cluster_events:
            return 0.0
        
        # Calculate each component
        freq_score = self._frequency_score(cluster_events, all_events)
        sev_score = self._severity_score(cluster_events)
        div_score = self._diversity_score(cluster_events)
        rec_score = self._recency_score(cluster_events)
        
        # Weighted sum
        impact = (
            self.weights.frequency * freq_score +
            self.weights.severity * sev_score +
            self.weights.device_diversity * div_score +
            self.weights.recency * rec_score
        )
        
        return float(np.clip(impact, 0.0, 1.0))
    
    def score_all_clusters(self,
                           clusters: Dict[int, List[CrashEvent]],
                           all_events: List[CrashEvent]) -> Dict[int, float]:
        """
        Score all clusters.
        
        Args:
            clusters: {cluster_id: [events]}
            all_events: All crashes
            
        Returns:
            {cluster_id: impact_score}
        """
        scores = {}
        
        for cluster_id, events in clusters.items():
            scores[cluster_id] = self.score_cluster(events, all_events)
        
        return scores
    
    def rank_clusters(self,
                      clusters: Dict[int, List[CrashEvent]],
                      all_events: List[CrashEvent]) -> List[Dict[str, Any]]:
        """
        Rank clusters by impact (highest first).
        
        Args:
            clusters: {cluster_id: [events]}
            all_events: All crashes
            
        Returns:
            List of cluster summaries sorted by impact
        """
        ranked = []
        
        for cluster_id, events in clusters.items():
            if not events:
                continue
            
            impact = self.score_cluster(events, all_events)
            summary = self._create_cluster_summary(
                cluster_id, events, impact
            )
            ranked.append(summary)
        
        # Sort by impact (descending)
        ranked.sort(key=lambda x: x['impact_score'], reverse=True)
        
        return ranked
    
    def _frequency_score(self, 
                         cluster_events: List[CrashEvent],
                         all_events: List[CrashEvent]) -> float:
        """
        Score based on crash frequency.
        
        Normalized: cluster_size / total_crashes
        
        Range: [0, 1]
        """
        if not all_events:
            return 0.0
        
        cluster_size = len(cluster_events)
        total_size = len(all_events)
        
        return cluster_size / total_size
    
    def _severity_score(self, cluster_events: List[CrashEvent]) -> float:
        """
        Score based on crash severity.
        
        Uses average severity of crashes in cluster.
        
        Range: [0, 1] (normalized from 0-10 scale)
        """
        if not cluster_events:
            return 0.0
        
        severities = []
        for event in cluster_events:
            severity = self._calculate_severity(event)
            severities.append(severity)
        
        avg_severity = np.mean(severities)
        
        # Normalize to [0, 1]
        return avg_severity / 10.0
    
    def _calculate_severity(self, event: CrashEvent) -> float:
        """
        Calculate severity score (0-10).
        
        Reuses Phase 2 logic.
        """
        score = 0.0
        
        # Critical exceptions
        critical_exceptions = {
            "EXC_BAD_ACCESS", "EXC_CRASH",
            "NSInvalidArgumentException", "EXC_BREAKPOINT"
        }
        if event.exception_type in critical_exceptions:
            score += 3.0
        
        # Critical signals
        critical_signals = {"SIGSEGV", "SIGBUS", "SIGKILL", "SIGABRT"}
        if event.signal in critical_signals:
            score += 2.0
        
        # Main thread crash
        if event.crashed_thread == 0:
            score += 1.0
        
        # Deep stack
        if event.stack_depth and event.stack_depth > 20:
            score += 1.0
        
        return min(score, 10.0)
    
    def _diversity_score(self, cluster_events: List[CrashEvent]) -> float:
        """
        Score based on device diversity.
        
        More unique devices = higher impact (more users affected)
        
        Range: [0, 1] (normalized by heuristic max of 100 devices)
        """
        if not cluster_events:
            return 0.0
        
        # Count unique devices
        unique_devices = set()
        for event in cluster_events:
            if event.device_model:
                unique_devices.add(event.device_model)
        
        device_count = len(unique_devices)
        
        # Normalize (assume 100 devices is "very high")
        return min(device_count / 100.0, 1.0)
    
    def _recency_score(self, cluster_events: List[CrashEvent]) -> float:
        """
        Score based on recency.
        
        Recent crashes = higher priority
        
        Range: [0, 1]
        - Last 24 hrs: 1.0
        - Last 7 days: 0.7
        - Last 30 days: 0.3
        - Older: 0.1
        """
        if not cluster_events:
            return 0.0
        
        now = datetime.utcnow()
        
        # Find most recent crash in cluster
        most_recent = None
        for event in cluster_events:
            if event.ingestion_timestamp:
                if most_recent is None:
                    most_recent = event.ingestion_timestamp
                elif event.ingestion_timestamp > most_recent:
                    most_recent = event.ingestion_timestamp
        
        if most_recent is None:
            return 0.5  # Unknown → medium priority
        
        age = now - most_recent
        
        # Decay function
        if age < timedelta(days=1):
            return 1.0
        elif age < timedelta(days=7):
            return 0.7
        elif age < timedelta(days=30):
            return 0.3
        else:
            return 0.1
    
    def _create_cluster_summary(self,
                                cluster_id: int,
                                events: List[CrashEvent],
                                impact: float) -> Dict[str, Any]:
        """
        Create engineer-readable cluster summary.
        
        This is what engineers see in bug trackers.
        
        Returns:
            Summary dictionary
        """
        # Extract key info
        crash_count = len(events)
        
        # Unique devices
        devices = set(e.device_model for e in events if e.device_model)
        affected_devices = len(devices)
        
        # Top exception type
        exceptions = [e.exception_type for e in events]
        top_exception = max(set(exceptions), key=exceptions.count)
        
        # Date range
        timestamps = [e.ingestion_timestamp for e in events
                      if e.ingestion_timestamp]
        if timestamps:
            first_seen = min(timestamps).isoformat()
            last_seen = max(timestamps).isoformat()
        else:
            first_seen = "unknown"
            last_seen = "unknown"
        
        # Sample stack trace (for debugging)
        sample_stack = None
        for event in events:
            if event.stack_trace:
                sample_stack = event.stack_trace[:5]  # Top 5 frames
                break
        
        return {
            'cluster_id': cluster_id,
            'impact_score': round(impact, 3),
            'crash_count': crash_count,
            'affected_devices': affected_devices,
            'top_exception': top_exception,
            'first_seen': first_seen,
            'last_seen': last_seen,
            'sample_stack': sample_stack or []
        }
    
    def get_weights(self) -> Dict[str, float]:
        """Get current weights for transparency."""
        return {
            'frequency': self.weights.frequency,
            'severity': self.weights.severity,
            'device_diversity': self.weights.device_diversity,
            'recency': self.weights.recency
        }


def create_prerelease_scorer() -> ImpactScorer:
    """
    Create scorer tuned for pre-release testing.
    
    Pre-release priority: Severity > Frequency
    (Don't ship critical bugs even if rare)
    """
    weights = PrioritizationWeights(
        frequency=0.20,
        severity=0.50,  # Higher!
        device_diversity=0.20,
        recency=0.10
    )
    return ImpactScorer(weights)


def create_postrelease_scorer() -> ImpactScorer:
    """
    Create scorer tuned for post-release triage.
    
    Post-release priority: Frequency > Severity
    (Fix what affects most users)
    """
    weights = PrioritizationWeights(
        frequency=0.50,  # Higher!
        severity=0.25,
        device_diversity=0.15,
        recency=0.10
    )
    return ImpactScorer(weights)
