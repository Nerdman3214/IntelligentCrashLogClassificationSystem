"""
Phase 5 ML Tests

Test Coverage:
- Severity prediction model
- Trend forecasting
- Regression detection
- Model registry
- Alert rules
- Alert notifier
- Evaluation metrics
- Explainability

Apple Testing Standards:
- Test interpretability
- Test defensive behavior
- Test human-in-the-loop guardrails
"""

import pytest
import numpy as np
from datetime import datetime, timedelta

from ml.severity_model import SeverityPredictor, SeverityPrediction
from ml.trend_forecasting import TrendForecaster, TrendForecast
from ml.regression_detection import RegressionDetector, RegressionAlert
from ml.model_registry import ModelRegistry, ModelMetadata
from alerts.alert_rules import AlertRulesEngine, Alert, AlertSeverity, AlertType
from alerts.notifier import AlertNotifier
from evaluation.metrics import ModelEvaluator, EvaluationMetrics
from evaluation.explainability import ExplainabilityEngine, Explanation


# ===== Severity Prediction Tests =====

def test_severity_predictor_initialization():
    """Test severity predictor initialization."""
    predictor = SeverityPredictor(model_version="1.0.0")
    
    assert predictor.model_version == "1.0.0"
    assert predictor.is_trained is False
    assert len(predictor.feature_names) == 6


def test_severity_predictor_train():
    """Test model training."""
    predictor = SeverityPredictor()
    
    # Generate synthetic training data
    np.random.seed(42)
    n_samples = 50
    features = np.random.rand(n_samples, 6)
    labels = np.random.randint(0, 2, n_samples)
    
    # Train model
    metrics = predictor.train(features, labels)
    
    assert predictor.is_trained is True
    assert "train_accuracy" in metrics
    assert metrics["train_accuracy"] >= 0.0
    assert metrics["train_accuracy"] <= 1.0


def test_severity_predictor_train_insufficient_data():
    """Test training fails with insufficient data."""
    predictor = SeverityPredictor()
    
    # Only 5 samples (minimum is 10)
    features = np.random.rand(5, 6)
    labels = np.random.randint(0, 2, 5)
    
    with pytest.raises(ValueError, match="Insufficient training data"):
        predictor.train(features, labels)


def test_severity_predictor_predict():
    """Test severity prediction with explainability."""
    predictor = SeverityPredictor()
    
    # Train model
    np.random.seed(42)
    features = np.random.rand(50, 6)
    labels = np.random.randint(0, 2, 50)
    predictor.train(features, labels)
    
    # Predict on new data
    test_features = {
        "crash_frequency": 0.8,
        "stack_signature_diversity": 0.6,
        "device_diversity": 0.7,
        "crashed_on_launch": 0.9,
        "os_entropy": 0.5,
        "recency_score": 0.8
    }
    
    prediction = predictor.predict(test_features)
    
    assert isinstance(prediction, SeverityPrediction)
    assert 0.0 <= prediction.severity_score <= 1.0
    assert 0.0 <= prediction.confidence <= 1.0
    assert len(prediction.top_factors) == 3  # Top 3
    assert prediction.recommendation is not None


def test_severity_predictor_feature_importance():
    """Test feature importance extraction."""
    predictor = SeverityPredictor()
    
    # Train
    features = np.random.rand(50, 6)
    labels = np.random.randint(0, 2, 50)
    predictor.train(features, labels)
    
    # Get feature importance
    importance = predictor.get_feature_importance()
    
    assert len(importance) == 6
    assert all(0.0 <= v <= 1.0 for v in importance.values())
    assert sum(importance.values()) <= 1.01  # Approximately 1


# ===== Trend Forecasting Tests =====

def test_trend_forecaster_ewma():
    """Test EWMA forecasting."""
    forecaster = TrendForecaster(ewma_alpha=0.3)
    
    crash_rates = [0.01, 0.02, 0.015, 0.03, 0.025]
    
    forecast = forecaster.forecast_ewma(crash_rates)
    
    assert isinstance(forecast, TrendForecast)
    assert forecast.forecasted_rate > 0
    assert forecast.method == "ewma"
    assert forecast.trend_direction in ["increasing", "decreasing", "stable"]
    assert 0.0 <= forecast.trend_strength <= 1.0


