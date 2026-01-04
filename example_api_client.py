#!/usr/bin/env python3
"""
Example FastAPI client demonstrating API usage.
"""

import requests
import json


API_BASE = "http://localhost:8000"


def submit_logs_example():
    """Example: Submit crash logs to the API."""
    print("=== Submitting Crash Logs ===\n")
    
    payload = {
        "logs": [
            "FATAL: NullPointerException at main.java:42",
            "ERROR: OutOfMemoryError - heap space exhausted",
            "WARNING: Low memory condition detected",
        ],
        "project_id": "demo-app"
    }
    
    response = requests.post(f"{API_BASE}/api/v1/logs", json=payload)
    
    if response.status_code == 200:
        data = response.json()
        print(f"Status: {data['status']}")
        print(f"Total logs: {data['total_logs']}")
        print(f"Successful parses: {data['successful_parses']}")
        print(f"\nFirst log details:")
        print(json.dumps(data['logs'][0], indent=2))
    else:
        print(f"Error: {response.status_code}")


def cluster_logs_example():
    """Example: Cluster similar crash logs."""
    print("\n=== Clustering Crash Logs ===\n")
    
    payload = {
        "logs": [
            "NullPointerException at app.java:42",
            "NullPointerException at main.java:156",
            "OutOfMemoryError: heap space",
            "OutOfMemoryError: allocation failed",
            "StackOverflowError in recursive call",
        ]
    }
    
    response = requests.post(f"{API_BASE}/api/v1/clusters", json=payload)
    
    if response.status_code == 200:
        data = response.json()
        print(f"Total logs: {data['total_logs']}")
        print(f"Clusters found: {data['n_clusters']}")
        print(f"Noise logs: {data['noise_count']}")
        
        print(f"\nCluster details:")
        for cluster in data['clusters']:
            print(f"\n  Cluster {cluster['cluster_id']}:")
            print(f"  - Size: {cluster['size']}")
            print(f"  - Common error: {cluster['most_common_error']}")
            print(f"  - Avg severity: {cluster['avg_severity']}")
    else:
        print(f"Error: {response.status_code}")


def prioritize_logs_example():
    """Example: Detect high-priority crash logs."""
    print("\n=== Prioritizing Crash Logs ===\n")
    
    payload = {
        "logs": [
            "INFO: Application started successfully",
            "WARNING: Low memory detected",
            "ERROR: Database connection failed",
            "FATAL: SIGSEGV Segmentation fault",
            "FATAL: OutOfMemoryError - heap exhausted",
        ]
    }
    
    response = requests.post(f"{API_BASE}/api/v1/priority", json=payload)
    
    if response.status_code == 200:
        data = response.json()
        print(f"Total logs: {data['total_logs']}")
        print(f"High priority: {data['high_priority_count']}")
        
        print(f"\nTop 3 priority logs:")
        for priority in data['priorities'][:3]:
            print(f"\n  Index {priority['index']}:")
            print(f"  - Score: {priority['priority_score']:.1f}/10")
            print(f"  - Level: {priority['priority_level']}")
            print(f"  - Error: {priority['error_type']}")
            print(f"  - Reasons: {', '.join(priority['reasons'])}")
    else:
        print(f"Error: {response.status_code}")


def health_check_example():
    """Example: Check API health."""
    print("\n=== Health Check ===\n")
    
    response = requests.get(f"{API_BASE}/api/v1/health")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Status: {data['status']}")
        print(f"Version: {data['version']}")
        print(f"\nParser Metrics:")
        print(json.dumps(data['parser_metrics'], indent=2))
    else:
        print(f"Error: {response.status_code}")


def main():
    """Run all API examples."""
    print("=== FastAPI Client Examples ===")
    print("Make sure the API server is running: python -m api.server\n")
    
    try:
        # Check health first
        health_check_example()
        
        # Run examples
        submit_logs_example()
        cluster_logs_example()
        prioritize_logs_example()
        
        print("\n=== All Examples Complete ===")
        
    except requests.exceptions.ConnectionError:
        print("\nError: Could not connect to API server.")
        print("Please start the server first: python -m api.server")


if __name__ == "__main__":
    main()
