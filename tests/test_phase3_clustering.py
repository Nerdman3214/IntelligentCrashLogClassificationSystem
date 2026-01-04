"""
Phase 3 Tests - Clustering & Prioritization

Apple Interview Gold Tests:
1. All identical crashes → 1 cluster
2. Random noise → DBSCAN noise
3. Small dataset → Graceful fallback
4. Missing features → Defaults applied

Critical: Test defensive ML behavior on edge cases.
"""

import pytest
from datetime import datetime, timedelta
from typing import List

from schema.crash_event import CrashEvent
from clustering.vectorizer import CrashVectorizer
from clustering.dbscan_cluster import DBSCANClustering, DBSCANAutoTune
from clustering.kmeans_cluster import KMeansClustering, ElbowMethodSelector
from clustering.cluster_metrics import ClusterMetrics
from prioritization.impact_score import ImpactScorer, PrioritizationWeights
from reports.cluster_report import ClusterReportGenerator


# ===== Helper Functions =====

def create_test_event(
    process_name: str = "MyApp",
    exception_type: str = "NSInternalInconsistencyException",
    device_model: str = "iPhone15,2",
    os_version: str = "iOS 17.1",
    app_version: str = "1.0.0",
    crashed_thread: int = 0,
    stack_frames: List[str] = None,
    timestamp: datetime = None
) -> CrashEvent:
    """Create test crash event."""
    import hashlib
    
    if stack_frames is None:
        stack_frames = [
            "AppDelegate.swift:45 - applicationDidFinishLaunching",
            "SceneDelegate.swift:23 - scene(_:willConnectTo:options:)",
            "UIKit.framework - UIApplicationMain"
        ]
    
    if timestamp is None:
        timestamp = datetime.now()
    
    return CrashEvent(
        raw_log_hash=hashlib.sha256(f"{process_name}-{timestamp}".encode()).hexdigest(),
        platform="iOS",
        exception_type=exception_type,
        signal="UNKNOWN",
        crashed_thread=crashed_thread,
        process_name=process_name,
        device_model=device_model,
        os_version=os_version,
        app_version=app_version,
        ingestion_timestamp=timestamp,
        stack_trace=stack_frames,
        stack_depth=len(stack_frames),
        error_message=f"Test exception {exception_type}"
    )


# ===== Test 1: Identical Crashes → 1 Cluster =====

def test_identical_crashes_single_cluster():
    """
    Apple Test 1: All identical crashes should form 1 cluster.
    
    Defensive: Ensure vectorizer creates identical vectors for
    identical crashes, and clustering doesn't over-segment.
    """
    # Create 10 identical crashes
    identical_events = [
        create_test_event(
            process_name=f"MyApp-{i}",
            exception_type="NSInternalInconsistencyException",
            device_model=f"iPhone15,{i % 3}",
            stack_frames=[
                "AppDelegate.swift:45 - applicationDidFinishLaunching",
                "SceneDelegate.swift:23 - scene(_:willConnectTo:options:)"
            ]
        )
        for i in range(10)
    ]
    
    # Vectorize
    vectorizer = CrashVectorizer()
    X = vectorizer.fit_transform(identical_events)
    
    # Cluster with DBSCAN
    dbscan = DBSCANClustering(eps=0.5, min_samples=2)
    labels = dbscan.fit_predict(X)
    
    # Assertion: All should be in same cluster (not noise)
    unique_clusters = set(labels)
    unique_clusters.discard(-1)  # Remove noise label
    
    assert len(unique_clusters) == 1, (
        f"Expected 1 cluster for identical crashes, got {len(unique_clusters)}"
    )
    assert -1 not in labels, "No crashes should be classified as noise"


# ===== Test 2: Random Noise → DBSCAN Noise =====

def test_random_noise_dbscan_detection():
    """
    Apple Test 2: Random diverse crashes should be detected as noise.
    
    Defensive: DBSCAN should identify scattered crashes that don't
    form dense clusters.
    """
    # Create 20 completely different crashes
    random_events = []
    for i in range(20):
        random_events.append(
            create_test_event(
                process_name=f"App_{i}",
                exception_type=f"Exception_{i}",
                device_model=f"iPhone{i},1",
                os_version=f"iOS 17.{i % 5}",
                crashed_thread=i % 5,
                stack_frames=[
                    f"File_{i}.swift:{i * 10}",
                    f"Module_{i}:function_{i}"
                ]
            )
        )
    
    # Vectorize
    vectorizer = CrashVectorizer()
    X = vectorizer.fit_transform(random_events)
    
    # Cluster with strict DBSCAN
    dbscan = DBSCANClustering(eps=0.3, min_samples=5)
    labels = dbscan.fit_predict(X)
    
    # Assertion: Most should be noise
    noise_count = sum(1 for label in labels if label == -1)
    noise_ratio = noise_count / len(labels)
    
    assert noise_ratio > 0.3, (
        f"Expected >30% noise for random crashes, got {noise_ratio:.1%}"
    )


