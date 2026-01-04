"""
FastAPI server for crash log classification.

Provides REST API endpoints for log submission, clustering, and priority detection.
"""

from typing import List
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import structlog

from parser.crash_parser import CrashLogParser
from clustering.log_clusterer import LogClusterer
from clustering.priority_detector import PriorityDetector

# Import from Phase 4 API models
from api.models import HealthResponse

# Define legacy models for backward compatibility
from pydantic import BaseModel
from typing import Optional, Dict, Any

class LogSubmission(BaseModel):
    """Log submission request model."""
    log_content: str
    metadata: Optional[Dict[str, Any]] = None

class ClusterInfo(BaseModel):
    """Cluster information model."""
    cluster_id: int
    log_count: int
    representative_log: str

class ClusterResponse(BaseModel):
    """Cluster response model."""
    clusters: List[ClusterInfo]
    total_logs: int

class PriorityLogInfo(BaseModel):
    """Priority log information model."""
    log_index: int
    priority_score: float
    log_content: str

class PriorityResponse(BaseModel):
    """Priority response model."""
    priority_logs: List[PriorityLogInfo]
    total_logs: int

logger = structlog.get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Intelligent Crash Log Classification System",
    description="Automatically group and prioritize crash logs with defensive engineering",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
parser = CrashLogParser()
clusterer = LogClusterer(algorithm="dbscan", eps=0.5, min_samples=2)
priority_detector = PriorityDetector(threshold_score=7.0)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Intelligent Crash Log Classification System",
        "version": "1.0.0",
        "endpoints": [
            "/api/v1/logs",
            "/api/v1/clusters",
            "/api/v1/priority",
            "/api/v1/health",
        ]
    }


@app.post("/api/v1/logs", response_model=dict)
async def submit_logs(submission: LogSubmission):
    """
    Submit crash logs for parsing.
    
    Returns parsed log information.
    """
    try:
        logger.info("Received log submission", 
                   n_logs=len(submission.logs),
                   project_id=submission.project_id)
        
        # Parse logs
        parsed_logs = []
        for log_text in submission.logs:
            parsed = parser.parse_single(log_text)
            parsed_logs.append(parsed)
        
        # Return summary
        return {
            "status": "success",
            "total_logs": len(parsed_logs),
            "successful_parses": sum(1 for log in parsed_logs if log.is_valid),
            "failed_parses": sum(1 for log in parsed_logs if not log.is_valid),
            "logs": [log.to_dict() for log in parsed_logs],
        }
        
    except Exception as e:
        logger.error("Log submission failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/clusters", response_model=ClusterResponse)
async def cluster_logs(submission: LogSubmission):
    """
    Cluster similar crash logs.
    
    Returns cluster assignments and statistics.
    """
    try:
        logger.info("Clustering logs", n_logs=len(submission.logs))
        
        # Parse logs
        parsed_logs = [parser.parse_single(log) for log in submission.logs]
        
        # Cluster
        labels = clusterer.fit_predict(parsed_logs)
        
        # Get cluster summaries
        cluster_summaries = clusterer.get_cluster_summary(parsed_logs)
        
        # Build response
        clusters = [
            ClusterInfo(
                cluster_id=cluster_id,
                size=summary['size'],
                most_common_error=summary['most_common_error'],
                avg_severity=summary['avg_severity'],
                severity_distribution=summary['severity_distribution'],
            )
            for cluster_id, summary in cluster_summaries.items()
            if cluster_id != -1  # Exclude noise
        ]
        
        noise_count = list(labels).count(-1) if -1 in labels else 0
        
        return ClusterResponse(
            total_logs=len(parsed_logs),
            n_clusters=len(clusters),
            clusters=clusters,
            noise_count=noise_count,
        )
        
    except Exception as e:
        logger.error("Clustering failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/priority", response_model=PriorityResponse)
async def prioritize_logs(submission: LogSubmission):
    """
    Detect high-priority crash logs.
    
    Returns prioritized logs sorted by importance.
    """
    try:
        logger.info("Prioritizing logs", n_logs=len(submission.logs))
        
        # Parse logs
        parsed_logs = [parser.parse_single(log) for log in submission.logs]
        
        # Detect priorities
        priorities = priority_detector.detect_priority(parsed_logs)
        
        # Build response
        priority_infos = [
            PriorityLogInfo(
                index=i,
                priority_score=p['priority_score'],
                priority_level=p['priority_level'],
                error_type=p['log'].error_type,
                severity=p['log'].severity,
                reasons=p['reasons'],
            )
            for i, p in enumerate(priorities)
        ]
        
        high_priority_count = sum(
            1 for p in priorities 
            if p['priority_score'] >= priority_detector.threshold_score
        )
        
        return PriorityResponse(
            total_logs=len(parsed_logs),
            high_priority_count=high_priority_count,
            priorities=priority_infos,
        )
        
    except Exception as e:
        logger.error("Priority detection failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    
    Returns system status and metrics.
    """
    try:
        metrics = parser.get_metrics()
        
        return HealthResponse(
            status="healthy",
            timestamp=datetime.now(),
            version="1.0.0",
            parser_metrics=metrics.to_dict(),
        )
        
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
