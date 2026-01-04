"""
Feature Vectorizer - Phase 3

Converts crash events into numerical vectors for ML clustering.

Apple Engineering Principle:
"No strings in ML. Numbers only. Scaled properly."

Key Operations:
1. Extract features from CrashEvent objects
2. Convert to numerical representation
3. Standardize/scale features
4. Handle missing values defensively
"""

from typing import List, Dict, Any, Tuple, Optional
import numpy as np
from dataclasses import dataclass
from sklearn.preprocessing import StandardScaler
from collections import Counter
import hashlib

from schema.crash_event import CrashEvent


@dataclass
class VectorizerConfig:
    """Configuration for feature vectorization."""
    
    # Feature engineering parameters
    use_stack_hash: bool = True
    use_frequency: bool = True
    use_severity: bool = True
    use_device_diversity: bool = True
    use_temporal: bool = True
    
    # Scaling
    apply_scaling: bool = True
    scaler_type: str = "standard"  # "standard" or "minmax"
    
    # Defensive defaults
    default_hash: float = 0.0
    default_frequency: float = 1.0
    default_severity: float = 5.0


class CrashVectorizer:
    """
    Convert crash events to numerical feature vectors.
    
    Apple Interview Gold:
    - Feature engineering from raw data
    - Proper scaling (critical for K-Means/DBSCAN)
    - Defensive handling of missing values
    - Reproducible transformations
    """
    
    def __init__(self, config: Optional[VectorizerConfig] = None):
        """Initialize vectorizer with configuration."""
        self.config = config or VectorizerConfig()
        self.scaler: Optional[StandardScaler] = None
        self.feature_names: List[str] = []
        self.is_fitted: bool = False
        
    def fit_transform(self, events: List[CrashEvent]) -> np.ndarray:
        """
        Fit vectorizer and transform events to feature matrix.
        
        This is the main entry point.
        
        Args:
            events: List of crash events
            
        Returns:
            Feature matrix (n_samples, n_features)
            
        Defensive:
            - Empty events → returns empty array
            - Single event → still works
            - Missing fields → defaults applied
        """
        if not events:
            return np.array([]).reshape(0, 0)
        
        # Extract raw features
        raw_features = self._extract_features(events)
        
        # Convert to numpy array
        X = np.array(raw_features, dtype=np.float64)
        
        # Fit and apply scaling
        if self.config.apply_scaling and X.shape[0] > 0:
            self.scaler = StandardScaler()
            X = self.scaler.fit_transform(X)
            self.is_fitted = True
        
        return X
    
    def transform(self, events: List[CrashEvent]) -> np.ndarray:
        """
        Transform events using fitted scaler.
        
        Must call fit_transform first.
        
        Args:
            events: New crash events
            
        Returns:
            Scaled feature matrix
        """
        if not events:
            return np.array([]).reshape(0, 0)
        
        raw_features = self._extract_features(events)
        X = np.array(raw_features, dtype=np.float64)
        
        if self.config.apply_scaling and self.scaler is not None:
            X = self.scaler.transform(X)
        
        return X
    
    def _extract_features(self, events: List[CrashEvent]) -> List[List[float]]:
        """
        Extract numerical features from crash events.
        
        Feature vector structure:
        [
            stack_signature_hash (numeric),
            crash_frequency,
            severity_score,
            crashed_on_launch (0/1),
            device_diversity,
            os_version_entropy,
            days_since_first_seen,
            is_main_thread (0/1),
            stack_depth,
            platform_code (0=ios, 1=macos, 2=android, etc.)
        ]
        
        Total: 10 features
        """
        features = []
        self.feature_names = [
            'stack_hash_numeric',
            'crash_frequency',
            'severity_score',
            'crashed_on_launch',
            'device_diversity',
            'os_version_entropy',
            'days_since_first',
            'is_main_thread',
            'stack_depth',
            'platform_code'
        ]
        
        # Pre-compute global statistics for normalization
        process_counts = Counter(e.process_name for e in events)
        device_sets = {}
        os_sets = {}
        
        for event in events:
            key = event.process_name
            if key not in device_sets:
                device_sets[key] = set()
                os_sets[key] = set()
            
            if event.device_model:
                device_sets[key].add(event.device_model)
            if event.os_version:
                os_sets[key].add(event.os_version)
        
        # Extract features for each event
        for event in events:
            feature_vector = []
            
            # 1. Stack signature hash (convert hex to numeric)
            if self.config.use_stack_hash:
                hash_val = self._stack_to_numeric_hash(event)
                feature_vector.append(hash_val)
            
            # 2. Crash frequency (for this process)
            if self.config.use_frequency:
                freq = process_counts.get(event.process_name, 1)
                feature_vector.append(float(freq))
            
            # 3. Severity score (0-10)
            if self.config.use_severity:
                severity = self._calculate_severity_score(event)
                feature_vector.append(float(severity))
            
            # 4. Crashed on launch (binary)
            crashed_on_launch = self._detect_launch_crash(event)
            feature_vector.append(1.0 if crashed_on_launch else 0.0)
            
            # 5. Device diversity
            if self.config.use_device_diversity:
                diversity = len(device_sets.get(event.process_name, set()))
                feature_vector.append(float(diversity))
            
            # 6. OS version entropy (diversity of affected OS versions)
            os_diversity = len(os_sets.get(event.process_name, set()))
            feature_vector.append(float(os_diversity))
            
            # 7. Days since first seen (temporal recency)
            if self.config.use_temporal:
                days = self._days_since_first(event, events)
                feature_vector.append(float(days))
            
            # 8. Is main thread (binary)
            is_main = 1.0 if event.crashed_thread == 0 else 0.0
            feature_vector.append(is_main)
            
            # 9. Stack depth
            stack_depth = event.stack_depth if event.stack_depth else 0
            feature_vector.append(float(stack_depth))
            
            # 10. Platform code (categorical → numeric)
            platform_code = self._platform_to_code(event.platform)
            feature_vector.append(float(platform_code))
            
            features.append(feature_vector)
        
        return features
    
    def _stack_to_numeric_hash(self, event: CrashEvent) -> float:
        """
        Convert stack trace to stable numeric hash.
        
        Apple Principle: Same stack → same hash
        """
        if not event.stack_trace or len(event.stack_trace) == 0:
            return self.config.default_hash
        
        # Use top 3 frames for stability
        top_frames = event.stack_trace[:3]
        stack_str = '|'.join(top_frames)
        
        # SHA256 hash → convert first 8 bytes to integer
        hash_bytes = hashlib.sha256(stack_str.encode('utf-8')).digest()[:8]
        hash_int = int.from_bytes(hash_bytes, byteorder='big')
        
        # Normalize to reasonable range (0-1000000)
        return float(hash_int % 1000000)
    
    def _calculate_severity_score(self, event: CrashEvent) -> float:
        """
        Calculate severity score (0-10).
        
        Reuses Phase 2 logic but returns numeric.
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
        
        # Deep stack (corruption indicator)
        if event.stack_depth and event.stack_depth > 20:
            score += 1.0
        
        return min(score, 10.0)
    
    def _detect_launch_crash(self, event: CrashEvent) -> bool:
        """
        Detect if crash happened during app launch.
        
        Heuristic: Stack depth < 5 often indicates launch crash.
        """
        if event.stack_depth and event.stack_depth < 5:
            return True
        
        # Check for launch-related keywords in stack
        if event.stack_trace:
            launch_keywords = ['main', 'didFinishLaunching', 'init', 'start']
            for frame in event.stack_trace[:3]:
                if any(kw in frame.lower() for kw in launch_keywords):
                    return True
        
        return False
    
    def _days_since_first(self, event: CrashEvent, 
                          all_events: List[CrashEvent]) -> float:
        """
        Calculate days since first crash of this type.
        
        Defensive: Missing timestamps → 0 days
        """
        if not event.ingestion_timestamp:
            return 0.0
        
        # Find earliest crash with same process
        same_process = [
            e for e in all_events 
            if e.process_name == event.process_name and e.ingestion_timestamp
        ]
        
        if not same_process:
            return 0.0
        
        earliest = min(e.ingestion_timestamp for e in same_process)
        current = event.ingestion_timestamp
        
        delta = current - earliest
        return float(delta.days)
    
    def _platform_to_code(self, platform: str) -> float:
        """
        Convert platform string to numeric code.
        
        Stable mapping for reproducibility.
        """
        platform_map = {
            'ios': 0.0,
            'macos': 1.0,
            'android': 2.0,
            'linux': 3.0,
            'windows': 4.0,
            'unknown': 5.0
        }
        
        return platform_map.get(platform.lower(), 5.0)
    
    def get_feature_names(self) -> List[str]:
        """Return feature names for interpretation."""
        return self.feature_names.copy()
    
    def get_n_features(self) -> int:
        """Return number of features in vector."""
        return len(self.feature_names)