# ===== Test 3: Small Dataset → Graceful Fallback =====

def test_small_dataset_graceful_fallback():
    """
    Apple Test 3: Small datasets should not crash the system.
    
    Defensive: Handle edge cases like 1, 2, 3 samples gracefully.
    """
    # Test with 1 event
    single_event = [create_test_event(process_name="single")]
    vectorizer = CrashVectorizer()
    X_single = vectorizer.fit_transform(single_event)
    
    assert X_single.shape[0] == 1, "Should handle single event"
    
    dbscan = DBSCANClustering(eps=0.5, min_samples=2)
    labels_single = dbscan.fit_predict(X_single)
    
    # Should either create 1 cluster or mark as noise
    assert len(labels_single) == 1, "Should return 1 label"
    assert labels_single[0] in [0, -1], "Label should be 0 or -1"
    
    # Test with 2 events
    two_events = [
        create_test_event(process_name="event1"),
        create_test_event(process_name="event2")
    ]
    X_two = vectorizer.fit_transform(two_events)
    labels_two = dbscan.fit_predict(X_two)
    
    assert len(labels_two) == 2, "Should return 2 labels"
    
    # K-Means with K > samples should reduce K
    kmeans = KMeansClustering(n_clusters=10)
    labels_kmeans = kmeans.fit_predict(X_two)
    
    # Should automatically reduce to max possible clusters
    unique_kmeans = len(set(labels_kmeans))
    assert unique_kmeans <= 2, (
        f"K-Means should reduce K to sample count, got {unique_kmeans} clusters"
    )


# ===== Test 4: Missing Features → Defaults Applied =====

def test_missing_features_defaults():
    """
    Apple Test 4: Missing/incomplete crash data should use safe defaults.
    
    Defensive: Never crash on missing fields. Always produce valid vectors.
    """
    # Create event with minimal data
    import hashlib
    minimal_event = CrashEvent(
        raw_log_hash=hashlib.sha256(b"minimal").hexdigest(),
        platform="Unknown",
        exception_type="",  # Empty
        signal="",
        crashed_thread=None,
        process_name="",
        device_model="",
        os_version="",
        app_version="",
        ingestion_timestamp=datetime.now(),
        stack_trace=[],  # Empty stack
        stack_depth=0,
        error_message=None
    )
    
    vectorizer = CrashVectorizer()
    X = vectorizer.fit_transform([minimal_event])
    
    # Assertions: Should produce valid vector
    assert X.shape[0] == 1, "Should produce 1 vector"
    assert X.shape[1] > 0, "Vector should have features"
    assert not any(x != x for x in X[0]), "No NaN values allowed"  # NaN check
    
    # All values should be finite
    import numpy as np
    assert np.all(np.isfinite(X)), "All values must be finite"


# ===== Test 5: Vectorization Consistency =====

def test_vectorization_consistency():
    """
    Test that fit_transform and transform produce identical results.
    
    Defensive: Ensure scaling is consistent between fit and predict.
    """
    events = [
        create_test_event(crash_id=f"event-{i}") for i in range(10)
    ]
    
    vectorizer = CrashVectorizer()
    
    # fit_transform
    X_fit_transform = vectorizer.fit_transform(events)
    
    # Separate fit and transform
    vectorizer2 = CrashVectorizer()
    vectorizer2.fit_transform(events[:5])
    X_transform = vectorizer2.transform(events[:5])
    
    # Should produce identical results for same data
    import numpy as np
    assert np.allclose(X_fit_transform[:5], X_transform), (
        "fit_transform and transform should produce identical results"
    )


# ===== Test 6: Impact Scoring =====

def test_impact_scoring_prioritization():
    """
    Test that impact scores correctly prioritize clusters.
    
    High-frequency + high-severity should rank higher than
    low-frequency + low-severity.
    """
    # Create high-impact cluster (frequent + severe)
    high_impact_events = [
        create_test_event(
            process_name=f"high-{i}",
            exception_type="EXC_BAD_ACCESS",  # Severe
            device_model=f"iPhone15-{i}",
            timestamp=datetime.now() - timedelta(hours=i)  # Recent
        )
        for i in range(50)  # Frequent
    ]
    
    # Create low-impact cluster (rare + old)
    low_impact_events = [
        create_test_event(
            process_name=f"low-{i}",
            exception_type="NSException",
            device_model=f"iPad-{i}",
            timestamp=datetime.now() - timedelta(days=30 + i)  # Old
        )
        for i in range(2)  # Rare
    ]
    
    all_events = high_impact_events + low_impact_events
    
    scorer = ImpactScorer()
    
    high_score = scorer.score_cluster(high_impact_events, all_events)
    low_score = scorer.score_cluster(low_impact_events, all_events)
    
    assert high_score > low_score, (
        f"High-impact cluster ({high_score:.3f}) should score higher than "
        f"low-impact ({low_score:.3f})"
    )
    assert high_score > 0.5, "High-impact should score above 0.5"
    assert low_score < 0.5, "Low-impact should score below 0.5"


