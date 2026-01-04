"""
Evaluation Module - ML Performance Tracking

Apple ML Standards:
- Track precision, recall, accuracy
- Monitor false positive rate
- Explainability for all predictions
- Continuous evaluation
"""

from evaluation.metrics import ModelEvaluator
from evaluation.explainability import ExplainabilityEngine

__all__ = [
    "ModelEvaluator",
    "ExplainabilityEngine",
]
