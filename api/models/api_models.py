"""
API Request/Response Models

Apple Pattern:
- Strict typing with Pydantic
- Input validation
- OpenAPI documentation
- Defensive defaults
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator


# ===== Health Models =====

class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(..., description="Service status (OK, DEGRADED, DOWN)")
    version: str = Field(..., description="API version")
    uptime_seconds: float = Field(..., description="Service uptime in seconds")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "OK",
                "version": "1.0.0",
                "uptime_seconds": 38122.5
            }
        }


# ===== Cluster Models =====

class ClusterSummary(BaseModel):
    """Summary of a crash cluster."""
    cluster_id: int = Field(..., description="Unique cluster identifier")
    impact_score: float = Field(..., ge=0.0, le=1.0,
                                description="Impact score (0.0 to 1.0)")
    crash_count: int = Field(..., ge=0, description="Number of crashes")
    affected_devices: int = Field(..., ge=0,
                                  description="Number of affected devices")
    top_exception: str = Field(..., description="Most common exception type")
    first_seen: str = Field(..., description="First crash timestamp")
    last_seen: str = Field(..., description="Last crash timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "cluster_id": 0,
                "impact_score": 0.847,
                "crash_count": 50,
                "affected_devices": 45,
                "top_exception": "EXC_BAD_ACCESS",
                "first_seen": "2026-01-01T10:00:00Z",
                "last_seen": "2026-01-03T15:30:00Z"
            }
        }


class ClusterDetail(BaseModel):
    """Detailed cluster information."""
    cluster_id: int
    impact_score: float = Field(ge=0.0, le=1.0)
    crash_count: int = Field(ge=0)
    affected_devices: int = Field(ge=0)
    top_exception: str
    first_seen: str
    last_seen: str
    sample_stack: List[str] = Field(
        description="Sample stack trace from cluster"
    )
    device_models: List[str] = Field(
        description="List of affected device models"
    )
    os_versions: List[str] = Field(
        description="List of affected OS versions"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "cluster_id": 0,
                "impact_score": 0.847,
                "crash_count": 50,
                "affected_devices": 45,
                "top_exception": "EXC_BAD_ACCESS",
                "first_seen": "2026-01-01T10:00:00Z",
                "last_seen": "2026-01-03T15:30:00Z",
                "sample_stack": [
                    "AppDelegate.swift:67",
                    "CoreDataManager.swift:34"
                ],
                "device_models": ["iPhone15,2", "iPhone14,3"],
                "os_versions": ["iOS 17.0", "iOS 17.1"]
            }
        }


class ClusterListResponse(BaseModel):
    """Paginated list of clusters."""
    clusters: List[ClusterSummary]
    total: int = Field(..., description="Total number of clusters")
    limit: int = Field(..., description="Results per page")
    offset: int = Field(..., description="Offset for pagination")
    
    class Config:
        json_schema_extra = {
            "example": {
                "clusters": [],
                "total": 3,
                "limit": 20,
                "offset": 0
            }
        }


# ===== Crash Models =====

class CrashSummary(BaseModel):
    """Summary of a crash event."""
    crash_hash: str = Field(..., description="Unique crash identifier")
    platform: str = Field(..., description="Platform (iOS, macOS, etc.)")
    exception_type: str = Field(..., description="Exception type")
    signal: str = Field(..., description="Signal type")
    crashed_thread: Optional[int] = Field(None,
                                         description="Crashed thread ID")
    process_name: str = Field(..., description="Process name")
    device_model: Optional[str] = Field(None, description="Device model")
    os_version: Optional[str] = Field(None, description="OS version")
    app_version: Optional[str] = Field(None, description="App version")
    timestamp: str = Field(..., description="Crash timestamp")
    cluster_id: Optional[int] = Field(None,
                                     description="Assigned cluster ID")
    
    class Config:
        json_schema_extra = {
            "example": {
                "crash_hash": "abc123...",
                "platform": "iOS",
                "exception_type": "EXC_BAD_ACCESS",
                "signal": "SIGSEGV",
                "crashed_thread": 0,
                "process_name": "MyApp",
                "device_model": "iPhone15,2",
                "os_version": "iOS 17.1",
                "app_version": "1.0.0",
                "timestamp": "2026-01-03T10:00:00Z",
                "cluster_id": 0
            }
        }


class CrashListResponse(BaseModel):
    """Paginated list of crashes."""
    crashes: List[CrashSummary]
    total: int = Field(..., description="Total number of crashes")
    limit: int = Field(..., description="Results per page")
    offset: int = Field(..., description="Offset for pagination")
    filters: Dict[str, Any] = Field(..., description="Applied filters")
    
    class Config:
        json_schema_extra = {
            "example": {
                "crashes": [],
                "total": 105,
                "limit": 20,
                "offset": 0,
                "filters": {
                    "exception_type": "EXC_BAD_ACCESS",
                    "os_version": "iOS 17.1"
                }
            }
        }


# ===== Error Models =====

class ErrorResponse(BaseModel):
    """Error response model."""
    error: str = Field(..., description="Error type")
    detail: str = Field(..., description="Error details")
    request_id: str = Field(..., description="Request ID for debugging")
    
    class Config:
        json_schema_extra = {
            "example": {
                "error": "Not Found",
                "detail": "Cluster not found",
                "request_id": "550e8400-e29b-41d4-a716-446655440000"
            }
        }


# ===== Metrics Models =====

class MetricsResponse(BaseModel):
    """API metrics response."""
    total_requests: int
    requests_by_endpoint: Dict[str, int]
    avg_latency_ms: Dict[str, float]
    p95_latency_ms: Dict[str, float]
    error_rates: Dict[str, float]
    status_codes: Dict[str, Dict[int, int]]
    errors: Dict[str, int]
