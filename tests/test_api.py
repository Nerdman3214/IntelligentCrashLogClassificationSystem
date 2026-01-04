"""Tests for FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient
from api.server import app

client = TestClient(app)


class TestAPI:
    """Test API endpoints."""
    
    def test_root_endpoint(self):
        """Test root endpoint returns service info."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "service" in data
        assert "version" in data
    
    def test_health_check(self):
        """Test health check endpoint."""
        response = client.get("/api/v1/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "parser_metrics" in data
    
    def test_submit_logs(self):
        """Test log submission endpoint."""
        payload = {
            "logs": [
                "Exception: NullPointerException at line 42",
                "FATAL ERROR: Segmentation fault",
            ],
            "project_id": "test-project"
        }
        
        response = client.post("/api/v1/logs", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["total_logs"] == 2
        assert "logs" in data
    
    def test_cluster_logs(self):
        """Test clustering endpoint."""
        payload = {
            "logs": [
                "NullPointerException at app.java:42",
                "NullPointerException at main.java:156",
                "OutOfMemoryError: heap space",
            ]
        }
        
        response = client.post("/api/v1/clusters", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert "total_logs" in data
        assert "n_clusters" in data
        assert "clusters" in data
    
    def test_prioritize_logs(self):
        """Test priority detection endpoint."""
        payload = {
            "logs": [
                "INFO: Application started",
                "FATAL: System crash detected",
                "WARNING: Low memory",
            ]
        }
        
        response = client.post("/api/v1/priority", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert "total_logs" in data
        assert "high_priority_count" in data
        assert "priorities" in data
        
        # Priorities should be sorted
        priorities = data["priorities"]
        scores = [p["priority_score"] for p in priorities]
        assert scores == sorted(scores, reverse=True)
    
    def test_empty_log_submission(self):
        """Test API handles empty log list."""
        payload = {"logs": []}
        
        response = client.post("/api/v1/logs", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_logs"] == 0
    
    def test_malformed_request(self):
        """Test API handles malformed requests."""
        response = client.post("/api/v1/logs", json={})
        
        # Should return error (422 for validation error)
        assert response.status_code == 422


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
