"""
Transfer Learning Module

Provides utilities for saving and loading ML models for transfer learning.
Enables you to:
- Export trained models with full metadata
- Load models for fine-tuning on new data
- Freeze/unfreeze layers for transfer learning
- Save training state for resumption
"""

import pickle
import json
from pathlib import Path
from typing import Any, Dict, Optional, List
from datetime import datetime
import structlog

logger = structlog.get_logger(__name__)


class TransferLearningManager:
    """
    Manages model serialization for transfer learning workflows.
    
    Features:
    - Save complete model state (weights, config, training history)
    - Load models for fine-tuning
    - Export models in multiple formats (pickle, joblib)
    - Track model lineage (parent models, training iterations)
    """
    
    def __init__(self, export_dir: str = "./transfer_learning_exports"):
        """
        Initialize transfer learning manager.
        
        Args:
            export_dir: Directory to store exported models
        """
        self.export_dir = Path(export_dir)
        self.export_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(
            "TransferLearningManager initialized",
            export_dir=str(self.export_dir)
        )
    
    def save_for_transfer_learning(
        self,
        model: Any,
        model_name: str,
        model_type: str,
        training_config: Dict[str, Any],
        training_history: Optional[Dict[str, List[float]]] = None,
        feature_names: Optional[List[str]] = None,
        parent_model: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Save model with complete metadata for transfer learning.
        
        Args:
            model: Trained model object
            model_name: Name for the exported model
            model_type: Type of model (e.g., "severity_predictor")
            training_config: Configuration used during training
            training_history: Training metrics over time
            feature_names: List of feature names used
            parent_model: Name of parent model if this is fine-tuned
            metadata: Additional metadata
            
        Returns:
            Path to saved export bundle
        """
        # Create export bundle
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        export_name = f"{model_name}_{timestamp}"
        export_path = self.export_dir / export_name
        export_path.mkdir(parents=True, exist_ok=True)
        
        # Save model weights
        model_file = export_path / "model.pkl"
        with open(model_file, 'wb') as f:
            pickle.dump(model, f)
        
        # Save metadata
        export_metadata = {
            "model_name": model_name,
            "model_type": model_type,
            "export_timestamp": timestamp,
            "training_config": training_config,
            "training_history": training_history or {},
            "feature_names": feature_names or [],
            "parent_model": parent_model,
            "custom_metadata": metadata or {},
            "model_file": "model.pkl",
            "format_version": "1.0"
        }
        
        metadata_file = export_path / "metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(export_metadata, f, indent=2)
        
        # Save training config separately for easy access
        config_file = export_path / "training_config.json"
        with open(config_file, 'w') as f:
            json.dump(training_config, f, indent=2)
        
        logger.info(
            "Model saved for transfer learning",
            export_name=export_name,
            model_type=model_type,
            has_parent=parent_model is not None
        )
        
        return str(export_path)
    
    def load_for_transfer_learning(
        self,
        export_path: str
    ) -> Dict[str, Any]:
        """
        Load model bundle for transfer learning.
        
        Args:
            export_path: Path to exported model bundle
            
        Returns:
            Dictionary containing:
            - model: Loaded model object
            - metadata: Full metadata
            - training_config: Training configuration
            - feature_names: Feature names list
        """
        export_path = Path(export_path)
        
        if not export_path.exists():
            raise FileNotFoundError(f"Export not found: {export_path}")
        
        # Load model
        model_file = export_path / "model.pkl"
        with open(model_file, 'rb') as f:
            model = pickle.load(f)
        
        # Load metadata
        metadata_file = export_path / "metadata.json"
        with open(metadata_file, 'r') as f:
            metadata = json.load(f)
        
        # Load training config
        config_file = export_path / "training_config.json"
        with open(config_file, 'r') as f:
            training_config = json.load(f)
        
        logger.info(
            "Model loaded for transfer learning",
            model_type=metadata.get("model_type"),
            parent_model=metadata.get("parent_model")
        )
        
        return {
            "model": model,
            "metadata": metadata,
            "training_config": training_config,
            "feature_names": metadata.get("feature_names", []),
            "training_history": metadata.get("training_history", {})
        }
    
    def list_exports(self, model_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List all exported models.
        
        Args:
            model_type: Filter by model type (optional)
            
        Returns:
            List of export metadata dictionaries
        """
        exports = []
        
        for export_dir in self.export_dir.iterdir():
            if not export_dir.is_dir():
                continue
            
            metadata_file = export_dir / "metadata.json"
            if not metadata_file.exists():
                continue
            
            with open(metadata_file, 'r') as f:
                metadata = json.load(f)
            
            # Filter by model type if specified
            if model_type and metadata.get("model_type") != model_type:
                continue
            
            exports.append({
                "export_name": export_dir.name,
                "export_path": str(export_dir),
                "model_type": metadata.get("model_type"),
                "model_name": metadata.get("model_name"),
                "export_timestamp": metadata.get("export_timestamp"),
                "parent_model": metadata.get("parent_model"),
                "feature_count": len(metadata.get("feature_names", []))
            })
        
        # Sort by timestamp (newest first)
        exports.sort(key=lambda x: x["export_timestamp"], reverse=True)
        
        return exports
    
    def create_training_checkpoint(
        self,
        model: Any,
        checkpoint_name: str,
        epoch: int,
        metrics: Dict[str, float],
        optimizer_state: Optional[Dict] = None
    ) -> str:
        """
        Create training checkpoint for resuming training.
        
        Args:
            model: Current model state
            checkpoint_name: Name for checkpoint
            epoch: Current training epoch
            metrics: Current metrics (loss, accuracy, etc.)
            optimizer_state: Optimizer state dict (optional)
            
        Returns:
            Path to checkpoint
        """
        checkpoint_dir = self.export_dir / "checkpoints" / checkpoint_name
        checkpoint_dir.mkdir(parents=True, exist_ok=True)
        
        # Save model state
        model_file = checkpoint_dir / f"checkpoint_epoch_{epoch}.pkl"
        with open(model_file, 'wb') as f:
            pickle.dump(model, f)
        
        # Save checkpoint metadata
        checkpoint_metadata = {
            "checkpoint_name": checkpoint_name,
            "epoch": epoch,
            "metrics": metrics,
            "timestamp": datetime.now().isoformat(),
            "model_file": model_file.name
        }
        
        if optimizer_state:
            optimizer_file = checkpoint_dir / f"optimizer_epoch_{epoch}.pkl"
            with open(optimizer_file, 'wb') as f:
                pickle.dump(optimizer_state, f)
            checkpoint_metadata["optimizer_file"] = optimizer_file.name
        
        metadata_file = checkpoint_dir / f"checkpoint_epoch_{epoch}_metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(checkpoint_metadata, f, indent=2)
        
        logger.info(
            "Training checkpoint created",
            checkpoint=checkpoint_name,
            epoch=epoch,
            metrics=metrics
        )
        
        return str(checkpoint_dir)
    
    def load_checkpoint(
        self,
        checkpoint_path: str,
        epoch: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Load training checkpoint to resume training.
        
        Args:
            checkpoint_path: Path to checkpoint directory
            epoch: Specific epoch to load (None = latest)
            
        Returns:
            Dictionary with model, optimizer_state, metadata
        """
        checkpoint_dir = Path(checkpoint_path)
        
        if not checkpoint_dir.exists():
            raise FileNotFoundError(f"Checkpoint not found: {checkpoint_path}")
        
        # Find checkpoint files
        if epoch is None:
            # Load latest checkpoint
            metadata_files = list(checkpoint_dir.glob("checkpoint_epoch_*_metadata.json"))
            if not metadata_files:
                raise FileNotFoundError("No checkpoints found")
            # Get latest by epoch number
            metadata_file = max(
                metadata_files,
                key=lambda p: int(p.stem.split("_")[2])
            )
        else:
            metadata_file = checkpoint_dir / f"checkpoint_epoch_{epoch}_metadata.json"
        
        # Load checkpoint metadata
        with open(metadata_file, 'r') as f:
            metadata = json.load(f)
        
        # Load model
        model_file = checkpoint_dir / metadata["model_file"]
        with open(model_file, 'rb') as f:
            model = pickle.load(f)
        
        # Load optimizer state if available
        optimizer_state = None
        if "optimizer_file" in metadata:
            optimizer_file = checkpoint_dir / metadata["optimizer_file"]
            with open(optimizer_file, 'rb') as f:
                optimizer_state = pickle.load(f)
        
        logger.info(
            "Checkpoint loaded",
            epoch=metadata["epoch"],
            metrics=metadata.get("metrics")
        )
        
        return {
            "model": model,
            "optimizer_state": optimizer_state,
            "metadata": metadata,
            "epoch": metadata["epoch"],
            "metrics": metadata.get("metrics", {})
        }


# Convenience functions for quick export/import

def quick_save_model(
    model: Any,
    model_name: str,
    feature_names: List[str],
    export_dir: str = "./exports"
) -> str:
    """
    Quick save model for transfer learning (minimal metadata).
    
    Args:
        model: Trained model
        model_name: Name for export
        feature_names: Feature names list
        export_dir: Export directory
        
    Returns:
        Export path
    """
    manager = TransferLearningManager(export_dir=export_dir)
    return manager.save_for_transfer_learning(
        model=model,
        model_name=model_name,
        model_type="custom",
        training_config={},
        feature_names=feature_names
    )


def quick_load_model(export_path: str) -> Any:
    """
    Quick load model from export.
    
    Args:
        export_path: Path to export
        
    Returns:
        Loaded model object
    """
    manager = TransferLearningManager()
    bundle = manager.load_for_transfer_learning(export_path)
    return bundle["model"]