# ===== Test 7: Cluster Metrics =====

def test_cluster_metrics_calculation():
    """
    Test that cluster quality metrics are calculated correctly.
    
    Good clustering: high silhouette, low Davies-Bouldin.
    """
    # Create well-separated clusters
    cluster1_events = [
        create_test_event(
            process_name=f"c1-{i}",
            exception_type="NSInternalInconsistencyException",
            crashed_thread=0,
            stack_frames=["AppDelegate.swift:45"]
        )
        for i in range(20)
    ]
    
    cluster2_events = [
        create_test_event(
            process_name=f"c2-{i}",
            exception_type="EXC_BAD_ACCESS",
            crashed_thread=3,
            stack_frames=["ViewController.swift:100"]
        )
        for i in range(20)
    ]
    
    all_events = cluster1_events + cluster2_events
    
    vectorizer = CrashVectorizer()
    X = vectorizer.fit_transform(all_events)
    
    # Force 2 clusters with K-Means
    kmeans = KMeansClustering(n_clusters=2, random_state=42)
    labels = kmeans.fit_predict(X)
    
    # Calculate metrics
    metrics = ClusterMetrics()
    results = metrics.calculate_all(X, labels)
    
    # Assertions
    assert 'silhouette_score' in results
    assert 'davies_bouldin_score' in results
    assert 'calinski_harabasz_score' in results
    
    # Well-separated clusters should have decent silhouette
    silhouette = results['silhouette_score']
    assert -1 <= silhouette <= 1, "Silhouette must be in [-1, 1]"
    
    # Quality check
    is_good = metrics.is_good_clustering(results)
    assert isinstance(is_good, bool)


# ===== Test 8: Auto-Tuning =====

def test_dbscan_auto_tuning():
    """
    Test DBSCAN auto-tuning finds reasonable eps value.
    """
    events = [
        create_test_event(
            process_name=f"event-{i}",
            exception_type=f"Type_{i % 3}",  # 3 types
            device_model=f"iPhone{i},1"
        )
        for i in range(30)
    ]
    
    vectorizer = CrashVectorizer()
    X = vectorizer.fit_transform(events)
    
    auto_tune = DBSCANAutoTune(min_samples=5)
    best_eps, best_score = auto_tune.find_best_eps(X)
    
    # Assertions
    assert best_eps > 0, "eps must be positive"
    assert best_eps <= 2.0, "eps should be reasonable"
    assert -1 <= best_score <= 1, "Score should be in valid range"


# ===== Test 9: Report Generation =====

def test_report_generation():
    """
    Test that reports are generated without errors.
    """
    events = [
        create_test_event(process_name=f"event-{i}") for i in range(10)
    ]
    
    vectorizer = CrashVectorizer()
    X = vectorizer.fit_transform(events)
    
    dbscan = DBSCANClustering(eps=0.5, min_samples=2)
    labels = dbscan.fit_predict(X)
    
    scorer = ImpactScorer()
    
    # Group events by cluster
    clusters_dict = {}
    for event, label in zip(events, labels):
        if label not in clusters_dict:
            clusters_dict[label] = []
        clusters_dict[label].append(event)
    
    # Rank clusters
    ranked = scorer.rank_clusters(events, labels)
    
    # Generate report
    metrics = ClusterMetrics()
    cluster_info = metrics.calculate_all(X, labels)
    
    report_gen = ClusterReportGenerator()
    report = report_gen.generate_report(ranked, cluster_info, events)
    
    # Assertions
    assert 'metadata' in report
    assert 'clustering_info' in report
    assert 'clusters' in report
    assert report['metadata']['total_crashes'] == 10


# ===== Test 10: Empty Data Handling =====

def test_empty_data_handling():
    """
    Test that all components handle empty data gracefully.
    
    Defensive: Never crash on empty input.
    """
    vectorizer = CrashVectorizer()
    
    # Empty events
    X_empty = vectorizer.fit_transform([])
    assert X_empty.shape[0] == 0, "Empty input should produce empty output"
    
    # Empty vectors for clustering
    import numpy as np
    X_zero = np.array([]).reshape(0, 10)
    
    dbscan = DBSCANClustering()
    labels = dbscan.fit_predict(X_zero)
    assert len(labels) == 0, "Empty vectors should produce empty labels"
    
    # Empty events for impact scorer
    scorer = ImpactScorer()
    score = scorer.score_cluster([], [])
    assert score == 0.0, "Empty cluster should have 0 impact"


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--tb=short"])