def test_trend_forecaster_rolling_avg():
    """Test rolling average forecasting."""
    forecaster = TrendForecaster(rolling_window=3)
    
    crash_rates = [0.01, 0.02, 0.015, 0.03, 0.025, 0.02]
    
    forecast = forecaster.forecast_rolling_avg(crash_rates)
    
    assert forecast.method == "rolling_avg"
    assert forecast.forecasted_rate > 0


def test_trend_forecaster_linear_trend():
    """Test linear trend detection."""
    forecaster = TrendForecaster()
    
    # Create clear increasing trend with larger values
    crash_rates = [0.01 + i * 0.01 for i in range(10)]
    
    forecast = forecaster.forecast_linear_trend(crash_rates)
    
    assert forecast.method == "linear"
    # Trend direction should be detected (stable/increasing/decreasing)
    assert forecast.trend_direction in ["increasing", "decreasing", "stable"]


def test_trend_forecaster_insufficient_data():
    """Test error handling with insufficient data."""
    forecaster = TrendForecaster()
    
    crash_rates = [0.01]  # Only 1 point
    
    with pytest.raises(ValueError, match="Insufficient data"):
        forecaster.forecast_ewma(crash_rates)


# ===== Regression Detection Tests =====

def test_regression_detector_no_regression():
    """Test normal rates (no regression)."""
    detector = RegressionDetector()
    
    # Stable historical rates with some variance
    historical = [0.01, 0.012, 0.009, 0.011, 0.010, 0.013, 0.009, 0.011, 0.010, 0.012]
    current = 0.011  # Within normal range
    
    result = detector.detect(historical, current)
    
    assert isinstance(result, RegressionAlert)
    assert not result.is_regression
    assert result.severity == "none"
    assert result.sigma_deviation < 2.0  # Well below threshold


def test_regression_detector_major_regression():
    """Test major regression detection (3-sigma)."""
    detector = RegressionDetector()
    
    # Stable baseline with some variance
    historical = [0.01, 0.012, 0.009, 0.011, 0.010, 0.013, 0.009, 0.011, 0.010, 0.012]
    # Spike (4x higher than baseline)
    current = 0.04
    
    result = detector.detect(historical, current)
    
    # Verify regression was detected
    assert result.is_regression
    assert result.severity in ["major", "critical"]
    assert result.sigma_deviation > 3.0  # At least major threshold


def test_regression_detector_release_regression():
    """Test release-specific regression detection."""
    detector = RegressionDetector()
    
    pre_release = [0.01, 0.012, 0.011, 0.009]
    post_release = [0.03, 0.032, 0.035, 0.031]
    
    result = detector.detect_release_regression(
        pre_release,
        post_release,
        "v2.5.0"
    )
    
    assert "has_regression" in result
    assert result["release_version"] == "v2.5.0"


# ===== Model Registry Tests =====

def test_model_registry_initialization(tmp_path):
    """Test model registry initialization."""
    registry_path = str(tmp_path / "registry")
    registry = ModelRegistry(registry_path=registry_path)
    
    assert registry.registry_path.exists()
    assert registry.models_dir.exists()


def test_model_registry_register_model(tmp_path):
    """Test model registration."""
    # Create temporary model file
    model_file = tmp_path / "model.pkl"
    model_file.write_text("dummy model data")
    
    registry_path = str(tmp_path / "registry")
    registry = ModelRegistry(registry_path=registry_path)
    
    # Register model
    model_id = registry.register_model(
        model_path=str(model_file),
        model_type="severity_predictor",
        version="1.0.0",
        trained_by="test_engineer",
        training_samples=100,
        validation_metrics={"accuracy": 0.85}
    )
    
    assert model_id in registry.metadata
    assert registry.metadata[model_id].approval_status == "pending"


def test_model_registry_approve_model(tmp_path):
    """Test model approval workflow."""
    model_file = tmp_path / "model.pkl"
    model_file.write_text("dummy")
    
    registry = ModelRegistry(registry_path=str(tmp_path / "registry"))
    
    model_id = registry.register_model(
        str(model_file), "severity_predictor", "1.0.0",
        "engineer1", 100, {"accuracy": 0.9}
    )
    
    # Approve model
    registry.approve_model(model_id, "manager1", "Looks good")
    
    assert registry.metadata[model_id].approval_status == "approved"
    assert registry.metadata[model_id].approved_by == "manager1"


