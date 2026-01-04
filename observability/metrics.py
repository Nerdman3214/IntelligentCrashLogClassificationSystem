"""
Metrics Collection for Crash Intelligence API

Apple Observability:
- Request counts per endpoint
- Latency tracking
- Error rates
- Simple but production-ready
"""

from collections import defaultdict
from typing import Dict, List
import time


class MetricsCollector:
    """
    Simple in-memory metrics collector.
    
    Apple Pattern:
    - Track key metrics
    - Expose via /metrics endpoint
    - Production: Replace with Prometheus/Datadog
    """
    
    def __init__(self):
        """Initialize metrics storage."""
        self.request_counts: Dict[str, int] = defaultdict(int)
        self.error_counts: Dict[str, int] = defaultdict(int)
        self.latencies: Dict[str, List[float]] = defaultdict(list)
        self.status_codes: Dict[str, Dict[int, int]] = defaultdict(
            lambda: defaultdict(int)
        )
    
    def record_request(self, endpoint: str, method: str, status_code: int,
                      latency_ms: float):
        """
        Record request metrics.
        
        Args:
            endpoint: API endpoint path
            method: HTTP method
            status_code: Response status code
            latency_ms: Request latency in milliseconds
        """
        key = f"{method} {endpoint}"
        
        self.request_counts[key] += 1
        self.status_codes[key][status_code] += 1
        self.latencies[key].append(latency_ms)
    
    def record_error(self, endpoint: str, error_type: str):
        """
        Record error occurrence.
        
        Args:
            endpoint: API endpoint path
            error_type: Type of error
        """
        key = f"{endpoint}:{error_type}"
        self.error_counts[key] += 1
    
    def get_summary(self) -> Dict:
        """
        Get metrics summary.
        
        Returns:
            Dictionary of all metrics
        """
        # Calculate average latencies
        avg_latencies = {}
        p95_latencies = {}
        
        for endpoint, latencies in self.latencies.items():
            if latencies:
                avg_latencies[endpoint] = sum(latencies) / len(latencies)
                sorted_latencies = sorted(latencies)
                p95_idx = int(len(sorted_latencies) * 0.95)
                p95_latencies[endpoint] = sorted_latencies[p95_idx]
        
        # Calculate error rates
        error_rates = {}
        for endpoint, count in self.request_counts.items():
            error_count = sum(
                v for k, v in self.status_codes[endpoint].items()
                if k >= 400
            )
            error_rates[endpoint] = (
                error_count / count if count > 0 else 0.0
            )
        
        return {
            "total_requests": sum(self.request_counts.values()),
            "requests_by_endpoint": dict(self.request_counts),
            "avg_latency_ms": avg_latencies,
            "p95_latency_ms": p95_latencies,
            "error_rates": error_rates,
            "status_codes": {
                k: dict(v) for k, v in self.status_codes.items()
            },
            "errors": dict(self.error_counts)
        }
    
    def reset(self):
        """Reset all metrics (useful for testing)."""
        self.request_counts.clear()
        self.error_counts.clear()
        self.latencies.clear()
        self.status_codes.clear()
