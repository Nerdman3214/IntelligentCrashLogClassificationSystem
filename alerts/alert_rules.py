"""
Alert Rules Engine - Intelligent, Actionable Alerts

Apple Alerting Standards:
- Only alert on actionable issues
- Include recommended actions
- Avoid alert fatigue
- Human-in-the-loop

Alert Triggers:
1. Impact score crosses threshold
2. Regression detected
3. Critical crash on launch
4. Trending issues
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import structlog

logger = structlog.get_logger(__name__)


class AlertSeverity(Enum):
    """Alert severity levels."""
    CRITICAL = "critical"  # Immediate action required
    HIGH = "high"          # Action within 1 hour
    MEDIUM = "medium"      # Action within 24 hours
    LOW = "low"            # Monitor only


class AlertType(Enum):
    """Types of alerts."""
    CRASH_REGRESSION = "crash_regression"
    HIGH_IMPACT_CLUSTER = "high_impact_cluster"
    LAUNCH_CRASH = "launch_crash"
    TRENDING_ISSUE = "trending_issue"
    ANOMALY_DETECTED = "anomaly_detected"


@dataclass
class Alert:
    """
    Alert with actionable information.
    
    Apple Pattern: Every alert must have a recommended action.
    """
    alert_id: str
    alert_type: AlertType
    severity: AlertSeverity
    title: str
    description: str
    recommended_action: str
    cluster_id: Optional[int] = None
    impact_score: Optional[float] = None
    crash_count: Optional[int] = None
    affected_devices: Optional[int] = None
    metadata: Optional[Dict] = None
    created_at: Optional[str] = None
    
    def __post_init__(self):
        """Set created_at if not provided."""
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self) -> Dict:
        """Convert to API-friendly format."""
        return {
            "alert_id": self.alert_id,
            "alert_type": self.alert_type.value,
            "severity": self.severity.value,
            "title": self.title,
            "description": self.description,
            "recommended_action": self.recommended_action,
            "cluster_id": self.cluster_id,
            "impact_score": self.impact_score,
            "crash_count": self.crash_count,
            "affected_devices": self.affected_devices,
            "metadata": self.metadata or {},
            "created_at": self.created_at
        }


class AlertRulesEngine:
    """
    Rule-based alert generation.
    
    Apple Design:
    - Clear rules
    - Actionable alerts only
    - No false alarms
    """
    
    # Alert thresholds
    CRITICAL_IMPACT_THRESHOLD = 0.8
    HIGH_IMPACT_THRESHOLD = 0.6
    LAUNCH_CRASH_THRESHOLD = 0.5  # % of crashes on launch
    
    def __init__(self):
        """Initialize alert rules engine."""
        self.alert_history: List[Alert] = []
        
        logger.info("AlertRulesEngine initialized")
    
    def evaluate_cluster(
        self,
        cluster_id: int,
        impact_score: float,
        crash_count: int,
        affected_devices: int,
        primary_exception: str,
        crashed_on_launch_pct: float = 0.0
    ) -> Optional[Alert]:
        """
        Evaluate cluster and generate alert if needed.
        
        Rules:
        1. Impact >= 0.8 → CRITICAL alert
        2. Impact >= 0.6 → HIGH alert
        3. Launch crashes >= 50% → HIGH alert
        
        Args:
            cluster_id: Cluster ID
            impact_score: Impact score (0-1)
            crash_count: Number of crashes
            affected_devices: Number of devices
            primary_exception: Primary exception type
            crashed_on_launch_pct: % of crashes on launch
            
        Returns:
            Alert if triggered, None otherwise
        """
        # Rule 1: Critical impact
        if impact_score >= self.CRITICAL_IMPACT_THRESHOLD:
            alert_id = f"impact_{cluster_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            return Alert(
                alert_id=alert_id,
                alert_type=AlertType.HIGH_IMPACT_CLUSTER,
                severity=AlertSeverity.CRITICAL,
                title=f"CRITICAL: High-impact crash cluster #{cluster_id}",
                description=(
                    f"Cluster #{cluster_id} has critical impact score "
                    f"{impact_score:.2f}, affecting {affected_devices} "
                    f"devices with {crash_count} crashes. "
                    f"Primary exception: {primary_exception}."
                ),
                recommended_action=(
                    "IMMEDIATE ACTION REQUIRED: "
                    "1. Investigate root cause immediately. "
                    "2. Consider rollback if recent release. "
                    "3. Notify on-call engineer."
                ),
                cluster_id=cluster_id,
                impact_score=impact_score,
                crash_count=crash_count,
                affected_devices=affected_devices,
                metadata={
                    "primary_exception": primary_exception,
                    "launch_crash_pct": crashed_on_launch_pct
                }
            )
        
        # Rule 2: High impact
        elif impact_score >= self.HIGH_IMPACT_THRESHOLD:
            alert_id = f"impact_{cluster_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            return Alert(
                alert_id=alert_id,
                alert_type=AlertType.HIGH_IMPACT_CLUSTER,
                severity=AlertSeverity.HIGH,
                title=f"HIGH: Significant crash cluster #{cluster_id}",
                description=(
                    f"Cluster #{cluster_id} has high impact score "
                    f"{impact_score:.2f}, affecting {affected_devices} "
                    f"devices. Primary exception: {primary_exception}."
                ),
                recommended_action=(
                    "Investigate within 1 hour. "
                    "Check if related to recent changes. "
                    "Review crash logs and stack traces."
                ),
                cluster_id=cluster_id,
                impact_score=impact_score,
                crash_count=crash_count,
                affected_devices=affected_devices,
                metadata={"primary_exception": primary_exception}
            )
        
        # Rule 3: Launch crashes
        elif crashed_on_launch_pct >= self.LAUNCH_CRASH_THRESHOLD:
            alert_id = f"launch_{cluster_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            return Alert(
                alert_id=alert_id,
                alert_type=AlertType.LAUNCH_CRASH,
                severity=AlertSeverity.HIGH,
                title=f"HIGH: Launch crash cluster #{cluster_id}",
                description=(
                    f"Cluster #{cluster_id} has {crashed_on_launch_pct:.1f}% "
                    f"crashes on launch, affecting {affected_devices} devices."
                ),
                recommended_action=(
                    "URGENT: Launch crashes impact user experience severely. "
                    "Investigate initialization code and dependencies."
                ),
                cluster_id=cluster_id,
                impact_score=impact_score,
                crash_count=crash_count,
                affected_devices=affected_devices,
                metadata={
                    "crashed_on_launch_pct": crashed_on_launch_pct,
                    "primary_exception": primary_exception
                }
            )
        
        # No alert triggered
        return None
    
    def evaluate_regression(
        self,
        regression_result: Dict,
        release_version: Optional[str] = None
    ) -> Optional[Alert]:
        """
        Generate alert for detected regression.
        
        Args:
            regression_result: Result from RegressionDetector
            release_version: Optional release version
            
        Returns:
            Alert if regression detected
        """
        if not regression_result.get("is_regression", False):
            return None
        
        severity_str = regression_result.get("severity", "minor")
        
        # Map severity
        if severity_str == "critical":
            severity = AlertSeverity.CRITICAL
        elif severity_str == "major":
            severity = AlertSeverity.HIGH
        else:
            severity = AlertSeverity.MEDIUM
        
        sigma = regression_result.get("sigma_deviation", 0)
        current_rate = regression_result.get("current_rate", 0)
        baseline_mean = regression_result.get("baseline_mean", 0)
        
        alert_id = f"regression_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        version_info = f" (Release: {release_version})" if release_version else ""
        
        return Alert(
            alert_id=alert_id,
            alert_type=AlertType.CRASH_REGRESSION,
            severity=severity,
            title=f"{severity.value.upper()}: Crash regression detected{version_info}",
            description=(
                f"Crash rate spike detected: current rate {current_rate:.4f} "
                f"is {sigma:.1f} standard deviations above baseline "
                f"({baseline_mean:.4f}). This is statistically significant."
            ),
            recommended_action=regression_result.get(
                "recommended_action",
                "Investigate recent changes"
            ),
            metadata={
                "sigma_deviation": sigma,
                "current_rate": current_rate,
                "baseline_mean": baseline_mean,
                "release_version": release_version
            }
        )
    
    def evaluate_trend(
        self,
        trend_result: Dict,
        cluster_id: Optional[int] = None
    ) -> Optional[Alert]:
        """
        Generate alert for concerning trends.
        
        Args:
            trend_result: Result from TrendForecaster
            cluster_id: Optional cluster ID
            
        Returns:
            Alert if trend is concerning
        """
        trend_direction = trend_result.get("trend_direction", "stable")
        trend_strength = trend_result.get("trend_strength", 0.0)
        
        # Only alert on strong increasing trends
        if trend_direction != "increasing" or trend_strength < 0.5:
            return None
        
        forecasted_rate = trend_result.get("forecasted_rate", 0)
        
        alert_id = f"trend_{cluster_id or 'global'}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        severity = (
            AlertSeverity.HIGH if trend_strength >= 0.8
            else AlertSeverity.MEDIUM
        )
        
        return Alert(
            alert_id=alert_id,
            alert_type=AlertType.TRENDING_ISSUE,
            severity=severity,
            title=f"Trending issue detected (strength: {trend_strength:.2f})",
            description=(
                f"Crash rate is trending upward with strength "
                f"{trend_strength:.2f}. Forecasted rate: {forecasted_rate:.4f}."
            ),
            recommended_action=(
                "Monitor closely. If trend continues, investigate root cause. "
                "Check for gradual memory leaks or cumulative issues."
            ),
            cluster_id=cluster_id,
            metadata={
                "trend_direction": trend_direction,
                "trend_strength": trend_strength,
                "forecasted_rate": forecasted_rate
            }
        )
    
    def get_recent_alerts(
        self,
        hours: int = 24,
        severity: Optional[AlertSeverity] = None
    ) -> List[Alert]:
        """
        Get recent alerts with optional severity filter.
        
        Args:
            hours: Hours to look back
            severity: Optional severity filter
            
        Returns:
            List of recent alerts
        """
        from datetime import timedelta
        
        cutoff = datetime.now() - timedelta(hours=hours)
        
        recent = [
            alert for alert in self.alert_history
            if datetime.fromisoformat(alert.created_at) >= cutoff
        ]
        
        if severity:
            recent = [a for a in recent if a.severity == severity]
        
        return recent
