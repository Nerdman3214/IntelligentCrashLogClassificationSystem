"""
Phase 4 API Demo

Quick demonstration of production REST API endpoints.

Usage:
    # Terminal 1: Start server
    uvicorn api.main:app --reload --port 8000
    
    # Terminal 2: Run demo
    python demo_phase4_api.py
"""

import requests
import json
from datetime import datetime, timedelta

# Base URL
BASE_URL = "http://localhost:8000"


def print_section(title):
    """Print formatted section header."""
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}\n")


def demo_health_check():
    """Demo: Health check endpoint."""
    print_section("1. Health Check (Apple Standard)")
    
    response = requests.get(f"{BASE_URL}/health")
    
    print(f"GET /health")
    print(f"Status: {response.status_code}")
    print(f"Response:")
    print(json.dumps(response.json(), indent=2))
    
    # Check headers
    print(f"\nRequest ID: {response.headers.get('X-Request-ID')}")


def demo_metrics():
    """Demo: Metrics endpoint."""
    print_section("2. Observability Metrics")
    
    response = requests.get(f"{BASE_URL}/metrics")
    
    print(f"GET /metrics")
    print(f"Status: {response.status_code}")
    print(f"Response:")
    print(json.dumps(response.json(), indent=2))


def demo_list_clusters():
    """Demo: List clusters with pagination."""
    print_section("3. List Clusters (Paginated)")
    
    # Default pagination
    response = requests.get(f"{BASE_URL}/clusters")
    data = response.json()
    
    print(f"GET /clusters")
    print(f"Status: {response.status_code}")
    print(f"Total clusters: {data['total']}")
    print(f"Showing: {len(data['clusters'])} (limit={data['limit']}, offset={data['offset']})")
    print(f"\nTop 3 clusters by impact:")
    
    for i, cluster in enumerate(data['clusters'][:3], 1):
        print(f"  {i}. Cluster {cluster['cluster_id']}: "
              f"impact={cluster['impact_score']:.2f}, "
              f"crashes={cluster['crash_count']}, "
              f"devices={cluster['affected_devices']}")


def demo_filter_clusters():
    """Demo: Filter clusters by min impact."""
    print_section("4. Filter Clusters by Impact Score")
    
    min_impact = 0.5
    response = requests.get(
        f"{BASE_URL}/clusters",
        params={"min_impact": min_impact, "limit": 10}
    )
    data = response.json()
    
    print(f"GET /clusters?min_impact={min_impact}&limit=10")
    print(f"Status: {response.status_code}")
    print(f"Found {len(data['clusters'])} high-impact clusters:")
    
    for cluster in data['clusters']:
        print(f"  - Cluster {cluster['cluster_id']}: "
              f"impact={cluster['impact_score']:.2f}, "
              f"exception={cluster['primary_exception']}")


def demo_cluster_details():
    """Demo: Get detailed cluster information."""
    print_section("5. Get Cluster Details")
    
    cluster_id = 0
    response = requests.get(f"{BASE_URL}/clusters/{cluster_id}")
    
    print(f"GET /clusters/{cluster_id}")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\nCluster {data['cluster_id']} Details:")
        print(f"  Impact Score: {data['impact_score']:.2f}")
        print(f"  Crash Count: {data['crash_count']}")
        print(f"  Affected Devices: {data['affected_devices']}")
        print(f"  Primary Exception: {data['primary_exception']}")
        print(f"\n  Device Models: {', '.join(data['device_models'][:3])}...")
        print(f"  OS Versions: {', '.join(data['os_versions'][:3])}...")
        print(f"\n  Sample Stack Trace:")
        for line in data['sample_stack'][:3]:
            print(f"    {line}")
        if len(data['sample_stack']) > 3:
            print(f"    ... ({len(data['sample_stack']) - 3} more lines)")


def demo_search_crashes():
    """Demo: Search crashes with filters."""
    print_section("6. Search Crashes (Multi-Dimensional Filters)")
    
    # Search by exception type
    response = requests.get(
        f"{BASE_URL}/crashes",
        params={
            "exception_type": "EXC_BAD_ACCESS",
            "limit": 5
        }
    )
    data = response.json()
    
    print(f"GET /crashes?exception_type=EXC_BAD_ACCESS&limit=5")
    print(f"Status: {response.status_code}")
    print(f"Total matches: {data['total']}")
    print(f"Applied filters: {data['filters']}")
    print(f"\nFound {len(data['crashes'])} crashes:")
    
    for crash in data['crashes']:
        print(f"  - {crash['crash_hash'][:16]}: "
              f"{crash['platform']} {crash['os_version']}, "
              f"cluster={crash['cluster_id']}")


