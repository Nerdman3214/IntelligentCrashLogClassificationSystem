"""
Explainability Engine - Make ML Predictions Interpretable

Apple ML Philosophy:
- Every prediction must be explainable
- Show top contributing factors
- Human-understandable reasoning
- Build trust in ML systems

Output Format:
{
  "prediction": 0.85,
  "top_factors": [
    {"feature": "crash_frequency", "importance": 0.42},
    {"feature": "device_diversity", "importance": 0.31}
  ],
  "explanation": "High severity due to frequent crashes..."
}
"""

from typing import Dict, List, Tuple
import numpy as np
from dataclasses import dataclass
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class Explanation:
    """
    Prediction explanation.
    
    Apple Standard: Clear, actionable explanations.
    """
    prediction_value: float
    top_factors: List[Tuple[str, float]]  # [(feature, importance), ...]
    explanation_text: str
    confidence: float
    
    def to_dict(self) -> Dict:
        """Convert to API-friendly format."""
        return {
            "prediction_value": round(self.prediction_value, 3),
            "top_factors": [
                {"feature": name, "importance": round(imp, 3)}
                for name, imp in self.top_factors
            ],
            "explanation": self.explanation_text,
            "confidence": round(self.confidence, 3)
        }


class ExplainabilityEngine:
    """
    Generate human-readable explanations for ML predictions.
    
    Apple Design:
    - Feature importance ranking
    - Plain English explanations
    - Actionable insights
    """
    
    # Feature descriptions (human-readable)
    FEATURE_DESCRIPTIONS = {
        "crash_frequency": "how often this crash occurs",
        "stack_signature_diversity": "variety of stack traces",
        "device_diversity": "number of different devices affected",
        "crashed_on_launch": "crashes during app startup",
        "os_entropy": "distribution across OS versions",
        "recency_score": "how recent the crashes are"
    }
    
    def __init__(self):
        """Initialize explainability engine."""
        logger.info("ExplainabilityEngine initialized")
    
    def explain_severity_prediction(
        self,
        prediction: float,
        feature_values: Dict[str, float],
        feature_importance: Dict[str, float],
        top_n: int = 3
    ) -> Explanation:
        """
        Explain severity prediction.
        
        Args:
            prediction: Predicted severity score
            feature_values: Actual feature values
            feature_importance: Global feature importance from model
            top_n: Number of top factors to include
            
        Returns:
            Explanation with top factors and text
        """
        # Get top factors by importance
        sorted_factors = sorted(
            feature_importance.items(),
            key=lambda x: x[1],
            reverse=True
        )[:top_n]
        
        # Generate explanation text
        explanation_text = self._generate_severity_explanation(
            prediction,
            sorted_factors,
            feature_values
        )
        
        # Calculate confidence based on top factor dominance
        top_importance = sorted_factors[0][1] if sorted_factors else 0.0
        confidence = min(1.0, top_importance * 2)  # Scale to 0-1
        
        return Explanation(
            prediction_value=prediction,
            top_factors=sorted_factors,
            explanation_text=explanation_text,
            confidence=confidence
        )
    
    def explain_regression_detection(
        self,
        is_regression: bool,
        sigma_deviation: float,
        current_rate: float,
        baseline_mean: float
    ) -> str:
        """
        Explain regression detection result.
        
        Args:
            is_regression: Whether regression detected
            sigma_deviation: Number of standard deviations
            current_rate: Current crash rate
            baseline_mean: Baseline crash rate
            
        Returns:
            Human-readable explanation
        """
        if not is_regression:
            return (
                f"No regression detected. Current crash rate ({current_rate:.4f}) "
                f"is within normal range of baseline ({baseline_mean:.4f})."
            )
        
        relative_increase = (
            (current_rate - baseline_mean) / baseline_mean * 100
            if baseline_mean > 0 else 0
        )
        
        if sigma_deviation >= 5.0:
            severity = "CRITICAL"
            interpretation = "extremely rare event (99.9999% confidence)"
        elif sigma_deviation >= 3.0:
            severity = "MAJOR"
            interpretation = "statistically significant (99.7% confidence)"
        else:
            severity = "MINOR"
            interpretation = "noticeable deviation (95% confidence)"
        
        explanation = (
            f"{severity} regression detected: Current crash rate "
            f"({current_rate:.4f}) is {sigma_deviation:.1f} standard deviations "
            f"above baseline ({baseline_mean:.4f}). This represents a "
            f"{relative_increase:.1f}% increase and is a {interpretation}. "
            f"Investigation recommended."
        )
        
        return explanation
    
    def explain_trend_forecast(
        self,
        forecasted_rate: float,
        trend_direction: str,
        trend_strength: float,
        method: str
    ) -> str:
        """
        Explain trend forecast.
        
        Args:
            forecasted_rate: Predicted future rate
            trend_direction: "increasing", "decreasing", "stable"
            trend_strength: Strength (0-1)
            method: Forecasting method used
            
        Returns:
            Human-readable explanation
        """
        method_desc = {
            "ewma": "exponential smoothing",
            "rolling_avg": "rolling average",
            "linear": "linear regression"
        }.get(method, method)
        
        if trend_direction == "stable":
            return (
                f"Forecast: {forecasted_rate:.4f} crashes. "
                f"Trend is stable with no significant change expected. "
                f"Method: {method_desc}."
            )
        
        strength_desc = (
            "strong" if trend_strength >= 0.7
            else "moderate" if trend_strength >= 0.4
            else "weak"
        )
        
        action = {
            "increasing": "Monitor closely and investigate if continues.",
            "decreasing": "Positive trend, but continue monitoring."
        }.get(trend_direction, "Monitor.")
        
        explanation = (
            f"Forecast: {forecasted_rate:.4f} crashes. "
            f"Detected {strength_desc} {trend_direction} trend "
            f"(strength: {trend_strength:.2f}). "
            f"{action} Method: {method_desc}."
        )
        
        return explanation
    
    def explain_alert(self, alert_data: Dict) -> str:
        """
        Generate human-readable alert explanation.
        
        Args:
            alert_data: Alert information dict
            
        Returns:
            Explanation text
        """
        alert_type = alert_data.get("alert_type", "unknown")
        severity = alert_data.get("severity", "medium")
        
        if alert_type == "high_impact_cluster":
            impact_score = alert_data.get("impact_score", 0)
            crash_count = alert_data.get("crash_count", 0)
            devices = alert_data.get("affected_devices", 0)
            
            return (
                f"High-impact crash cluster detected with severity score "
                f"{impact_score:.2f}. Affecting {devices} devices across "
                f"{crash_count} crashes. This requires immediate attention "
                f"due to widespread impact."
            )
        
        elif alert_type == "crash_regression":
            sigma = alert_data.get("sigma_deviation", 0)
            
            return (
                f"Crash regression detected: crash rate increased by "
                f"{sigma:.1f} standard deviations above baseline. "
                f"This is statistically significant and may indicate a "
                f"problem with recent changes."
            )
        
        else:
            return (
                f"{severity.upper()} alert triggered for {alert_type}. "
                f"Review recommended actions and investigate as needed."
            )
    
    def _generate_severity_explanation(
        self,
        prediction: float,
        top_factors: List[Tuple[str, float]],
        feature_values: Dict[str, float]
    ) -> str:
        """
        Generate natural language explanation for severity.
        
        Args:
            prediction: Severity score
            top_factors: Top contributing factors
            feature_values: Actual feature values
            
        Returns:
            Explanation text
        """
        # Severity level
        if prediction >= 0.8:
            severity_desc = "CRITICAL severity"
        elif prediction >= 0.6:
            severity_desc = "HIGH severity"
        elif prediction >= 0.4:
            severity_desc = "MEDIUM severity"
        else:
            severity_desc = "LOW severity"
        
        # Build factor list
        factor_descriptions = []
        for feature_name, importance in top_factors:
            desc = self.FEATURE_DESCRIPTIONS.get(
                feature_name,
                feature_name.replace("_", " ")
            )
            value = feature_values.get(feature_name, 0)
            
            factor_descriptions.append(
                f"{desc} (value: {value:.2f}, importance: {importance:.2f})"
            )
        
        explanation = (
            f"Predicted {severity_desc} with score {prediction:.2f}. "
            f"Top contributing factors: "
            f"{'; '.join(factor_descriptions)}. "
            f"This prediction is based on interpretable machine learning "
            f"using gradient boosting."
        )
        
        return explanation
    
    def generate_feature_summary(
        self,
        feature_importance: Dict[str, float]
    ) -> List[Dict[str, str]]:
        """
        Generate summary of all features with descriptions.
        
        Args:
            feature_importance: Feature importance dict
            
        Returns:
            List of feature summaries
        """
        summaries = []
        
        for feature, importance in sorted(
            feature_importance.items(),
            key=lambda x: x[1],
            reverse=True
        ):
            desc = self.FEATURE_DESCRIPTIONS.get(
                feature,
                feature.replace("_", " ")
            )
            
            summaries.append({
                "feature": feature,
                "description": desc,
                "importance": round(importance, 3)
            })
        
        return summaries
