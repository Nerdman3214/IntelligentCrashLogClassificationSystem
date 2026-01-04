"""API data models using Pydantic."""

from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class LogSubmission(BaseModel):
    """Model for submitting crash logs."""
    
    logs: List[str] = Field(..., description="List of raw crash log texts")
    project_id: Optional[str] = Field(None, description="Optional project identifier")
    
    class Config:
        json_schema_extra = {
            "example": {
                "logs": [
                    "FATAL ERROR: Segmentation fault\nStack trace:\n  at main.cpp:42",
                    "Exception: NullPointerException\n  at app.java:156"
                ],
                "project_id": "mobile-app-v2"
            }
        }


class ParsedLogResponse(BaseModel):
    """Response model for parsed log."""
    
    error_type: Optional[str]
    error_message: Optional[str]
    severity: str
    stack_depth: int
    is_valid: bool
    parse_errors: List[str]


class ClusterInfo(BaseModel):
    """Information about a crash log cluster."""
    
    cluster_id: int
    size: int
    most_common_error: str
    avg_severity: str
    severity_distribution: Dict[str, int]


class ClusterResponse(BaseModel):
    """Response model for clustering results."""
    
    total_logs: int
    n_clusters: int
    clusters: List[ClusterInfo]
    noise_count: int


class PriorityLogInfo(BaseModel):
    """Information about a prioritized log."""
    
    index: int
    priority_score: float
    priority_level: str
    error_type: Optional[str]
    severity: str
    reasons: List[str]


class PriorityResponse(BaseModel):
    """Response model for priority detection."""
    
    total_logs: int
    high_priority_count: int
    priorities: List[PriorityLogInfo]


class HealthResponse(BaseModel):
    """Health check response."""
    
    status: str
    timestamp: datetime
    version: str
    parser_metrics: Dict[str, Any]
