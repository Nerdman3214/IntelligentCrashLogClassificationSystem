"""
Regression Detection - Detect crash spikes after releases

Apple Reliability Engineering:
- Statistical rules (3-sigma)
- Release-aware detection
- No false alarms

Use Cases:
- Detect bad releases
- Rollback candidates
- A/B test validation
"""

from typing import Dict, List, Optional
import numpy as np
from dataclasses import dataclass
from datetime import datetime
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class RegressionAlert:
    """
    Regression detection result.
    
    Apple Pattern: Actionable alerts only.
    """
    is_regression: bool
    severity: str  # "critical", "major", "minor"
    current_rate: float
    baseline_mean: float
    baseline_std: float
    sigma_deviation: float  # How many std devs above baseline
    recommended_action: str
    confidence: float  # 0.0 to 1.0
    
    def to_dict(self) -> Dict:
        """Convert to API-friendly format."""
        return {
            "is_regression": self.is_regression,
            "severity": self.severity,
            "current_rate": round(self.current_rate, 4),
            "baseline_mean": round(self.baseline_mean, 4),
            "baseline_std": round(self.baseline_std, 4),
            "sigma_deviation": round(self.sigma_deviation, 2),
            "recommended_action": self.recommended_action,
            "confidence": round(self.confidence, 3)
        }


class RegressionDetector:
    """
    Statistical regression detection for crash rate spikes.
    
    Apple Approach:
    - 3-sigma rule (statistical significance)
    - Compare current vs baseline
    - Release-aware (optional)
    - Low false positive rate
    """
    
    # Severity thresholds (in sigmas)
    CRITICAL_SIGMA = 5.0  # 5 sigma = extremely rare
    MAJOR_SIGMA = 3.0     # 3 sigma = significant
    MINOR_SIGMA = 2.0     # 2 sigma = noticeable
    
    def __init__(
        self,
        baseline_window: int = 14,  # 14-day baseline
        detection_window: int = 1,  # 1-day current
        min_baseline_samples: int = 10
    ):
        """
        Initialize regression detector.
        
        Args:
            baseline_window: Days for baseline calculation
            detection_window: Days for current rate
            min_baseline_samples: Minimum samples for valid baseline
        """
        self.baseline_window = baseline_window
        self.detection_window = detection_window
        self.min_baseline_samples = min_baseline_samples
        
        logger.info(
            "RegressionDetector initialized",
            baseline_window=baseline_window,
            detection_window=detection_window
        )
    
    def detect(
        self,
        historical_rates: List[float],
        current_rate: float,
        timestamps: Optional[List[datetime]] = None
    ) -> RegressionAlert:
        """
        Detect if current rate represents a regression.
        
        Statistical Rule:
        if current_rate > baseline_mean + N * baseline_std:
            regression_detected = True
        
        Args:
            historical_rates: Baseline crash rates
            current_rate: Current crash rate to check
            timestamps: Optional timestamps for validation
            
        Returns:
            RegressionAlert with detection result
        """
        # Defensive validation
        if len(historical_rates) < self.min_baseline_samples:
            logger.warning(
                "Insufficient baseline data",
                samples=len(historical_rates),
                min_required=self.min_baseline_samples
            )
            return RegressionAlert(
                is_regression=False,
                severity="unknown",
                current_rate=current_rate,
                baseline_mean=0.0,
                baseline_std=0.0,
                sigma_deviation=0.0,
                recommended_action="Insufficient baseline data",
                confidence=0.0
            )
        
        # Calculate baseline statistics
        baseline_mean = np.mean(historical_rates)
        baseline_std = np.std(historical_rates)
        
        # Handle zero variance (all rates identical)
        if baseline_std == 0:
            baseline_std = max(0.01, baseline_mean * 0.1)  # 10% of mean
        
        # Calculate sigma deviation
        sigma_deviation = (current_rate - baseline_mean) / baseline_std
        
        # Detect regression
        is_regression = sigma_deviation >= self.MINOR_SIGMA
        
        # Determine severity
        if sigma_deviation >= self.CRITICAL_SIGMA:
            severity = "critical"
            recommended_action = "URGENT: Rollback candidate. Investigate immediately."
            confidence = 0.99
        elif sigma_deviation >= self.MAJOR_SIGMA:
            severity = "major"
            recommended_action = "HIGH: Likely regression. Investigate within 1 hour."
            confidence = 0.95
        elif sigma_deviation >= self.MINOR_SIGMA:
            severity = "minor"
            recommended_action = "MEDIUM: Possible regression. Monitor closely."
            confidence = 0.80
        else:
            severity = "none"
            recommended_action = "No action needed. Rate within normal range."
            confidence = 0.0
        
        logger.info(
            "Regression detection complete",
            is_regression=is_regression,
            severity=severity,
            sigma_deviation=sigma_deviation
        )
        
        return RegressionAlert(
            is_regression=is_regression,
            severity=severity,
            current_rate=current_rate,
            baseline_mean=baseline_mean,
            baseline_std=baseline_std,
            sigma_deviation=sigma_deviation,
            recommended_action=recommended_action,
            confidence=confidence
        )
    
    def detect_release_regression(
        self,
        pre_release_rates: List[float],
        post_release_rates: List[float],
        release_version: str
    ) -> Dict:
        """
        Detect regression after a specific release.
        
        Apple Use Case: Validate OS/app releases
        
        Args:
            pre_release_rates: Crash rates before release
            post_release_rates: Crash rates after release
            release_version: Version identifier
            
        Returns:
            Regression analysis dict
        """
        if not pre_release_rates or not post_release_rates:
            return {
                "release_version": release_version,
                "has_regression": False,
                "reason": "Insufficient data"
            }
        
        pre_mean = np.mean(pre_release_rates)
        post_mean = np.mean(post_release_rates)
        pre_std = np.std(pre_release_rates)
        
        # Handle zero variance
        if pre_std == 0:
            pre_std = max(0.01, pre_mean * 0.1)
        
        # Calculate change
        sigma_change = (post_mean - pre_mean) / pre_std
        relative_change = (
            (post_mean - pre_mean) / pre_mean
            if pre_mean > 0 else 0.0
        )
        
        has_regression = sigma_change >= self.MAJOR_SIGMA
        
        logger.info(
            "Release regression check",
            release=release_version,
            has_regression=has_regression,
            sigma_change=sigma_change
        )
        
        return {
            "release_version": release_version,
            "has_regression": has_regression,
            "pre_release_mean": round(pre_mean, 4),
            "post_release_mean": round(post_mean, 4),
            "sigma_change": round(sigma_change, 2),
            "relative_change_pct": round(relative_change * 100, 2),
            "confidence": min(1.0, sigma_change / self.CRITICAL_SIGMA)
        }
    
    def calculate_baseline_stats(
        self,
        crash_rates: List[float]
    ) -> Dict[str, float]:
        """
        Calculate baseline statistics for monitoring.
        
        Returns:
            Baseline stats dict
        """
        if not crash_rates:
            return {
                "mean": 0.0,
                "std": 0.0,
                "median": 0.0,
                "p95": 0.0,
                "p99": 0.0
            }
        
        return {
            "mean": float(np.mean(crash_rates)),
            "std": float(np.std(crash_rates)),
            "median": float(np.median(crash_rates)),
            "p95": float(np.percentile(crash_rates, 95)),
            "p99": float(np.percentile(crash_rates, 99))
        }
