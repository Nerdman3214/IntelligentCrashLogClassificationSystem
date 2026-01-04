"""
Structured Logging for Crash Intelligence API

Apple Observability:
- Structured logs (JSON)
- Request IDs for tracing
- Log levels (DEBUG, INFO, WARNING, ERROR)
- Context preservation
"""

import logging
import sys
from typing import Any, Dict


class StructuredFormatter(logging.Formatter):
    """
    JSON-like structured log formatter.
    
    Apple Pattern:
    - Machine-parseable logs
    - Easy to index in log aggregators
    - Preserves context
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as structured message."""
        # Base message
        log_data = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        
        # Add extra fields
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id
        
        if hasattr(record, "status_code"):
            log_data["status_code"] = record.status_code
        
        if hasattr(record, "latency_ms"):
            log_data["latency_ms"] = record.latency_ms
        
        if hasattr(record, "error"):
            log_data["error"] = record.error
        
        # Add any other extra fields
        for key, value in record.__dict__.items():
            if key not in ["name", "msg", "args", "created", "filename",
                          "funcName", "levelname", "levelno", "lineno",
                          "module", "msecs", "message", "pathname",
                          "process", "processName", "relativeCreated",
                          "thread", "threadName", "exc_info", "exc_text",
                          "stack_info", "request_id", "status_code",
                          "latency_ms", "error"]:
                if not key.startswith("_"):
                    log_data[key] = value
        
        # Format as readable string (JSON-like)
        parts = [f"{k}={v}" for k, v in log_data.items()]
        return " | ".join(parts)


def setup_logging(level: str = "INFO"):
    """
    Configure application logging.
    
    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR)
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))
    
    # Remove existing handlers
    root_logger.handlers = []
    
    # Console handler with structured format
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(StructuredFormatter())
    root_logger.addHandler(console_handler)
    
    # Reduce noise from third-party libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)


def get_logger(name: str) -> logging.Logger:
    """
    Get logger instance.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        Configured logger
    """
    return logging.getLogger(name)
