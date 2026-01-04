"""
Model Registry - Versioned, Auditable ML Model Management

Apple ML Ops:
- Version tracking
- Validation gates
- Rollback capability
- Audit trail

Defensive:
- Never deploy unvalidated models
- Require approval
- Track performance metrics
"""

from typing import Dict, List, Optional
import json
import os
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class ModelMetadata:
    """
    Model metadata for registry.
    
    Apple Standard: Comprehensive tracking.
    """
    model_id: str
    model_type: str  # "severity_predictor", "trend_forecaster"
    version: str
    created_at: str
    trained_by: str
    training_samples: int
    validation_metrics: Dict[str, float]
    approval_status: str  # "pending", "approved", "rejected"
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None
    notes: Optional[str] = None
    
    def to_dict(self) -> Dict:
        """Convert to dict."""
        return asdict(self)


class ModelRegistry:
    """
    Centralized model management with versioning and validation.
    
    Apple ML Ops Pattern:
    - All models versioned
    - Approval required for production
    - Full audit trail
    - Easy rollback
    """
    
    def __init__(self, registry_path: str = "models/registry"):
        """
        Initialize model registry.
        
        Args:
            registry_path: Path to registry directory
        """
        self.registry_path = Path(registry_path)
        self.registry_path.mkdir(parents=True, exist_ok=True)
        
        self.metadata_file = self.registry_path / "metadata.json"
        self.models_dir = self.registry_path / "models"
        self.models_dir.mkdir(exist_ok=True)
        
        # Load existing metadata
        self.metadata: Dict[str, ModelMetadata] = {}
        self._load_metadata()
        
        logger.info(
            "ModelRegistry initialized",
            registry_path=str(self.registry_path),
            models_count=len(self.metadata)
        )
    
    def register_model(
        self,
        model_path: str,
        model_type: str,
        version: str,
        trained_by: str,
        training_samples: int,
        validation_metrics: Dict[str, float],
        notes: Optional[str] = None
    ) -> str:
        """
        Register a new model in the registry.
        
        Defensive:
        - Validates model file exists
        - Requires validation metrics
        - Defaults to pending approval
        
        Args:
            model_path: Path to saved model file
            model_type: Type of model
            version: Model version
            trained_by: Engineer who trained model
            training_samples: Number of training samples
            validation_metrics: Validation performance
            notes: Optional notes
            
        Returns:
            model_id
        """
        # Defensive validation
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model file not found: {model_path}")
        
        if not validation_metrics:
            raise ValueError("Validation metrics required for registration")
        
        # Generate model ID
        model_id = f"{model_type}_{version}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Copy model to registry
        import shutil
        registry_model_path = self.models_dir / f"{model_id}.pkl"
        shutil.copy(model_path, registry_model_path)
        
        # Create metadata
        metadata = ModelMetadata(
            model_id=model_id,
            model_type=model_type,
            version=version,
            created_at=datetime.now().isoformat(),
            trained_by=trained_by,
            training_samples=training_samples,
            validation_metrics=validation_metrics,
            approval_status="pending",
            notes=notes
        )
        
        self.metadata[model_id] = metadata
        self._save_metadata()
        
        logger.info(
            "Model registered",
            model_id=model_id,
            model_type=model_type,
            version=version
        )
        
        return model_id
    
    def approve_model(
        self,
        model_id: str,
        approved_by: str,
        notes: Optional[str] = None
    ) -> None:
        """
        Approve model for production use.
        
        Apple Pattern: Human approval required.
        
        Args:
            model_id: Model to approve
            approved_by: Engineer approving
            notes: Approval notes
        """
        if model_id not in self.metadata:
            raise ValueError(f"Model not found: {model_id}")
        
        metadata = self.metadata[model_id]
        metadata.approval_status = "approved"
        metadata.approved_by = approved_by
        metadata.approved_at = datetime.now().isoformat()
        if notes:
            metadata.notes = notes
        
        self._save_metadata()
        
        logger.info(
            "Model approved",
            model_id=model_id,
            approved_by=approved_by
        )
    
    def reject_model(
        self,
        model_id: str,
        rejected_by: str,
        reason: str
    ) -> None:
        """
        Reject model (don't deploy to production).
        
        Args:
            model_id: Model to reject
            rejected_by: Engineer rejecting
            reason: Rejection reason
        """
        if model_id not in self.metadata:
            raise ValueError(f"Model not found: {model_id}")
        
        metadata = self.metadata[model_id]
        metadata.approval_status = "rejected"
        metadata.approved_by = rejected_by
        metadata.approved_at = datetime.now().isoformat()
        metadata.notes = f"REJECTED: {reason}"
        
        self._save_metadata()
        
        logger.warning(
            "Model rejected",
            model_id=model_id,
            reason=reason
        )
    
    def get_approved_models(
        self,
        model_type: Optional[str] = None
    ) -> List[ModelMetadata]:
        """
        Get all approved models.
        
        Args:
            model_type: Optional filter by type
            
        Returns:
            List of approved model metadata
        """
        approved = [
            m for m in self.metadata.values()
            if m.approval_status == "approved"
        ]
        
        if model_type:
            approved = [m for m in approved if m.model_type == model_type]
        
        # Sort by created_at (newest first)
        approved.sort(key=lambda m: m.created_at, reverse=True)
        
        return approved
    
    def get_latest_approved(
        self,
        model_type: str
    ) -> Optional[ModelMetadata]:
        """
        Get latest approved model of given type.
        
        Apple Pattern: Always use approved models.
        
        Args:
            model_type: Type of model
            
        Returns:
            Latest approved model or None
        """
        approved = self.get_approved_models(model_type=model_type)
        return approved[0] if approved else None
    
    def load_model(self, model_id: str) -> str:
        """
        Get path to model file.
        
        Args:
            model_id: Model to load
            
        Returns:
            Path to model file
        """
        if model_id not in self.metadata:
            raise ValueError(f"Model not found: {model_id}")
        
        model_path = self.models_dir / f"{model_id}.pkl"
        
        if not model_path.exists():
            raise FileNotFoundError(f"Model file missing: {model_path}")
        
        return str(model_path)
    
    def get_model_metrics(self, model_id: str) -> Dict[str, float]:
        """Get validation metrics for model."""
        if model_id not in self.metadata:
            raise ValueError(f"Model not found: {model_id}")
        
        return self.metadata[model_id].validation_metrics
    
    def list_models(
        self,
        model_type: Optional[str] = None,
        approval_status: Optional[str] = None
    ) -> List[ModelMetadata]:
        """
        List models with optional filters.
        
        Args:
            model_type: Filter by type
            approval_status: Filter by status
            
        Returns:
            List of model metadata
        """
        models = list(self.metadata.values())
        
        if model_type:
            models = [m for m in models if m.model_type == model_type]
        
        if approval_status:
            models = [m for m in models if m.approval_status == approval_status]
        
        models.sort(key=lambda m: m.created_at, reverse=True)
        
        return models
    
    def _load_metadata(self) -> None:
        """Load metadata from disk."""
        if not self.metadata_file.exists():
            return
        
        with open(self.metadata_file, 'r') as f:
            data = json.load(f)
        
        self.metadata = {
            model_id: ModelMetadata(**metadata_dict)
            for model_id, metadata_dict in data.items()
        }
    
    def _save_metadata(self) -> None:
        """Save metadata to disk."""
        data = {
            model_id: metadata.to_dict()
            for model_id, metadata in self.metadata.items()
        }
        
        with open(self.metadata_file, 'w') as f:
            json.dump(data, f, indent=2)
