"""
Alert Notifier - Smart Alert Delivery

Apple Anti-Spam Standards:
- Deduplication (don't repeat same alerts)
- Rate limiting (max N alerts per hour)
- Priority routing
- Alert grouping

Delivery Channels:
- Log (for demo)
- Email (production)
- Slack (production)
- PagerDuty (critical only)
"""

from typing import Dict, List, Optional, Set
from datetime import datetime, timedelta
from collections import defaultdict
import structlog

from alerts.alert_rules import Alert, AlertSeverity

logger = structlog.get_logger(__name__)


class AlertNotifier:
    """
    Smart alert delivery with deduplication and rate limiting.
    
    Apple Pattern:
    - No spam (engineers hate alert fatigue)
    - Deduplication by content
    - Rate limits per severity
    - Priority routing
    """
    
    # Rate limits (alerts per hour)
    MAX_CRITICAL_PER_HOUR = 10
    MAX_HIGH_PER_HOUR = 20
    MAX_MEDIUM_PER_HOUR = 50
    MAX_LOW_PER_HOUR = 100
    
    # Deduplication window (minutes)
    DEDUP_WINDOW_MINUTES = 30
    
    def __init__(
        self,
        enable_logging: bool = True,
        enable_email: bool = False,
        enable_slack: bool = False,
        enable_pagerduty: bool = False
    ):
        """
        Initialize alert notifier.
        
        Args:
            enable_logging: Log alerts
            enable_email: Send emails
            enable_slack: Post to Slack
            enable_pagerduty: Page on-call (critical only)
        """
        self.enable_logging = enable_logging
        self.enable_email = enable_email
        self.enable_slack = enable_slack
        self.enable_pagerduty = enable_pagerduty
        
        # Tracking
        self.sent_alerts: List[Alert] = []
        self.dedupe_keys: Set[str] = set()
        self.hourly_counts: Dict[AlertSeverity, List[datetime]] = defaultdict(list)
        
        logger.info(
            "AlertNotifier initialized",
            logging=enable_logging,
            email=enable_email,
            slack=enable_slack,
            pagerduty=enable_pagerduty
        )
    
    def send_alert(self, alert: Alert) -> bool:
        """
        Send alert with deduplication and rate limiting.
        
        Defensive:
        - Deduplicates by content
        - Enforces rate limits
        - Logs all attempts
        
        Args:
            alert: Alert to send
            
        Returns:
            True if sent, False if deduplicated/rate-limited
        """
        # Check deduplication
        dedupe_key = self._generate_dedupe_key(alert)
        
        if self._is_duplicate(dedupe_key):
            logger.info(
                "Alert deduplicated",
                alert_id=alert.alert_id,
                alert_type=alert.alert_type.value
            )
            return False
        
        # Check rate limits
        if self._is_rate_limited(alert.severity):
            logger.warning(
                "Alert rate limited",
                alert_id=alert.alert_id,
                severity=alert.severity.value
            )
            return False
        
        # Send alert through channels
        self._send_to_channels(alert)
        
        # Track
        self.sent_alerts.append(alert)
        self.dedupe_keys.add(dedupe_key)
        self.hourly_counts[alert.severity].append(datetime.now())
        
        logger.info(
            "Alert sent",
            alert_id=alert.alert_id,
            alert_type=alert.alert_type.value,
            severity=alert.severity.value
        )
        
        return True
    
    def _generate_dedupe_key(self, alert: Alert) -> str:
        """
        Generate deduplication key.
        
        Key components:
        - Alert type
        - Cluster ID (if applicable)
        - Severity
        """
        key_parts = [
            alert.alert_type.value,
            str(alert.cluster_id) if alert.cluster_id else "global",
            alert.severity.value
        ]
        
        return ":".join(key_parts)
    
    def _is_duplicate(self, dedupe_key: str) -> bool:
        """
        Check if alert is duplicate within dedup window.
        
        Args:
            dedupe_key: Deduplication key
            
        Returns:
            True if duplicate
        """
        # In production, would check timestamp-based cache
        # For now, simple set membership
        return dedupe_key in self.dedupe_keys
    
    def _is_rate_limited(self, severity: AlertSeverity) -> bool:
        """
        Check if alert exceeds rate limit.
        
        Args:
            severity: Alert severity
            
        Returns:
            True if rate limited
        """
        # Get rate limit for severity
        if severity == AlertSeverity.CRITICAL:
            max_per_hour = self.MAX_CRITICAL_PER_HOUR
        elif severity == AlertSeverity.HIGH:
            max_per_hour = self.MAX_HIGH_PER_HOUR
        elif severity == AlertSeverity.MEDIUM:
            max_per_hour = self.MAX_MEDIUM_PER_HOUR
        else:
            max_per_hour = self.MAX_LOW_PER_HOUR
        
        # Count alerts in last hour
        cutoff = datetime.now() - timedelta(hours=1)
        recent_count = sum(
            1 for ts in self.hourly_counts[severity]
            if ts >= cutoff
        )
        
        return recent_count >= max_per_hour
    
    def _send_to_channels(self, alert: Alert) -> None:
        """
        Send alert to configured channels.
        
        Routing:
        - CRITICAL → All channels (including PagerDuty)
        - HIGH → Log, Email, Slack
        - MEDIUM → Log, Slack
        - LOW → Log only
        """
        # Always log
        if self.enable_logging:
            self._log_alert(alert)
        
        # Email for HIGH and above
        if self.enable_email and alert.severity.value in ["critical", "high"]:
            self._send_email(alert)
        
        # Slack for MEDIUM and above
        if self.enable_slack and alert.severity.value in ["critical", "high", "medium"]:
            self._send_slack(alert)
        
        # PagerDuty for CRITICAL only
        if self.enable_pagerduty and alert.severity == AlertSeverity.CRITICAL:
            self._send_pagerduty(alert)
    
    def _log_alert(self, alert: Alert) -> None:
        """Log alert (always enabled for demo)."""
        logger_method = {
            AlertSeverity.CRITICAL: logger.critical,
            AlertSeverity.HIGH: logger.error,
            AlertSeverity.MEDIUM: logger.warning,
            AlertSeverity.LOW: logger.info
        }.get(alert.severity, logger.info)
        
        logger_method(
            alert.title,
            alert_id=alert.alert_id,
            alert_type=alert.alert_type.value,
            description=alert.description,
            recommended_action=alert.recommended_action,
            cluster_id=alert.cluster_id,
            impact_score=alert.impact_score
        )
    
    def _send_email(self, alert: Alert) -> None:
        """
        Send email notification.
        
        Production: Use SendGrid, SES, etc.
        Demo: Just log
        """
        logger.info(
            "EMAIL sent",
            alert_id=alert.alert_id,
            to="oncall@example.com",
            subject=alert.title
        )
    
    def _send_slack(self, alert: Alert) -> None:
        """
        Post to Slack channel.
        
        Production: Use Slack API
        Demo: Just log
        """
        logger.info(
            "SLACK posted",
            alert_id=alert.alert_id,
            channel="#crash-alerts",
            message=alert.title
        )
    
    def _send_pagerduty(self, alert: Alert) -> None:
        """
        Trigger PagerDuty incident.
        
        Production: Use PagerDuty API
        Demo: Just log
        """
        logger.critical(
            "PAGERDUTY triggered",
            alert_id=alert.alert_id,
            incident_key=alert.alert_id,
            description=alert.title
        )
    
    def get_alert_stats(self) -> Dict:
        """
        Get alerting statistics.
        
        Returns:
            Alert stats dict
        """
        # Count by severity
        severity_counts = defaultdict(int)
        for alert in self.sent_alerts:
            severity_counts[alert.severity.value] += 1
        
        # Recent alerts (last hour)
        cutoff = datetime.now() - timedelta(hours=1)
        recent_count = sum(
            1 for alert in self.sent_alerts
            if datetime.fromisoformat(alert.created_at) >= cutoff
        )
        
        return {
            "total_alerts_sent": len(self.sent_alerts),
            "alerts_by_severity": dict(severity_counts),
            "alerts_last_hour": recent_count,
            "unique_alerts": len(self.dedupe_keys)
        }
    
    def clear_old_alerts(self, hours: int = 24) -> int:
        """
        Clear alerts older than N hours.
        
        Args:
            hours: Hours to keep
            
        Returns:
            Number of alerts cleared
        """
        cutoff = datetime.now() - timedelta(hours=hours)
        
        original_count = len(self.sent_alerts)
        
        self.sent_alerts = [
            alert for alert in self.sent_alerts
            if datetime.fromisoformat(alert.created_at) >= cutoff
        ]
        
        cleared = original_count - len(self.sent_alerts)
        
        # Clean up hourly counts
        for severity in self.hourly_counts:
            self.hourly_counts[severity] = [
                ts for ts in self.hourly_counts[severity]
                if ts >= cutoff
            ]
        
        logger.info(f"Cleared {cleared} old alerts")
        
        return cleared
