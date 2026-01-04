"""
Phase 4 - REST API for Crash Intelligence

Apple-Grade API:
- Defensive error handling
- Observability (logging, metrics)
- OpenAPI documentation
- Pagination & filtering
- Production-ready patterns

Tech Stack:
- FastAPI (typed, async, auto-docs)
- Pydantic (data validation)
- Structured logging
"""

import time
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from observability.logging import setup_logging, get_logger
from observability.metrics import MetricsCollector
from api.routes import clusters, crashes, health

# Initialize logging
setup_logging()
logger = get_logger(__name__)

# Initialize metrics
metrics = MetricsCollector()

# Application state
app_state = {
    "start_time": time.time(),
    "version": "1.0.0",
    "metrics": metrics
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle management for FastAPI app.
    
    Apple Pattern:
    - Initialize resources on startup
    - Clean up on shutdown
    - Log lifecycle events
    """
    logger.info("Starting Crash Intelligence API", extra={
        "version": app_state["version"],
        "environment": "production"
    })
    
    yield
    
    logger.info("Shutting down Crash Intelligence API", extra={
        "uptime_seconds": time.time() - app_state["start_time"]
    })


# Create FastAPI app
app = FastAPI(
    title="Crash Intelligence API",
    description=(
        "Production-grade REST API for crash analytics, clustering, "
        "and prioritization. Built with defensive engineering principles."
    ),
    version=app_state["version"],
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS middleware (configure for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_request_id_and_logging(request: Request, call_next):
    """
    Middleware to add request ID and log all requests.
    
    Apple Observability:
    - Request ID for tracing
    - Latency measurement
    - Error tracking
    - Metrics collection
    """
    import uuid
    
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    
    start_time = time.time()
    
    # Log incoming request
    logger.info(f"{request.method} {request.url.path}", extra={
        "request_id": request_id,
        "method": request.method,
        "path": request.url.path,
        "query_params": str(request.query_params)
    })
    
    # Process request
    try:
        response = await call_next(request)
        
        # Calculate latency
        latency = time.time() - start_time
        
        # Log response
        logger.info(f"Request completed", extra={
            "request_id": request_id,
            "status_code": response.status_code,
            "latency_ms": round(latency * 1000, 2)
        })
        
        # Collect metrics
        metrics.record_request(
            endpoint=request.url.path,
            method=request.method,
            status_code=response.status_code,
            latency_ms=latency * 1000
        )
        
        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id
        
        return response
        
    except Exception as e:
        latency = time.time() - start_time
        
        logger.error("Request failed", extra={
            "request_id": request_id,
            "error": str(e),
            "latency_ms": round(latency * 1000, 2)
        }, exc_info=True)
        
        # Record error metric
        metrics.record_error(
            endpoint=request.url.path,
            error_type=type(e).__name__
        )
        
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "request_id": request_id,
                "detail": "An unexpected error occurred. Contact support."
            }
        )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler.
    
    Defensive Pattern:
    - Log full error internally
    - Return safe message to client
    - Include request ID for debugging
    """
    request_id = getattr(request.state, "request_id", "unknown")
    
    logger.error("Unhandled exception", extra={
        "request_id": request_id,
        "path": request.url.path,
        "error": str(exc)
    }, exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "request_id": request_id,
            "detail": "Service temporarily unavailable. Please try again."
        }
    )


# Include routers
app.include_router(health.router, tags=["Health"])
app.include_router(clusters.router, prefix="/clusters", tags=["Clusters"])
app.include_router(crashes.router, prefix="/crashes", tags=["Crashes"])


# Store app state for routes to access
app.state.app_state = app_state


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
