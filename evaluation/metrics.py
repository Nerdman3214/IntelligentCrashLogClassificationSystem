"""
Model Evaluation Metrics

Apple ML Standards:
- Precision / Recall
- Alert accuracy
- False positive rate
- Continuous monitoring

Metrics Tracked:
1. Severity Prediction Accuracy
2. Alert Precision (actionable / total)
3. False Positive Rate
4. Regression Detection Accuracy
"""

from typing import Dict, List, Tuple
import numpy as np
from dataclasses import dataclass
from datetime import datetime
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class EvaluationMetrics:
    """
    Model evaluation results.
    
    Apple Pattern: Comprehensive metrics tracking.
    """
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    false_positive_rate: float
    false_negative_rate: float
    confusion_matrix: Dict[str, int]
    evaluated_at: str
    sample_count: int
    
    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "accuracy": round(self.accuracy, 4),
            "precision": round(self.precision, 4),
            "recall": round(self.recall, 4),
            "f1_score": round(self.f1_score, 4),
            "false_positive_rate": round(self.false_positive_rate, 4),
            "false_negative_rate": round(self.false_negative_rate, 4),
            "confusion_matrix": self.confusion_matrix,
            "evaluated_at": self.evaluated_at,
            "sample_count": self.sample_count
        }


class ModelEvaluator:
    """
    Evaluate ML model performance.
    
    Apple Design:
    - Standard classification metrics
    - Continuous evaluation
    - Track over time
    """
    
    def __init__(self):
        """Initialize model evaluator."""
        self.evaluation_history: List[EvaluationMetrics] = []
        
        logger.info("ModelEvaluator initialized")
    
    def evaluate_classification(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray
    ) -> EvaluationMetrics:
        """
        Evaluate binary classification model.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            
        Returns:
            EvaluationMetrics
        """
        # Calculate confusion matrix
        tp = np.sum((y_true == 1) & (y_pred == 1))
        tn = np.sum((y_true == 0) & (y_pred == 0))
        fp = np.sum((y_true == 0) & (y_pred == 1))
        fn = np.sum((y_true == 1) & (y_pred == 0))
        
        # Calculate metrics
        accuracy = (tp + tn) / len(y_true) if len(y_true) > 0 else 0.0
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        
        f1_score = (
            2 * (precision * recall) / (precision + recall)
            if (precision + recall) > 0 else 0.0
        )
        
        false_positive_rate = fp / (fp + tn) if (fp + tn) > 0 else 0.0
        false_negative_rate = fn / (fn + tp) if (fn + tp) > 0 else 0.0
        
        metrics = EvaluationMetrics(
            accuracy=accuracy,
            precision=precision,
            recall=recall,
            f1_score=f1_score,
            false_positive_rate=false_positive_rate,
            false_negative_rate=false_negative_rate,
            confusion_matrix={
                "true_positives": int(tp),
                "true_negatives": int(tn),
                "false_positives": int(fp),
                "false_negatives": int(fn)
            },
            evaluated_at=datetime.now().isoformat(),
            sample_count=len(y_true)
        )
        
        self.evaluation_history.append(metrics)
        
        logger.info(
            "Model evaluated",
            accuracy=accuracy,
            precision=precision,
            recall=recall,
            f1_score=f1_score
        )
        
        return metrics
    
    def evaluate_alert_accuracy(
        self,
        alerts_generated: List[bool],
        alerts_actionable: List[bool]
    ) -> Dict[str, float]:
        """
        Evaluate alert system accuracy.
        
        Metric: What % of generated alerts were actually actionable?
        
        Args:
            alerts_generated: List of alert triggers
            alerts_actionable: List of whether alert was actionable
            
        Returns:
            Alert accuracy metrics
        """
        if not alerts_generated:
            return {
                "alert_precision": 0.0,
                "total_alerts": 0,
                "actionable_alerts": 0
            }
        
        total_alerts = sum(alerts_generated)
        actionable_count = sum(
            actionable for gen, actionable in zip(alerts_generated, alerts_actionable)
            if gen
        )
        
        alert_precision = (
            actionable_count / total_alerts
            if total_alerts > 0 else 0.0
        )
        
        logger.info(
            "Alert accuracy evaluated",
            alert_precision=alert_precision,
            total_alerts=total_alerts,
            actionable_alerts=actionable_count
        )
        
        return {
            "alert_precision": round(alert_precision, 4),
            "total_alerts": total_alerts,
            "actionable_alerts": actionable_count,
            "spam_rate": round(1 - alert_precision, 4)
        }
    
    def evaluate_regression_detection(
        self,
        true_regressions: List[bool],
        detected_regressions: List[bool]
    ) -> Dict[str, float]:
        """
        Evaluate regression detection accuracy.
        
        Args:
            true_regressions: Ground truth (was there a regression?)
            detected_regressions: What detector flagged
            
        Returns:
            Regression detection metrics
        """
        y_true = np.array(true_regressions, dtype=int)
        y_pred = np.array(detected_regressions, dtype=int)
        
        # Use classification evaluation
        metrics = self.evaluate_classification(y_true, y_pred)
        
        logger.info(
            "Regression detection evaluated",
            accuracy=metrics.accuracy,
            false_positive_rate=metrics.false_positive_rate
        )
        
        return {
            "accuracy": round(metrics.accuracy, 4),
            "precision": round(metrics.precision, 4),
            "recall": round(metrics.recall, 4),
            "false_positive_rate": round(metrics.false_positive_rate, 4),
            "false_negative_rate": round(metrics.false_negative_rate, 4)
        }
    
    def get_latest_metrics(self) -> EvaluationMetrics:
        """Get most recent evaluation metrics."""
        if not self.evaluation_history:
            raise ValueError("No evaluation history available")
        
        return self.evaluation_history[-1]
    
    def get_metrics_trend(self, metric_name: str) -> List[float]:
        """
        Get trend for specific metric over time.
        
        Args:
            metric_name: Name of metric (e.g., "accuracy", "precision")
            
        Returns:
            List of metric values over time
        """
        return [
            getattr(m, metric_name)
            for m in self.evaluation_history
        ]
    
    def check_model_degradation(
        self,
        metric_name: str = "accuracy",
        threshold: float = 0.05
    ) -> Tuple[bool, Dict]:
        """
        Check if model performance has degraded.
        
        Apple Monitoring: Detect model drift.
        
        Args:
            metric_name: Metric to check
            threshold: Acceptable degradation (e.g., 5%)
            
        Returns:
            (is_degraded, details)
        """
        if len(self.evaluation_history) < 2:
            return False, {"reason": "Insufficient history"}
        
        latest = getattr(self.evaluation_history[-1], metric_name)
        baseline = getattr(self.evaluation_history[0], metric_name)
        
        degradation = baseline - latest
        is_degraded = degradation > threshold
        
        if is_degraded:
            logger.warning(
                "Model degradation detected",
                metric=metric_name,
                baseline=baseline,
                current=latest,
                degradation=degradation
            )
        
        return is_degraded, {
            "metric": metric_name,
            "baseline_value": round(baseline, 4),
            "current_value": round(latest, 4),
            "degradation": round(degradation, 4),
            "threshold": threshold
        }
