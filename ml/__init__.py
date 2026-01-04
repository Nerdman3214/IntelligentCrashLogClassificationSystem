"""
ML Module - Interpretable Machine Learning for Crash Triage

Apple-approved ML:
- Interpretable models (no black boxes)
- Explainable predictions
- Human-in-the-loop design
- Transfer learning support
"""

from ml.severity_model import SeverityPredictor
from ml.trend_forecasting import TrendForecaster
from ml.regression_detection import RegressionDetector
from ml.model_registry import ModelRegistry
from ml.transfer_learning import (
    TransferLearningManager,
    quick_save_model,
    quick_load_model
)

__all__ = [
    "SeverityPredictor",
    "TrendForecaster",
    "RegressionDetector",
    "ModelRegistry",
    "TransferLearningManager",
    "quick_save_model",
    "quick_load_model",
]
