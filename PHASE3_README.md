# Phase 3: Crash Clustering & Prioritization

**Unsupervised ML for Production Crash Analysis**

## Overview

Phase 3 implements intelligent crash clustering and impact-based prioritization using unsupervised machine learning. No labels required. No hand-tagging. Pure ML-driven insights.

**Goal**: Automatically group similar crashes and decide what engineers should fix first.

## Architecture

```
Raw Crashes → Feature Vectors → Clustering → Impact Scoring → Ranked Reports
     ↓              ↓               ↓              ↓               ↓
  CrashEvent   10D Vectors    DBSCAN/K-Means  Weighted Score   JSON + Console
```

## Key Components

### 1. Feature Vectorization (`clustering/vectorizer.py`)

**Purpose**: Convert crash events to numerical vectors for ML algorithms.

**Features Extracted (10 dimensions)**:
1. **stack_hash_numeric**: Hash of stack trace (0-1000000)
2. **crash_frequency**: Normalized occurrence count
3. **severity_score**: Exception severity (0-10 scale)
4. **crashed_on_launch**: Binary flag
5. **device_diversity**: Unique device count
6. **os_version_entropy**: OS version distribution
7. **days_since_first**: Recency metric
8. **is_main_thread**: Main thread crash flag
9. **stack_depth**: Stack trace depth
10. **platform_code**: Platform numeric encoding

**Scaling**: StandardScaler ensures proper distance metrics for K-Means/DBSCAN.

**Example**:
```python
from clustering.vectorizer import CrashVectorizer

vectorizer = CrashVectorizer()
X = vectorizer.fit_transform(crash_events)
# X.shape: (n_crashes, 10)
```

### 2. DBSCAN Clustering (`clustering/dbscan_cluster.py`)

**Why DBSCAN?**
- Finds natural groupings (no need to predefine K)
- Handles noise (random crashes)
- Works with arbitrary-shaped clusters
- Apple preference: "Real crash data is messy"

**Parameters**:
- `eps`: Maximum distance between points (default: 0.5)
- `min_samples`: Minimum cluster size (default: 5)

**Auto-Tuning**: `DBSCANAutoTune` tries multiple eps values and picks best by silhouette score.

**Example**:
```python
from clustering.dbscan_cluster import DBSCANClustering, DBSCANAutoTune

# Option A: Manual
dbscan = DBSCANClustering(eps=0.5, min_samples=5)
labels = dbscan.fit_predict(X)

# Option B: Auto-tune
auto_tune = DBSCANAutoTune(min_samples=5)
best_eps, score = auto_tune.find_best_eps(X)
dbscan = DBSCANClustering(eps=best_eps, min_samples=5)
```

### 3. K-Means Clustering (`clustering/kmeans_cluster.py`)

**When to use K-Means**:
- You know roughly how many crash types to expect
- Prefer spherical clusters
- Need fast computation

**Parameters**:
- `n_clusters`: Number of clusters (K)
- `random_state`: Reproducibility (default: 42)

**Elbow Method**: `ElbowMethodSelector` tries K=2..10 and finds optimal K.

**Example**:
```python
from clustering.kmeans_cluster import KMeansClustering, ElbowMethodSelector

# Option A: Known K
kmeans = KMeansClustering(n_clusters=5)
labels = kmeans.fit_predict(X)

# Option B: Find optimal K
selector = ElbowMethodSelector()
best_k = selector.find_optimal_k(X)
kmeans = KMeansClustering(n_clusters=best_k)
```

### 4. Cluster Quality Metrics (`clustering/cluster_metrics.py`)

**No ground truth labels? No problem.**

**Intrinsic Metrics**:
- **Silhouette Score** (-1 to 1, higher = better): Measures cluster cohesion
- **Davies-Bouldin Index** (lower = better): Cluster similarity measure
- **Calinski-Harabasz Score** (higher = better): Variance ratio criterion

**Distribution Metrics**:
- Cluster size statistics (min, max, mean, std)
- Imbalance ratio (largest / smallest cluster)
- Noise metrics (DBSCAN only)

**Quality Heuristic**:
```python
is_good = (
    silhouette > 0.5 and
    noise_ratio < 0.3 and
    n_clusters >= 2
)
```

**Example**:
```python
from clustering.cluster_metrics import ClusterMetrics

metrics = ClusterMetrics()
results = metrics.calculate_all(X, labels)
print(metrics.get_quality_summary(results))

if metrics.is_good_clustering(results):
    print("✅ Clustering quality is good!")
```