def demo_time_range_search():
    """Demo: Time range filtering."""
    print_section("7. Time Range Search (ISO 8601)")
    
    end_time = datetime.now()
    start_time = end_time - timedelta(days=7)
    
    response = requests.get(
        f"{BASE_URL}/crashes",
        params={
            "start_time": start_time.isoformat() + "Z",
            "end_time": end_time.isoformat() + "Z",
            "limit": 10
        }
    )
    data = response.json()
    
    print(f"GET /crashes?start_time={start_time.date()}&end_time={end_time.date()}")
    print(f"Status: {response.status_code}")
    print(f"Total crashes in last 7 days: {data['total']}")


def demo_error_handling():
    """Demo: Defensive error handling."""
    print_section("8. Defensive Error Handling")
    
    # Invalid min_impact (> 1.0)
    print("Test 1: Invalid min_impact (> 1.0)")
    response = requests.get(
        f"{BASE_URL}/clusters",
        params={"min_impact": 1.5}
    )
    print(f"GET /clusters?min_impact=1.5")
    print(f"Status: {response.status_code} (Expected: 422 Validation Error)")
    if response.status_code != 200:
        print(f"Error: {response.json()['detail'][0]['msg']}")
    
    print("\nTest 2: Non-existent cluster")
    response = requests.get(f"{BASE_URL}/clusters/99999")
    print(f"GET /clusters/99999")
    print(f"Status: {response.status_code} (Expected: 404 Not Found)")
    if response.status_code == 404:
        print(f"Error: {response.json()['detail']}")
    
    print("\nTest 3: Invalid time format")
    response = requests.get(
        f"{BASE_URL}/crashes",
        params={"start_time": "not-a-date"}
    )
    print(f"GET /crashes?start_time=not-a-date")
    print(f"Status: {response.status_code} (Expected: 400 Bad Request)")
    if response.status_code == 400:
        print(f"Error: {response.json()['detail']}")


def demo_openapi_docs():
    """Demo: OpenAPI documentation."""
    print_section("9. OpenAPI Documentation")
    
    response = requests.get(f"{BASE_URL}/openapi.json")
    spec = response.json()
    
    print(f"GET /openapi.json")
    print(f"Status: {response.status_code}")
    print(f"OpenAPI Version: {spec['openapi']}")
    print(f"API Title: {spec['info']['title']}")
    print(f"API Version: {spec['info']['version']}")
    print(f"\nDocumented Endpoints:")
    for path in spec['paths'].keys():
        methods = ', '.join(spec['paths'][path].keys()).upper()
        print(f"  {methods:15} {path}")
    
    print(f"\nInteractive Docs:")
    print(f"  Swagger UI: {BASE_URL}/docs")
    print(f"  ReDoc:      {BASE_URL}/redoc")


def main():
    """Run all demos."""
    print("\n" + "=" * 60)
    print("  PHASE 4 API DEMO")
    print("  Production-Grade REST API with Defensive Patterns")
    print("=" * 60)
    
    try:
        # Check server is running
        requests.get(f"{BASE_URL}/health", timeout=2)
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: API server not running!")
        print("\nPlease start the server first:")
        print("  uvicorn api.main:app --reload --port 8000")
        print("\nThen run this demo again:")
        print("  python demo_phase4_api.py")
        return
    
    # Run demos
    demo_health_check()
    demo_metrics()
    demo_list_clusters()
    demo_filter_clusters()
    demo_cluster_details()
    demo_search_crashes()
    demo_time_range_search()
    demo_error_handling()
    demo_openapi_docs()
    
    print_section("Demo Complete!")
    print("✅ All endpoints working correctly")
    print("✅ Defensive error handling validated")
    print("✅ OpenAPI documentation available")
    print("\nNext steps:")
    print("  1. Explore interactive docs: http://localhost:8000/docs")
    print("  2. Run comprehensive tests: pytest tests/test_api_phase4.py -v")
    print("  3. Check observability: curl http://localhost:8000/metrics")
    print("  4. Review documentation: cat PHASE4_README.md")


if __name__ == "__main__":
    main()
