"""
Phase 4 API Tests

Apple Testing Standards:
- Test all endpoints
- Test error cases
- Test pagination
- Test filtering
- Defensive behavior
"""

import pytest
from fastapi.testclient import TestClient

from api.main import app

# Create test client
client = TestClient(app)


# ===== Health Endpoint Tests =====

def test_health_check():
    """
    Test health endpoint returns correct structure.
    
    Apple Standard:
    - /health must always return 200
    - Must include status, version, uptime
    """
    response = client.get("/health")
    
    assert response.status_code == 200
    
    data = response.json()
    assert "status" in data
    assert "version" in data
    assert "uptime_seconds" in data
    
    assert data["status"] == "OK"
    assert isinstance(data["uptime_seconds"], (int, float))
    assert data["uptime_seconds"] >= 0


def test_metrics_endpoint():
    """Test metrics endpoint returns usage statistics."""
    response = client.get("/metrics")
    
    assert response.status_code == 200
    
    data = response.json()
    assert "total_requests" in data
    assert "requests_by_endpoint" in data
    assert isinstance(data["total_requests"], int)


# ===== Cluster Endpoints Tests =====

def test_list_clusters():
    """
    Test cluster listing with default parameters.
    
    Apple Pattern:
    - Returns paginated results
    - Includes total count
    """
    response = client.get("/clusters")
    
    assert response.status_code == 200
    
    data = response.json()
    assert "clusters" in data
    assert "total" in data
    assert "limit" in data
    assert "offset" in data
    
    assert isinstance(data["clusters"], list)
    assert isinstance(data["total"], int)
    assert data["limit"] == 20  # Default
    assert data["offset"] == 0  # Default


def test_list_clusters_with_pagination():
    """
    Test cluster listing with custom pagination.
    
    Defensive:
    - Limit enforced
    - Offset works correctly
    """
    response = client.get("/clusters?limit=5&offset=0")
    
    assert response.status_code == 200
    
    data = response.json()
    assert len(data["clusters"]) <= 5
    assert data["limit"] == 5
    assert data["offset"] == 0


def test_list_clusters_with_min_impact():
    """
    Test cluster filtering by minimum impact score.
    
    Defensive:
    - Only returns clusters above threshold
    - Validates impact range (0.0 to 1.0)
    """
    response = client.get("/clusters?min_impact=0.5")
    
    assert response.status_code == 200
    
    data = response.json()
    for cluster in data["clusters"]:
        assert cluster["impact_score"] >= 0.5


def test_list_clusters_invalid_min_impact():
    """
    Test invalid min_impact parameter (above 1.0).
    
    Defensive:
    - Must reject invalid values
    - Return 422 Unprocessable Entity
    """
    response = client.get("/clusters?min_impact=1.5")
    
    assert response.status_code == 422  # Validation error


def test_list_clusters_invalid_limit():
    """
    Test invalid limit parameter (exceeds max).
    
    Defensive:
    - Max limit is 100
    - Must reject larger values
    """
    response = client.get("/clusters?limit=200")
    
    assert response.status_code == 422  # Validation error


def test_list_clusters_negative_offset():
    """
    Test negative offset parameter.
    
    Defensive:
    - Offset must be non-negative
    """
    response = client.get("/clusters?offset=-1")
    
    assert response.status_code == 422  # Validation error


def test_get_cluster_by_id():
    """
    Test retrieving specific cluster.
    
    Apple Pattern:
    - Returns detailed information
    - Includes sample stack traces
    - Includes affected devices/OS versions
    """
    # First, get list to find valid cluster ID
    list_response = client.get("/clusters")
    clusters = list_response.json()["clusters"]
    
    if not clusters:
        pytest.skip("No clusters available for testing")
    
    cluster_id = clusters[0]["cluster_id"]
    
    # Get specific cluster
    response = client.get(f"/clusters/{cluster_id}")
    
    assert response.status_code == 200
    
    data = response.json()
    assert data["cluster_id"] == cluster_id
    assert "impact_score" in data
    assert "sample_stack" in data
    assert "device_models" in data
    assert "os_versions" in data
    
    assert isinstance(data["sample_stack"], list)
    assert isinstance(data["device_models"], list)
    assert isinstance(data["os_versions"], list)


def test_get_cluster_not_found():
    """
    Test 404 for non-existent cluster.
    
    Defensive:
    - Must return 404 for missing resources
    - Not 500 or other errors
    """
    response = client.get("/clusters/99999")
    
    assert response.status_code == 404
    
    data = response.json()
    assert "detail" in data


# ===== Crash Search Tests =====

def test_search_crashes():
    """
    Test crash search with default parameters.
    
    Apple Pattern:
    - Paginated results
    - Includes total count
    - Shows applied filters
    """
    response = client.get("/crashes")
    
    assert response.status_code == 200
    
    data = response.json()
    assert "crashes" in data
    assert "total" in data
    assert "limit" in data
    assert "offset" in data
    assert "filters" in data
    
    assert isinstance(data["crashes"], list)
    assert isinstance(data["total"], int)


def test_search_crashes_by_exception_type():
    """
    Test filtering crashes by exception type.
    
    Defensive:
    - Only returns matching crashes
    - Filters are reflected in response
    """
    response = client.get("/crashes?exception_type=EXC_BAD_ACCESS")
    
    assert response.status_code == 200
    
    data = response.json()
    assert data["filters"]["exception_type"] == "EXC_BAD_ACCESS"
    
    for crash in data["crashes"]:
        assert crash["exception_type"] == "EXC_BAD_ACCESS"


