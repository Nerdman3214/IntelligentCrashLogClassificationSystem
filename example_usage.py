#!/usr/bin/env python3
"""
Example usage of the crash log classification system.

Demonstrates parsing, clustering, and priority detection.
"""

from parser.crash_parser import CrashLogParser
from clustering.log_clusterer import LogClusterer
from clustering.priority_detector import PriorityDetector
from feature_extraction.text_features import TextFeatureExtractor


def main():
    """Run example crash log analysis."""
    print("=== Intelligent Crash Log Classification System ===\n")
    
    # Initialize components
    parser = CrashLogParser()
    clusterer = LogClusterer(algorithm="dbscan", eps=0.5, min_samples=2)
    detector = PriorityDetector(threshold_score=7.0)
    
    # Parse crash logs from file
    print("1. Parsing crash logs...")
    parsed_logs = parser.parse_file("data/crash_logs.txt")
    print(f"   Parsed {len(parsed_logs)} log entries")
    
    # Display parser metrics
    metrics = parser.get_metrics()
    print(f"\n   Parser Metrics:")
    print(f"   - Success rate: {metrics.success_rate:.1f}%")
    print(f"   - Malformed entries: {metrics.malformed_entries}")
    print(f"   - Unknown patterns: {metrics.unknown_patterns}")
    
    # Show some parsed examples
    print(f"\n2. Sample parsed logs:")
    for i, log in enumerate(parsed_logs[:3]):
        print(f"\n   Log #{i+1}:")
        print(f"   - Error Type: {log.error_type}")
        print(f"   - Severity: {log.severity}")
        print(f"   - Stack Depth: {len(log.stack_trace)}")
        print(f"   - Valid: {log.is_valid}")
    
    # Cluster similar crashes
    print(f"\n3. Clustering similar crashes...")
    labels = clusterer.fit_predict(parsed_logs)
    cluster_summary = clusterer.get_cluster_summary(parsed_logs)
    
    print(f"   Found {len(cluster_summary)} clusters")
    for cluster_id, stats in cluster_summary.items():
        if cluster_id >= 0:  # Skip noise cluster (-1)
            print(f"\n   Cluster {cluster_id}:")
            print(f"   - Size: {stats['size']} logs")
            print(f"   - Common error: {stats['most_common_error']}")
            print(f"   - Avg severity: {stats['avg_severity']}")
    
    # Detect priorities
    print(f"\n4. Detecting high-priority crashes...")
    priorities = detector.detect_priority(parsed_logs)
    high_priority = detector.get_high_priority_logs(priorities)
    
    print(f"   High-priority crashes: {len(high_priority)}")
    
    print(f"\n   Top 5 priority crashes:")
    for i, p in enumerate(priorities[:5]):
        print(f"\n   #{i+1}:")
        print(f"   - Score: {p['priority_score']:.1f}/10")
        print(f"   - Level: {p['priority_level']}")
        print(f"   - Error: {p['log'].error_type}")
        print(f"   - Reasons: {', '.join(p['reasons'][:2])}")
    
    # Demonstrate defensive handling
    print(f"\n5. Testing defensive behavior...")
    malformed_logs = [
        "This is not a valid crash log",
        "",
        "Random text with no structure",
        "\x00\x01\x02 binary data",
    ]
    
    for log in malformed_logs:
        result = parser.parse_single(log)
        print(f"   Malformed input handled: {result.is_valid}, "
              f"Errors: {len(result.parse_errors)}")
    
    print(f"\n=== Analysis Complete ===")
    print(f"\nKey Insight: System processed all logs without crashing,")
    print(f"including malformed entries - demonstrating graceful degradation.")


if __name__ == "__main__":
    main()
