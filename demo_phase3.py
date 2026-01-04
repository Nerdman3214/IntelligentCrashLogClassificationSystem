#!/usr/bin/env python3
"""
Phase 3 Demo - Crash Clustering & Prioritization

End-to-end demonstration of unsupervised ML crash analysis.

Pipeline:
1. Load crash events (from Phase 2 features or synthetic data)
2. Vectorize crashes → numerical features
3. Apply DBSCAN clustering
4. Calculate cluster quality metrics
5. Score clusters by impact
6. Generate engineer-ready reports

Apple Interview Gold:
"Show me the full ML pipeline from raw data to actionable insights."
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import List
import json

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from schema.crash_event import CrashEvent
from clustering.vectorizer import CrashVectorizer
from clustering.dbscan_cluster import DBSCANClustering, DBSCANAutoTune
from clustering.kmeans_cluster import KMeansClustering
from clustering.cluster_metrics import ClusterMetrics
from prioritization.impact_score import ImpactScorer
from reports.cluster_report import ClusterReportGenerator


def generate_synthetic_crashes() -> List[CrashEvent]:
    """
    Generate synthetic crash data for demonstration.
    
    Simulates 3 distinct crash types:
    1. Launch crashes (high severity, recent)
    2. Memory leaks (frequent, diverse devices)
    3. UI crashes (moderate, older)
    """
    import hashlib
    
    events = []
    base_time = datetime.now()
    
    # Cluster 1: Launch Crashes (30 crashes, recent, severe)
    print("Generating Cluster 1: Launch Crashes (high priority)...")
    for i in range(30):
        events.append(CrashEvent(
            raw_log_hash=hashlib.sha256(f"launch-{i}".encode()).hexdigest(),
            platform="iOS",
            exception_type="EXC_BAD_ACCESS",
            signal="SIGSEGV",
            crashed_thread=0,
            process_name="MyApp",
            device_model=f"iPhone15,{i % 3}",
            os_version=f"iOS 17.{i % 3}",
            app_version="2.5.0",
            ingestion_timestamp=base_time - timedelta(hours=i),
            stack_trace=[
                "AppDelegate.swift:67 - applicationDidFinishLaunching",
                "CoreDataManager.swift:34 - initializePersistentContainer",
                "Foundation - NSPersistentStoreCoordinator.addPersistentStore"
            ],
            stack_depth=3,
            error_message="SIGSEGV at 0x0000000000000000"
        ))
    
    # Cluster 2: Memory Leaks (50 crashes, diverse devices, moderate age)
    print("Generating Cluster 2: Memory Leaks (moderate priority)...")
    for i in range(50):
        events.append(CrashEvent(
            raw_log_hash=hashlib.sha256(f"memory-{i}".encode()).hexdigest(),
            platform="iOS",
            exception_type="NSInternalInconsistencyException",
            signal="UNKNOWN",
            crashed_thread=3,
            process_name="MyApp",
            device_model=f"iPhone{12 + (i % 4)},1",
            os_version=f"iOS 17.{i % 5}",
            app_version="2.5.0",
            ingestion_timestamp=base_time - timedelta(days=i % 7),
            stack_trace=[
                "ImageProcessor.swift:156 - processLargeImage",
                "CacheManager.swift:89 - storeImage",
                "UIKit - UIImage.jpegData"
            ],
            stack_depth=3,
            error_message="Failed to allocate memory"
        ))
    
    # Cluster 3: UI Crashes (15 crashes, older, low severity)
    print("Generating Cluster 3: UI Crashes (low priority)...")
    for i in range(15):
        events.append(CrashEvent(
            raw_log_hash=hashlib.sha256(f"ui-{i}".encode()).hexdigest(),
            platform="iOS",
            exception_type="NSRangeException",
            signal="UNKNOWN",
            crashed_thread=0,
            process_name="MyApp",
            device_model="iPad13,8",
            os_version="iOS 16.4",
            app_version="2.4.0",  # Older version
            ingestion_timestamp=base_time - timedelta(days=20 + i),
            stack_trace=[
                "TableViewController.swift:234 - didSelectRowAt",
                "DataSource.swift:45 - itemAtIndex",
                "UIKit - UITableView.reloadData"
            ],
            stack_depth=3,
            error_message="Index out of bounds"
        ))
    
    # Add some noise (10 random crashes)
    print("Generating noise: Random crashes...")
    for i in range(10):
        events.append(CrashEvent(
            raw_log_hash=hashlib.sha256(f"noise-{i}".encode()).hexdigest(),
            platform="iOS",
            exception_type=f"RandomException_{i}",
            signal="UNKNOWN",
            crashed_thread=i % 5,
            process_name="MyApp",
            device_model=f"noise-device-{i}",
            os_version=f"iOS {15 + (i % 3)}.0",
            app_version=f"2.{i}.0",
            ingestion_timestamp=base_time - timedelta(days=30 + i),
            stack_trace=[f"RandomFile{i}.swift:{i * 100}"],
            stack_depth=1,
            error_message=f"Random error {i}"
        ))
    
    print(f"\n✅ Generated {len(events)} synthetic crashes\n")
    return events


def main():
    """Run Phase 3 demonstration."""
    print("=" * 70)
    print("PHASE 3 DEMO: Crash Clustering & Prioritization")
    print("=" * 70)
    print()
    
    # Step 1: Generate synthetic data
    print("📥 STEP 1: Load Crash Events")
    print("-" * 70)
    events = generate_synthetic_crashes()
    print(f"Loaded {len(events)} crash events")
    print()
    
    # Step 2: Vectorization
    print("🔢 STEP 2: Feature Vectorization")
    print("-" * 70)
    print("Converting crash events to numerical vectors...")
    vectorizer = CrashVectorizer()
    X = vectorizer.fit_transform(events)
    print(f"Created feature matrix: {X.shape[0]} samples × {X.shape[1]} features")
    print(f"Features: stack_hash, frequency, severity, launch_crash, "
          f"diversity, os_entropy, recency, main_thread, stack_depth, platform_code")
    print()
    
    # Step 3: Clustering (try DBSCAN with auto-tuning)
    print("🎯 STEP 3: Clustering Analysis")
    print("-" * 70)
    
    # Option A: Auto-tune DBSCAN
    print("Option A: DBSCAN with Auto-Tuning...")
    auto_tune = DBSCANAutoTune(min_samples=5)
    best_eps, best_score = auto_tune.find_best_eps(X)
    print(f"  Best eps: {best_eps:.3f} (silhouette: {best_score:.3f})")
    
    dbscan = DBSCANClustering(eps=best_eps, min_samples=5)
    labels_dbscan = dbscan.fit_predict(X)
    dbscan_info = dbscan.get_cluster_info()
    print(f"  Found {dbscan_info['n_clusters']} clusters "
          f"(noise: {dbscan_info['noise_count']} / {len(labels_dbscan)})")
    
    # Option B: K-Means
    print("\nOption B: K-Means Clustering...")
    kmeans = KMeansClustering(n_clusters=3, random_state=42)
    labels_kmeans = kmeans.fit_predict(X)
    print(f"  K-Means with K=3 completed")
    
    # Choose best algorithm
    print("\nSelecting best algorithm...")
    metrics = ClusterMetrics()
    
    metrics_dbscan = metrics.calculate_all(X, labels_dbscan)
    metrics_kmeans = metrics.calculate_all(X, labels_kmeans)
    
    print(f"  DBSCAN: silhouette={metrics_dbscan['silhouette_score']:.3f}")
    print(f"  K-Means: silhouette={metrics_kmeans['silhouette_score']:.3f}")
    
    # Use DBSCAN results (preferred for crash logs)
    labels = labels_dbscan
    clustering_metrics = metrics_dbscan
    clustering_metrics['algorithm'] = 'DBSCAN'
    print(f"\n✅ Using DBSCAN (better for noisy crash data)")
    print()
    
    # Step 4: Cluster Quality Metrics
    print("📊 STEP 4: Cluster Quality Assessment")
    print("-" * 70)
    quality_summary = metrics.get_quality_summary(clustering_metrics)
    for line in quality_summary.split('\n'):
        print(f"  {line}")
    
    is_good = metrics.is_good_clustering(clustering_metrics)
    print(f"\n  Overall Quality: {'✅ GOOD' if is_good else '⚠️  NEEDS IMPROVEMENT'}")
    print()
    
    # Step 5: Impact Scoring & Prioritization
    print("🎯 STEP 5: Impact Scoring & Prioritization")
    print("-" * 70)
    
    # Group events by cluster
    clusters_dict = {}
    for event, label in zip(events, labels):
        if label not in clusters_dict:
            clusters_dict[label] = []
        clusters_dict[label].append(event)
    
    # Score and rank clusters
    scorer = ImpactScorer()
    ranked_clusters = []
    
    for cluster_id, cluster_events in clusters_dict.items():
        if cluster_id == -1:
            print(f"  Cluster {cluster_id} (NOISE): "
                  f"{len(cluster_events)} crashes - SKIPPED")
            continue
        
        impact = scorer.score_cluster(cluster_events, events)
        summary = scorer._create_cluster_summary(
            cluster_id, cluster_events, impact
        )
        ranked_clusters.append(summary)
        
        print(f"  Cluster {cluster_id}: Impact={impact:.3f}, "
              f"Crashes={len(cluster_events)}")
    
    # Sort by impact
    ranked_clusters.sort(key=lambda x: x['impact_score'], reverse=True)
    print(f"\n✅ Ranked {len(ranked_clusters)} clusters by impact")
    print()
    
    # Step 6: Report Generation
    print("📄 STEP 6: Generate Reports")
    print("-" * 70)
    
    report_gen = ClusterReportGenerator()
    report = report_gen.generate_report(
        ranked_clusters,
        clustering_metrics,
        events
    )
    
    # Save JSON report
    output_path = "reports/cluster_summary.json"
    report_gen.save_json(output_path)
    print(f"  Saved JSON report: {output_path}")
    
    # Save bug tracker export
    bug_reports = report_gen.export_to_bug_tracker_format()
    with open("reports/bug_tracker_export.json", 'w') as f:
        json.dump(bug_reports, f, indent=2)
    print(f"  Saved bug tracker export: reports/bug_tracker_export.json")
    print()
    
    # Print console summary
    print("=" * 70)
    report_gen.print_summary()
    
    # Highlight top priority
    if ranked_clusters:
        top = ranked_clusters[0]
        print("\n🔥 TOP PRIORITY RECOMMENDATION:")
        print(f"   Fix Cluster #{top['cluster_id']} first:")
        print(f"   - Impact Score: {top['impact_score']:.3f}")
        print(f"   - Affects {top['affected_devices']} devices")
        print(f"   - {top['crash_count']} crashes")
        print(f"   - Exception: {top['top_exception']}")
        print()
    
    print("=" * 70)
    print("✅ Phase 3 Demo Complete!")
    print("=" * 70)
    print()
    print("Next Steps:")
    print("  1. Review reports/cluster_summary.json")
    print("  2. Review reports/bug_tracker_export.json")
    print("  3. Run tests: pytest tests/test_phase3_clustering.py -v")
    print("  4. Integrate with Phase 1 & 2 pipelines")
    print()


if __name__ == "__main__":
    main()