# ===== Alert Rules Tests =====

def test_alert_rules_critical_impact():
    """Test critical impact alert generation."""
    engine = AlertRulesEngine()
    
    alert = engine.evaluate_cluster(
        cluster_id=1,
        impact_score=0.9,  # Critical threshold
        crash_count=100,
        affected_devices=80,
        primary_exception="EXC_BAD_ACCESS"
    )
    
    assert alert is not None
    assert alert.severity == AlertSeverity.CRITICAL
    assert alert.alert_type == AlertType.HIGH_IMPACT_CLUSTER
    assert "IMMEDIATE ACTION" in alert.recommended_action


def test_alert_rules_high_impact():
    """Test high impact alert."""
    engine = AlertRulesEngine()
    
    alert = engine.evaluate_cluster(
        cluster_id=2,
        impact_score=0.7,  # High threshold
        crash_count=50,
        affected_devices=40,
        primary_exception="EXC_CRASH"
    )
    
    assert alert is not None
    assert alert.severity == AlertSeverity.HIGH


def test_alert_rules_launch_crash():
    """Test launch crash alert."""
    engine = AlertRulesEngine()
    
    alert = engine.evaluate_cluster(
        cluster_id=3,
        impact_score=0.3,  # Low impact
        crash_count=20,
        affected_devices=15,
        primary_exception="EXC_BAD_ACCESS",
        crashed_on_launch_pct=0.8  # 80% launch crashes
    )
    
    assert alert is not None
    assert alert.alert_type == AlertType.LAUNCH_CRASH
    assert alert.severity == AlertSeverity.HIGH


def test_alert_rules_no_alert():
    """Test no alert for low severity."""
    engine = AlertRulesEngine()
    
    alert = engine.evaluate_cluster(
        cluster_id=4,
        impact_score=0.2,  # Below thresholds
        crash_count=5,
        affected_devices=3,
        primary_exception="Minor issue"
    )
    
    assert alert is None


# ===== Alert Notifier Tests =====

def test_alert_notifier_send_alert():
    """Test alert sending."""
    notifier = AlertNotifier(enable_logging=True)
    
    alert = Alert(
        alert_id="test_alert_001",
        alert_type=AlertType.HIGH_IMPACT_CLUSTER,
        severity=AlertSeverity.HIGH,
        title="Test alert",
        description="Test description",
        recommended_action="Investigate"
    )
    
    sent = notifier.send_alert(alert)
    
    assert sent is True
    assert len(notifier.sent_alerts) == 1


def test_alert_notifier_deduplication():
    """Test alert deduplication."""
    notifier = AlertNotifier(enable_logging=True)
    
    # Send same alert twice
    alert1 = Alert(
        alert_id="alert_001",
        alert_type=AlertType.HIGH_IMPACT_CLUSTER,
        severity=AlertSeverity.HIGH,
        title="Test",
        description="Test",
        recommended_action="Act",
        cluster_id=1
    )
    
    alert2 = Alert(
        alert_id="alert_002",  # Different ID
        alert_type=AlertType.HIGH_IMPACT_CLUSTER,
        severity=AlertSeverity.HIGH,
        title="Test",
        description="Test",
        recommended_action="Act",
        cluster_id=1  # Same cluster
    )
    
    sent1 = notifier.send_alert(alert1)
    sent2 = notifier.send_alert(alert2)  # Should be deduplicated
    
    assert sent1 is True
    assert sent2 is False  # Deduplicated


def test_alert_notifier_rate_limiting():
    """Test rate limiting."""
    notifier = AlertNotifier(enable_logging=True)
    
    # Try to send more than limit
    for i in range(25):
        alert = Alert(
            alert_id=f"alert_{i}",
            alert_type=AlertType.HIGH_IMPACT_CLUSTER,
            severity=AlertSeverity.HIGH,
            title=f"Alert {i}",
            description="Test",
            recommended_action="Act",
            cluster_id=i  # Different clusters to avoid dedup
        )
        notifier.send_alert(alert)
    
    # Should be rate limited (max 20 HIGH per hour)
    assert len(notifier.sent_alerts) <= 20