### 5. Impact Scoring (`prioritization/impact_score.py`)

**Formula**:
```
Impact = w1·frequency + w2·severity + w3·device_diversity + w4·recency
```

**Default Weights**:
- `frequency`: 0.35 (35%)
- `severity`: 0.30 (30%)
- `device_diversity`: 0.20 (20%)
- `recency`: 0.15 (15%)

**Components**:
1. **Frequency Score**: cluster_size / total_crashes
2. **Severity Score**: Average severity (normalized)
3. **Diversity Score**: Unique devices / 100
4. **Recency Score**: Time decay (24hrs=1.0, 7days=0.7, 30days=0.3)

**Pre-release vs Post-release**:
- Pre-release: Higher severity weight (0.50)
- Post-release: Higher frequency weight (0.50)

**Example**:
```python
from prioritization.impact_score import ImpactScorer, create_prerelease_scorer

scorer = ImpactScorer()  # Default weights
impact = scorer.score_cluster(cluster_events, all_events)

# Pre-release: prioritize severity
prerelease_scorer = create_prerelease_scorer()
```

### 6. Report Generation (`reports/cluster_report.py`)

**Outputs**:
- **JSON Report**: `cluster_summary.json` (programmatic)
- **Console Summary**: Human-readable
- **Bug Tracker Export**: Jira/GitHub Issues format

**Report Structure**:
```json
{
  "metadata": {
    "total_crashes": 105,
    "generation_time": "2024-01-15T10:30:00Z"
  },
  "clustering_info": {
    "algorithm": "DBSCAN",
    "n_clusters": 3,
    "silhouette_score": 0.678
  },
  "clusters": [
    {
      "cluster_id": 0,
      "impact_score": 0.847,
      "crash_count": 50,
      "affected_devices": 45,
      "top_exception": "EXC_BAD_ACCESS",
      "first_seen": "2024-01-14",
      "last_seen": "2024-01-15",
      "sample_stack": ["..."]
    }
  ]
}
```

## Defensive Engineering

**Edge Cases Handled**:
1. ✅ Empty data → Empty output (no crash)
2. ✅ Single sample → Single cluster or noise
3. ✅ Missing features → Safe defaults (0, empty, unknown)
4. ✅ K > n_samples → Auto-reduce K
5. ✅ All noise (DBSCAN) → Fallback to cluster 0
6. ✅ NaN/Inf values → Clipped to valid range

**Example**:
```python
# Never crashes, even with bad input
vectorizer = CrashVectorizer()
X = vectorizer.fit_transform([])  # Empty
# Result: X.shape = (0, 10)

dbscan = DBSCANClustering()
labels = dbscan.fit_predict(X)  # Empty vectors
# Result: labels = []
```

## Usage

### Quick Start

```python
from clustering.vectorizer import CrashVectorizer
from clustering.dbscan_cluster import DBSCANClustering
from clustering.cluster_metrics import ClusterMetrics
from prioritization.impact_score import ImpactScorer
from reports.cluster_report import ClusterReportGenerator

# 1. Load crash events (from Phase 1/2)
events = load_crash_events()

# 2. Vectorize
vectorizer = CrashVectorizer()
X = vectorizer.fit_transform(events)

# 3. Cluster
dbscan = DBSCANClustering(eps=0.5, min_samples=5)
labels = dbscan.fit_predict(X)

# 4. Calculate metrics
metrics = ClusterMetrics()
cluster_info = metrics.calculate_all(X, labels)

# 5. Score & rank
scorer = ImpactScorer()
ranked_clusters = scorer.rank_clusters(events, labels)

# 6. Generate report
report_gen = ClusterReportGenerator()
report = report_gen.generate_report(ranked_clusters, cluster_info, events)
report_gen.save_json("reports/cluster_summary.json")
report_gen.print_summary()
```

### Run Demo

```bash
python demo_phase3.py
```

**Output**:
- Console summary with top clusters
- `reports/cluster_summary.json`
- `reports/bug_tracker_export.json`

### Run Tests

```bash
pytest tests/test_phase3_clustering.py -v
```

**Test Coverage**:
1. ✅ Identical crashes → 1 cluster
2. ✅ Random noise → DBSCAN noise detection
3. ✅ Small dataset → Graceful fallback
4. ✅ Missing features → Safe defaults
5. ✅ Vectorization consistency
6. ✅ Impact scoring prioritization
7. ✅ Cluster metrics calculation
8. ✅ DBSCAN auto-tuning
9. ✅ Report generation
10. ✅ Empty data handling

## Dependencies

