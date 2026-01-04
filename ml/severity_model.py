"""
ML-Assisted Severity Prediction

Apple Engineering Standards:
- Interpretable model (Gradient Boosting)
- Feature importance tracking
- Never auto-execute, always recommend
- Defensive validation

Model Inputs (from Phase 2 + 3):
- crash_frequency
- stack_signature_diversity
- device_diversity
- crashed_on_launch
- os_entropy
- recency_score

Output:
- severity_score ∈ [0, 1]
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
from dataclasses import dataclass
from datetime import datetime
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class SeverityPrediction:
    """
    Severity prediction result with explainability.
    
    Apple Pattern: Always include confidence and reasoning.
    """
    severity_score: float  # 0.0 to 1.0
    confidence: float  # Model confidence
    top_factors: List[Tuple[str, float]]  # [(feature, importance), ...]
    recommendation: str  # Human-readable action
    model_version: str
    
    def to_dict(self) -> Dict:
        """Convert to API-friendly format."""
        return {
            "severity_score": round(self.severity_score, 3),
            "confidence": round(self.confidence, 3),
            "top_factors": [
                {"feature": name, "importance": round(imp, 3)}
                for name, imp in self.top_factors
            ],
            "recommendation": self.recommendation,
            "model_version": self.model_version
        }


class SeverityPredictor:
    """
    Interpretable ML model for crash severity prediction.
    
    Apple Design:
    - Gradient Boosting (interpretable, fast)
    - Feature importance for explainability
    - Defensive validation
    - Human-in-the-loop recommendations
    """
    
    FEATURE_NAMES = [
        "crash_frequency",
        "stack_signature_diversity",
        "device_diversity",
        "crashed_on_launch",
        "os_entropy",
        "recency_score"
    ]
    
    # Severity thresholds (Apple-style)
    CRITICAL_THRESHOLD = 0.8
    HIGH_THRESHOLD = 0.6
    MEDIUM_THRESHOLD = 0.4
    
    def __init__(
        self,
        model_version: str = "1.0.0",
        n_estimators: int = 100,
        max_depth: int = 3,  # Shallow for interpretability
        random_state: int = 42
    ):
        """
        Initialize severity predictor.
        
        Args:
            model_version: Model version for tracking
            n_estimators: Number of boosting stages
            max_depth: Max depth (shallow = more interpretable)
            random_state: Random seed for reproducibility
        """
        self.model_version = model_version
        self.model = GradientBoostingClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=random_state,
            learning_rate=0.1
        )
        self.scaler = StandardScaler()
        self.is_trained = False
        self.feature_names = self.FEATURE_NAMES.copy()
        
        logger.info(
            "SeverityPredictor initialized",
            model_version=model_version,
            n_estimators=n_estimators,
            max_depth=max_depth
        )
    
    def train(
        self,
        features: np.ndarray,
        labels: np.ndarray,
        validation_split: float = 0.2
    ) -> Dict[str, float]:
        """
        Train severity prediction model.
        
        Defensive:
        - Validates input shapes
        - Requires minimum samples
        - Returns training metrics
        
        Args:
            features: Training features (n_samples, n_features)
            labels: Binary labels (0 = low severity, 1 = high severity)
            validation_split: Fraction for validation
            
        Returns:
            Training metrics dict
        """
        # Defensive validation
        if len(features) < 10:
            raise ValueError(
                f"Insufficient training data: {len(features)} samples "
                f"(minimum: 10)"
            )
        
        if features.shape[1] != len(self.FEATURE_NAMES):
            raise ValueError(
                f"Feature count mismatch: got {features.shape[1]}, "
                f"expected {len(self.FEATURE_NAMES)}"
            )
        
        # Split into train/validation
        n_val = int(len(features) * validation_split)
        idx = np.random.permutation(len(features))
        
        X_train = features[idx[n_val:]]
        y_train = labels[idx[n_val:]]
        X_val = features[idx[:n_val]] if n_val > 0 else None
        y_val = labels[idx[:n_val]] if n_val > 0 else None
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        
        # Train model
        logger.info(
            "Training severity model",
            train_samples=len(X_train),
            val_samples=n_val
        )
        
        self.model.fit(X_train_scaled, y_train)
        self.is_trained = True
        
        # Calculate metrics
        train_acc = self.model.score(X_train_scaled, y_train)
        
        metrics = {
            "train_accuracy": train_acc,
            "train_samples": len(X_train)
        }
        
        if X_val is not None:
            X_val_scaled = self.scaler.transform(X_val)
            val_acc = self.model.score(X_val_scaled, y_val)
            metrics["val_accuracy"] = val_acc
            metrics["val_samples"] = len(X_val)
        
        logger.info("Model training complete", **metrics)
        
        return metrics
    
    def predict(
        self,
        features: Dict[str, float]
    ) -> SeverityPrediction:
        """
        Predict crash severity with explainability.
        
        Apple Pattern:
        - Returns prediction + confidence + reasoning
        - Never auto-executes, only recommends
        
        Args:
            features: Feature dict with keys from FEATURE_NAMES
            
        Returns:
            SeverityPrediction with explainability
        """
        if not self.is_trained:
            raise RuntimeError(
                "Model not trained. Call train() first or load from registry."
            )
        
        # Extract features in correct order
        feature_vector = np.array([
            features.get(name, 0.0)
            for name in self.FEATURE_NAMES
        ]).reshape(1, -1)
        
        # Scale features
        feature_vector_scaled = self.scaler.transform(feature_vector)
        
        # Get prediction probability
        severity_proba = self.model.predict_proba(feature_vector_scaled)[0]
        severity_score = severity_proba[1]  # Probability of high severity
        
        # Calculate confidence (distance from decision boundary)
        confidence = abs(severity_score - 0.5) * 2
        
        # Get feature importance
        feature_importance = self.model.feature_importances_
        top_factors = sorted(
            zip(self.FEATURE_NAMES, feature_importance),
            key=lambda x: x[1],
            reverse=True
        )[:3]  # Top 3 factors
        
        # Generate recommendation (human-in-the-loop)
        recommendation = self._generate_recommendation(severity_score)
        
        return SeverityPrediction(
            severity_score=severity_score,
            confidence=confidence,
            top_factors=top_factors,
            recommendation=recommendation,
            model_version=self.model_version
        )
    
    def _generate_recommendation(self, severity_score: float) -> str:
        """
        Generate human-readable recommendation.
        
        Defensive: Never auto-execute, always suggest.
        """
        if severity_score >= self.CRITICAL_THRESHOLD:
            return "CRITICAL: Investigate immediately. Rollback candidate."
        elif severity_score >= self.HIGH_THRESHOLD:
            return "HIGH: Prioritize investigation within 24 hours."
        elif severity_score >= self.MEDIUM_THRESHOLD:
            return "MEDIUM: Schedule investigation this week."
        else:
            return "LOW: Monitor for trends."
    
    def get_feature_importance(self) -> Dict[str, float]:
        """
        Get global feature importance.
        
        Apple Explainability Standard.
        """
        if not self.is_trained:
            raise RuntimeError("Model not trained")
        
        return {
            name: float(importance)
            for name, importance in zip(
                self.FEATURE_NAMES,
                self.model.feature_importances_
            )
        }
    
    def save_model(self, path: str) -> None:
        """Save model to disk (for model registry)."""
        import pickle
        
        if not self.is_trained:
            raise RuntimeError("Cannot save untrained model")
        
        model_data = {
            "model": self.model,
            "scaler": self.scaler,
            "feature_names": self.feature_names,
            "model_version": self.model_version,
            "trained_at": datetime.now().isoformat()
        }
        
        with open(path, "wb") as f:
            pickle.dump(model_data, f)
        
        logger.info("Model saved", path=path, version=self.model_version)
    
    def load_model(self, path: str) -> None:
        """Load model from disk."""
        import pickle
        
        with open(path, "rb") as f:
            model_data = pickle.load(f)
        
        self.model = model_data["model"]
        self.scaler = model_data["scaler"]
        self.feature_names = model_data["feature_names"]
        self.model_version = model_data["model_version"]
        self.is_trained = True
        
        logger.info(
            "Model loaded",
            path=path,
            version=self.model_version,
            trained_at=model_data.get("trained_at", "unknown")
        )