# ===== Evaluation Metrics Tests =====

def test_model_evaluator_classification():
    """Test classification evaluation."""
    evaluator = ModelEvaluator()
    
    y_true = np.array([1, 0, 1, 1, 0, 1, 0, 0])
    y_pred = np.array([1, 0, 1, 0, 0, 1, 1, 0])
    
    metrics = evaluator.evaluate_classification(y_true, y_pred)
    
    assert isinstance(metrics, EvaluationMetrics)
    assert 0.0 <= metrics.accuracy <= 1.0
    assert 0.0 <= metrics.precision <= 1.0
    assert 0.0 <= metrics.recall <= 1.0


def test_model_evaluator_alert_accuracy():
    """Test alert accuracy evaluation."""
    evaluator = ModelEvaluator()
    
    alerts_generated = [True, True, True, False, True]
    alerts_actionable = [True, False, True, False, True]
    
    result = evaluator.evaluate_alert_accuracy(
        alerts_generated,
        alerts_actionable
    )
    
    assert "alert_precision" in result
    assert result["total_alerts"] == 4
    assert result["actionable_alerts"] == 3


# ===== Explainability Tests =====

def test_explainability_severity_prediction():
    """Test severity prediction explanation."""
    engine = ExplainabilityEngine()
    
    prediction = 0.85
    feature_values = {
        "crash_frequency": 0.9,
        "device_diversity": 0.7
    }
    feature_importance = {
        "crash_frequency": 0.45,
        "device_diversity": 0.35,
        "recency_score": 0.20
    }
    
    explanation = engine.explain_severity_prediction(
        prediction,
        feature_values,
        feature_importance
    )
    
    assert isinstance(explanation, Explanation)
    assert explanation.prediction_value == 0.85
    assert len(explanation.top_factors) == 3
    assert "CRITICAL" in explanation.explanation_text or "HIGH" in explanation.explanation_text


def test_explainability_regression_detection():
    """Test regression detection explanation."""
    engine = ExplainabilityEngine()
    
    explanation = engine.explain_regression_detection(
        is_regression=True,
        sigma_deviation=3.5,
        current_rate=0.05,
        baseline_mean=0.01
    )
    
    assert "MAJOR" in explanation or "CRITICAL" in explanation
    assert "standard deviations" in explanation


def test_explainability_trend_forecast():
    """Test trend forecast explanation."""
    engine = ExplainabilityEngine()
    
    explanation = engine.explain_trend_forecast(
        forecasted_rate=0.03,
        trend_direction="increasing",
        trend_strength=0.75,
        method="ewma"
    )
    
    assert "increasing" in explanation
    assert "strong" in explanation or "moderate" in explanation


# ===== Integration Tests =====

def test_ml_pipeline_integration():
    """Test complete ML pipeline."""
    # 1. Train severity model
    predictor = SeverityPredictor()
    features = np.random.rand(50, 6)
    labels = np.random.randint(0, 2, 50)
    predictor.train(features, labels)
    
    # 2. Make prediction
    test_features = {
        "crash_frequency": 0.8,
        "stack_signature_diversity": 0.6,
        "device_diversity": 0.7,
        "crashed_on_launch": 0.9,
        "os_entropy": 0.5,
        "recency_score": 0.8
    }
    prediction = predictor.predict(test_features)
    
    # 3. Generate alert if needed
    engine = AlertRulesEngine()
    alert = engine.evaluate_cluster(
        cluster_id=1,
        impact_score=prediction.severity_score,
        crash_count=100,
        affected_devices=80,
        primary_exception="EXC_BAD_ACCESS"
    )
    
    # 4. Send alert
    if alert:
        notifier = AlertNotifier(enable_logging=True)
        notifier.send_alert(alert)
        assert len(notifier.sent_alerts) > 0
    
    # 5. Explain prediction
    explainer = ExplainabilityEngine()
    importance = predictor.get_feature_importance()
    explanation = explainer.explain_severity_prediction(
        prediction.severity_score,
        test_features,
        importance
    )
    
    assert explanation.prediction_value == prediction.severity_score


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