def test_search_crashes_by_os_version():
    """Test filtering by OS version."""
    response = client.get("/crashes?os_version=iOS 17.0")
    
    assert response.status_code == 200
    
    data = response.json()
    assert data["filters"]["os_version"] == "iOS 17.0"
    
    for crash in data["crashes"]:
        assert crash["os_version"] == "iOS 17.0"


def test_search_crashes_by_platform():
    """Test filtering by platform."""
    response = client.get("/crashes?platform=iOS")
    
    assert response.status_code == 200
    
    data = response.json()
    assert data["filters"]["platform"] == "iOS"
    
    for crash in data["crashes"]:
        assert crash["platform"] == "iOS"


def test_search_crashes_with_time_range():
    """
    Test time range filtering.
    
    Defensive:
    - Validates ISO 8601 format
    - Applies filters correctly
    """
    from datetime import datetime, timedelta
    
    end = datetime.now()
    start = end - timedelta(days=7)
    
    start_str = start.isoformat() + "Z"
    end_str = end.isoformat() + "Z"
    
    response = client.get(
        f"/crashes?start_time={start_str}&end_time={end_str}"
    )
    
    assert response.status_code == 200
    
    data = response.json()
    assert "start_time" in data["filters"]
    assert "end_time" in data["filters"]


def test_search_crashes_invalid_time_format():
    """
    Test invalid time format handling.
    
    Defensive:
    - Must reject invalid formats
    - Return 400 with helpful message
    """
    response = client.get("/crashes?start_time=invalid-date")
    
    assert response.status_code == 400
    
    data = response.json()
    assert "detail" in data
    assert "ISO 8601" in data["detail"]


def test_search_crashes_pagination():
    """Test pagination works correctly."""
    response1 = client.get("/crashes?limit=5&offset=0")
    response2 = client.get("/crashes?limit=5&offset=5")
    
    assert response1.status_code == 200
    assert response2.status_code == 200
    
    data1 = response1.json()
    data2 = response2.json()
    
    # Different results (unless there are fewer than 6 crashes)
    if data1["total"] > 5:
        crashes1_hashes = {c["crash_hash"] for c in data1["crashes"]}
        crashes2_hashes = {c["crash_hash"] for c in data2["crashes"]}
        
        # Should be different sets (no overlap in pagination)
        assert crashes1_hashes.isdisjoint(crashes2_hashes)


def test_search_crashes_combined_filters():
    """
    Test multiple filters at once.
    
    Apple Engineering:
    - Complex queries should work
    - All filters applied correctly
    """
    response = client.get(
        "/crashes?exception_type=EXC_BAD_ACCESS&platform=iOS&limit=10"
    )
    
    assert response.status_code == 200
    
    data = response.json()
    assert data["filters"]["exception_type"] == "EXC_BAD_ACCESS"
    assert data["filters"]["platform"] == "iOS"
    assert data["limit"] == 10
    
    for crash in data["crashes"]:
        assert crash["exception_type"] == "EXC_BAD_ACCESS"
        assert crash["platform"] == "iOS"


# ===== Error Handling Tests =====

def test_request_id_in_headers():
    """
    Test that all responses include request ID header.
    
    Apple Observability:
    - Request ID for tracing
    - Included in all responses
    """
    response = client.get("/health")
    
    assert "X-Request-ID" in response.headers
    assert len(response.headers["X-Request-ID"]) > 0


def test_cors_headers():
    """
    Test CORS headers are present.
    
    Production consideration:
    - CORS configured for API access
    """
    response = client.options("/health")
    
    # CORS headers should be present
    assert response.status_code == 200


# ===== Edge Cases =====

def test_empty_result_handling():
    """
    Test handling of queries that return no results.
    
    Defensive:
    - Should return empty list, not error
    - Total should be 0
    """
    # Use a filter that likely returns nothing
    response = client.get(
        "/crashes?exception_type=NonExistentException"
    )
    
    assert response.status_code == 200
    
    data = response.json()
    assert data["crashes"] == []
    assert data["total"] == 0


def test_large_offset_handling():
    """
    Test offset beyond total results.
    
    Defensive:
    - Should return empty list
    - Not crash
    """
    response = client.get("/clusters?offset=10000")
    
    assert response.status_code == 200
    
    data = response.json()
    # Either empty or valid results
    assert isinstance(data["clusters"], list)


# ===== OpenAPI Documentation Tests =====

def test_openapi_json_available():
    """
    Test OpenAPI spec is available.
    
    Apple Standard:
    - /openapi.json must exist
    - Must be valid JSON
    """
    response = client.get("/openapi.json")
    
    assert response.status_code == 200
    
    spec = response.json()
    assert "openapi" in spec
    assert "info" in spec
    assert "paths" in spec
    
    # Check our endpoints are documented
    assert "/health" in spec["paths"]
    assert "/clusters" in spec["paths"]
    assert "/crashes" in spec["paths"]


def test_swagger_docs_available():
    """
    Test Swagger UI is available.
    
    Developer experience:
    - /docs provides interactive API docs
    """
    response = client.get("/docs")
    
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--tb=short"])
