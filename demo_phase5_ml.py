"""
Phase 5 Integration Demo

Demonstrates the complete ML-assisted triage pipeline:
1. Train severity model
2. Register model with approval
3. Predict severity on new crashes
4. Forecast trends
5. Detect regressions
6. Generate and send alerts
7. Explain predictions

Apple-grade defensive ML in action!
"""

import numpy as np
from datetime import datetime

from ml.severity_model import SeverityPredictor
from ml.trend_forecasting import TrendForecaster
from ml.regression_detection import RegressionDetector
from ml.model_registry import ModelRegistry
from alerts.alert_rules import AlertRulesEngine
from alerts.notifier import AlertNotifier
from evaluation.metrics import ModelEvaluator
from evaluation.explainability import ExplainabilityEngine


def demo_phase5():
    """Run complete Phase 5 ML pipeline demo."""
    
    print("=" * 70)
    print("PHASE 5: ML-ASSISTED TRIAGE DEMO")
    print("Apple-Grade Interpretable ML for Crash Analytics")
    print("=" * 70)
    print()
    
    # ===== 1. Train Severity Model =====
    print("📊 Step 1: Training Severity Prediction Model")
    print("-" * 70)
    
    # Generate synthetic training data
    np.random.seed(42)
    n_samples = 50
    
    # High severity crashes: high frequency, high device diversity
    high_severity = np.random.rand(n_samples // 2, 6) * 0.5 + 0.5
    # Low severity crashes: low frequency, low diversity
    low_severity = np.random.rand(n_samples // 2, 6) * 0.5
    
    features = np.vstack([high_severity, low_severity])
    labels = np.array([1] * (n_samples // 2) + [0] * (n_samples // 2))
    
    predictor = SeverityPredictor(model_version="1.0.0")
    metrics = predictor.train(features, labels)
    
    print(f"✅ Model trained successfully!")
    print(f"   Training accuracy: {metrics['train_accuracy']:.2%}")
    print(f"   Validation accuracy: {metrics['val_accuracy']:.2%}")
    print()
    
    # ===== 2. Register Model (Apple Pattern) =====
    print("🏛️  Step 2: Model Registry with Approval Workflow")
    print("-" * 70)
    
    # Save model temporarily
    temp_model_path = "/tmp/severity_demo_v1.pkl"
    predictor.save_model(temp_model_path)
    
    registry = ModelRegistry(registry_path="/tmp/demo_registry")
    
    # Register model (status: pending)
    model_id = registry.register_model(
        model_path=temp_model_path,
        model_type="severity_predictor",
        version="1.0.0",
        trained_by="demo_engineer",
        training_samples=n_samples,
        validation_metrics={
            "accuracy": metrics["val_accuracy"],
            "precision": 0.88,
            "recall": 0.92
        }
    )
    
    print(f"✅ Model registered: {model_id}")
    print(f"   Status: pending (awaiting approval)")
    print()
    
    # Human approval required (Apple's guardrail)
    registry.approve_model(
        model_id,
        approved_by="ml_manager",
        notes="Accuracy meets threshold. Approved for production."
    )
    
    print(f"✅ Model approved by ml_manager")
    print(f"   Status: approved (ready for production)")
    print()
    
    # ===== 3. Predict Severity =====
    print("🎯 Step 3: Severity Prediction with Explainability")
    print("-" * 70)
    
    # New crash cluster features
    test_cluster = {
        "crash_frequency": 0.85,  # Very frequent
        "stack_signature_diversity": 0.45,  # Consistent stack trace
        "device_diversity": 0.75,  # Many different devices
        "crashed_on_launch": 0.90,  # 90% launch crashes!
        "os_entropy": 0.50,
        "recency_score": 0.95  # Very recent
    }
    
    prediction = predictor.predict(test_cluster)
    
    print(f"Severity Score: {prediction.severity_score:.2f}")
    print(f"Confidence: {prediction.confidence:.2%}")
    print()
    print("Top Contributing Factors:")
    for i, (feature, importance) in enumerate(prediction.top_factors, 1):
        value = test_cluster.get(feature, 0)
        print(f"  {i}. {feature}: {value:.2f} (importance: {importance:.2f})")
    print()
    print(f"💡 Recommendation: {prediction.recommendation}")
    print()
    
    # ===== 4. Natural Language Explanation =====
    print("📝 Step 4: Generate Human-Readable Explanation")
    print("-" * 70)
    
    explainer = ExplainabilityEngine()
    importance = predictor.get_feature_importance()
    
    explanation = explainer.explain_severity_prediction(
        prediction.severity_score,
        test_cluster,
        importance
    )
    
    print(explanation.explanation_text)
    print()
    
    # ===== 5. Trend Forecasting =====
    print("📈 Step 5: Forecast Crash Trends")
    print("-" * 70)
    
    # Historical crash rates (7 days)
    crash_rates = [0.012, 0.015, 0.018, 0.022, 0.025, 0.030, 0.035]
    
    forecaster = TrendForecaster(ewma_alpha=0.3)
    forecast = forecaster.forecast_ewma(crash_rates)
    
    print(f"Historical rates: {crash_rates}")
    print(f"Forecasted rate: {forecast.forecasted_rate:.4f}")
    print(f"Trend: {forecast.trend_direction} (strength: {forecast.trend_strength:.2f})")
    print(f"Method: {forecast.method.upper()}")
    
    if forecast.trend_direction == "increasing" and forecast.trend_strength > 0.5:
        print("⚠️  WARNING: Strong increasing trend detected!")
    print()
    
    # ===== 6. Regression Detection =====
    print("🚨 Step 6: Detect Crash Regressions (3-Sigma Rule)")
    print("-" * 70)
    
    # Baseline: stable crash rates
    baseline = [0.01, 0.012, 0.009, 0.011, 0.010, 0.013, 0.009, 0.011, 0.010, 0.012]
    # Current: spike after release
    current_rate = 0.045  # 4x higher!
    
    detector = RegressionDetector()
    regression = detector.detect(baseline, current_rate)
    
    print(f"Baseline mean: {regression.baseline_mean:.4f}")
    print(f"Baseline std: {regression.baseline_std:.4f}")
    print(f"Current rate: {regression.current_rate:.4f}")
    print(f"Sigma deviation: {regression.sigma_deviation:.1f}σ")
    print()
    
    if regression.is_regression:
        print(f"🔥 REGRESSION DETECTED: {regression.severity.upper()}")
        print(f"   Confidence: {regression.confidence:.0%}")
        print(f"   {regression.recommended_action}")
    else:
        print("✅ No regression detected")
    print()
    
    # ===== 7. Generate Alerts =====
    print("🔔 Step 7: Generate Actionable Alerts")
    print("-" * 70)
    
    engine = AlertRulesEngine()
    
    # Evaluate cluster for alert
    alert = engine.evaluate_cluster(
        cluster_id=1,
        impact_score=prediction.severity_score,
        crash_count=150,
        affected_devices=120,
        primary_exception="EXC_BAD_ACCESS",
        crashed_on_launch_pct=0.90
    )
    
    if alert:
        print(f"Alert Type: {alert.alert_type.value}")
        print(f"Severity: {alert.severity.value.upper()}")
        print(f"Title: {alert.title}")
        print(f"Description: {alert.description}")
        print(f"Impact Score: {alert.impact_score:.2f}")
        print()
        print(f"📋 RECOMMENDED ACTION:")
        print(f"   {alert.recommended_action}")
        print()
    
    # ===== 8. Send Alert (with Anti-Spam) =====
    print("📧 Step 8: Smart Alert Delivery")
    print("-" * 70)
    
    notifier = AlertNotifier(enable_logging=True)
    
    # Send alert
    sent = notifier.send_alert(alert)
    
    if sent:
        print("✅ Alert sent successfully")
        print("   Channels: log, email, slack, pagerduty")
    else:
        print("⏭️  Alert skipped (deduplicated or rate limited)")
    
    # Try sending duplicate (should be deduplicated)
    sent_dup = notifier.send_alert(alert)
    
    if not sent_dup:
        print("✅ Duplicate alert deduplicated (within 30 min window)")
    
    stats = notifier.get_alert_stats()
    print()
    print(f"Alert Stats:")
    print(f"   Total sent: {stats['total_alerts_sent']}")
    print(f"   Last hour: {stats['alerts_last_hour']}")
    print()
    
    # ===== 9. Evaluate Model Performance =====
    print("📊 Step 9: Evaluate ML Model Performance")
    print("-" * 70)
    
    evaluator = ModelEvaluator()
    
    # Simulate predictions
    y_true = np.array([1, 0, 1, 1, 0, 1, 0, 0, 1, 1])
    y_pred = np.array([1, 0, 1, 0, 0, 1, 0, 0, 1, 1])
    
    eval_metrics = evaluator.evaluate_classification(y_true, y_pred)
    
    print(f"Model Evaluation Metrics:")
    print(f"   Accuracy: {eval_metrics.accuracy:.2%}")
    print(f"   Precision: {eval_metrics.precision:.2%}")
    print(f"   Recall: {eval_metrics.recall:.2%}")
    print(f"   F1 Score: {eval_metrics.f1_score:.2%}")
    print(f"   False Positive Rate: {eval_metrics.false_positive_rate:.2%}")
    print()
    
    # Evaluate alert accuracy
    alerts_generated = [True, True, True, False, True]
    alerts_actionable = [True, False, True, False, True]
    
    alert_eval = evaluator.evaluate_alert_accuracy(
        alerts_generated,
        alerts_actionable
    )
    
    print(f"Alert Quality Metrics:")
    print(f"   Alert precision: {alert_eval['alert_precision']:.2%}")
    print(f"   Spam rate: {alert_eval['spam_rate']:.2%}")
    print(f"   Actionable alerts: {alert_eval['actionable_alerts']}/{alert_eval['total_alerts']}")
    print()
    
    # ===== Summary =====
    print("=" * 70)
    print("✅ PHASE 5 DEMO COMPLETE")
    print("=" * 70)
    print()
    print("Key Features Demonstrated:")
    print("  ✅ Interpretable ML (GradientBoosting, not deep learning)")
    print("  ✅ Human-in-the-loop (recommendations, not auto-actions)")
    print("  ✅ Validation gates (model approval required)")
    print("  ✅ Explainability (feature importance + natural language)")
    print("  ✅ Defensive alerts (deduplication + rate limiting)")
    print("  ✅ Statistical regression detection (3-sigma rule)")
    print("  ✅ Trend forecasting (EWMA/rolling/linear)")
    print("  ✅ Model evaluation (precision, recall, FPR)")
    print()
    print("Apple would approve! 🎯")
    print()


if __name__ == "__main__":
    demo_phase5()