```txt
scikit-learn>=1.3.0  # KMeans, DBSCAN, StandardScaler, metrics
numpy>=1.24.0        # Numerical operations
```

Install:
```bash
pip install scikit-learn numpy
```

## Algorithm Selection Guide

| Scenario | Algorithm | Why |
|----------|-----------|-----|
| Unknown crash types | DBSCAN | Finds natural groups, handles noise |
| Known K crash types | K-Means | Fast, simple, good for spherical clusters |
| Noisy production data | DBSCAN | Robust to outliers |
| Pre-release testing | K-Means | Cleaner data, known categories |
| Large dataset (>10k) | K-Means | More scalable |
| Small dataset (<100) | DBSCAN | Better for irregular shapes |

## Performance

**Vectorization**: O(n) where n = number of crashes
**DBSCAN**: O(n log n) average
**K-Means**: O(n · k · i) where k = clusters, i = iterations
**Impact Scoring**: O(n) per cluster

**Benchmark** (on 1000 crashes):
- Vectorization: ~50ms
- DBSCAN: ~100ms
- K-Means (K=5): ~80ms
- Impact scoring: ~20ms
- Total: ~250ms

## Tuning Guide

### DBSCAN Parameters

**eps (epsilon)**:
- Too small → Everything is noise
- Too large → All crashes in 1 cluster
- Recommended: Start with 0.5, use auto-tuning

**min_samples**:
- Too small → Too many tiny clusters
- Too large → Too much noise
- Recommended: 5 for general use, 2-3 for small datasets

### Impact Weights

**Pre-release** (find critical bugs before launch):
```python
weights = PrioritizationWeights(
    frequency=0.20,
    severity=0.50,  # ← Higher
    device_diversity=0.15,
    recency=0.15
)
```

**Post-release** (fix widespread issues):
```python
weights = PrioritizationWeights(
    frequency=0.50,  # ← Higher
    severity=0.25,
    device_diversity=0.15,
    recency=0.10
)
```

## Apple Interview Tips

**What They Want to See**:
1. ✅ Understand why DBSCAN > K-Means for crash logs
2. ✅ Explain intrinsic metrics (no ground truth labels)
3. ✅ Design explainable impact formulas
4. ✅ Handle edge cases defensively
5. ✅ Think about engineer workflows (not just ML)

**Key Talking Points**:
- "DBSCAN finds natural groupings without predefined K"
- "StandardScaler critical for distance-based algorithms"
- "Impact formula is explainable to engineers"
- "Silhouette score measures cluster quality without labels"
- "Defensive: handle empty data, missing features, single samples"

**Avoid**:
- ❌ Deep learning (overkill for this problem)
- ❌ Complex ensembles (hard to explain)
- ❌ Blackbox models (engineers need transparency)
- ❌ Ignoring edge cases (production data is messy)

## Integration with Phase 1 & 2

```python
from parsers.log_parser import UniversalCrashLogParser  # Phase 1
from features.frequency_extractor import FrequencyExtractor  # Phase 2
from clustering.vectorizer import CrashVectorizer  # Phase 3

# Phase 1: Parse logs
parser = UniversalCrashLogParser()
events = [parser.parse(log) for log in raw_logs]

# Phase 2: Extract features (optional, enrichment)
freq_extractor = FrequencyExtractor()
freq_features = freq_extractor.extract_features(events)

# Phase 3: Cluster & prioritize
vectorizer = CrashVectorizer()
X = vectorizer.fit_transform(events)
# ... clustering & ranking
```

## Next Steps

- **Phase 4**: Supervised classification (if labels become available)
- **Phase 5**: Time-series forecasting (predict crash trends)
- **Phase 6**: Production deployment (FastAPI service)

## Files

```
clustering/
  __init__.py               # Module exports
  vectorizer.py             # Feature vectorization (335 lines)
  dbscan_cluster.py         # DBSCAN implementation (291 lines)
  kmeans_cluster.py         # K-Means implementation (252 lines)
  cluster_metrics.py        # Quality metrics (320 lines)

prioritization/
  __init__.py               # Module exports
  impact_score.py           # Impact scoring (384 lines)

reports/
  cluster_report.py         # Report generation (281 lines)

tests/
  test_phase3_clustering.py # Comprehensive tests (476 lines)

demo_phase3.py              # End-to-end demo (268 lines)
PHASE3_README.md            # This file
```

## License

MIT License - See LICENSE file

---

**Built with defensive engineering principles.**  
**No labels. No hand-tagging. Pure unsupervised ML.**  
**Apple-grade crash analysis.**
