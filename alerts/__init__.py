"""
Alerts Module - Intelligent Alert Rules and Notifications

Apple Alerting Philosophy:
- Actionable alerts only (no spam)
- Clear recommended actions
- Deduplication
- Rate limiting
"""

from alerts.alert_rules import AlertRulesEngine, Alert
from alerts.notifier import AlertNotifier

__all__ = [
    "AlertRulesEngine",
    "Alert",
    "AlertNotifier",
]
