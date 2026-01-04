# Phase 2: Feature Engineering & Statistical Signals

## Overview

Phase 2 builds on Phase 1's normalized crash events to extract meaningful statistical signals and features that help engineers:
- Identify which crashes matter most
- Detect regressions before users complain
- Prioritize engineering effort
- Prepare data for ML (future phase)

**Status**: ✅ 11/13 tests passing (85%)

## Architecture

```
Normalized Events (Phase 1)
    ↓
Feature Extractors (Strategy Pattern)
    ├── CrashFrequencyExtractor
    ├── StackSignatureExtractor  
    ├── TimeSeriesExtractor
    └── DeviceStabilityExtractor
    ↓
FeatureAggregator (Pipeline Pattern)
    ↓
Feature Vectors (JSON)
```

## Feature Extractors

### 1. Crash Frequency Features (`features/crash_frequency.py`)

**Purpose**: Count crashes across multiple dimensions for pattern detection.

**Features Extracted**:
- `total_crashes`: Total number of crash events
- `unique_processes`: Number of distinct processes that crashed
- `crashes_per_process`: Which apps crash most? (dict)
- `crashes_per_platform`: iOS vs macOS stability (dict)
- `crashes_per_os_version`: Detect regressions per OS version (dict)
- `crashes_per_day`: Time-series data for trend analysis (dict)
- `crashes_per_exception_type`: Group by exception type (dict)

**Apple Use Case**: "MyApp crashes 100x on iOS 17.1 but only 5x on 17.0 → Regression!"

**Example Output**:
```json
{
  "total_crashes": 150,
  "unique_processes": 12,
  "crashes_per_process": {
    "MyApp": 50,
    "OtherApp": 30,
    "SystemService": 25
  },
  "crashes_per_os_version": {
    "17.0": 5,
    "17.1": 100  // ← REGRESSION!
  }
}
```

### 2. Stack Signature Deduplication (`features/stack_signature.py`)

**Purpose**: Industry-standard crash deduplication via stack trace hashing.

**How It Works**:
1. Extract top N stack frames (default: 3)
2. Normalize each frame:
   - Remove memory addresses (`0x1234` → ``)
   - Remove offsets (`+0x56` → ``)
   - Keep: `library::function`
3. Combine normalized frames with exception type
4. SHA256 hash → 16-char signature

**Key Principle**: Same bug on different devices → Same signature

**Features Extracted**:
- `signatures`: List of all signatures with metadata
- `signature_counts`: Frequency of each signature
- `unique_signatures`: Number of distinct crash types
- `most_common_signature`: (signature, count) tuple

**Apple Use Case**: "1000 crashes → 5 unique bugs (995 duplicates)"

**Example**:
```
BEFORE normalization:
  Device A: "libsystem.dylib foo+0x1234 → MyApp bar+0x5678"
  Device B: "libsystem.dylib foo+0xABCD → MyApp bar+0xEF01"

AFTER normalization:
  Both → "libsystem.dylib::foo|MyApp::bar|EXC_BAD_ACCESS"
  
SHA256 hash → "a1b2c3d4e5f6g7h8" (16 chars)
```

### 3. Time-Series Stability Metrics (`features/time_series.py`)

**Purpose**: Detect regressions BEFORE users complain.

**Features Extracted**:
- `total_events`: Number of crashes in timeframe
- `time_span_days`: Total time period covered
- `mtbc_hours`: Mean Time Between Crashes (stability metric)
- `crashes_per_hour`: Crash rate
- `burst_detected`: True if sudden spike detected
- `daily_trend`: { average_per_day, std_dev, increasing }

**Defensive Programming**:
- Missing timestamps → Fallback to now
- Single crash → MTBC = infinity (no division by zero)
- Empty data → Safe defaults

**Apple Use Case**: "MTBC dropped from 72hrs to 2hrs after release → ROLLBACK!"

**Example Output**:
```json
{
  "mtbc_hours": 2.5,  // Was 72 hrs last week!
  "crashes_per_hour": 0.4,
  "burst_detected": true,
  "daily_trend": {
    "average_per_day": 50,
    "std_dev": 15.3,
    "increasing": true  // ← Problem!
  }
}
```

### 4. Severity Heuristics (`features/device_stability.py`)

**Purpose**: Rule-based severity scoring (no ML yet).

**Severity Levels**:
- `CRITICAL`: App cannot function, main thread crash, memory corruption
- `HIGH`: Major functionality broken, bad access, segfault
- `MEDIUM`: Partial functionality loss, assertion failures
- `LOW`: Minor issues, breakpoints, handled exceptions

**Scoring Rules**:
```python
score = 0
if exception_type in {"EXC_BAD_ACCESS", "EXC_CRASH"}: score += 3
if signal in {"SIGSEGV", "SIGBUS", "SIGKILL"}: score += 2
if crashed_thread == 0:  # Main thread: score += 1
if stack_depth > 20: score += 1  # Deep corruption

severity = CRITICAL if score >= 5 else HIGH if score >= 3 else MEDIUM if score >= 2 else LOW
```

**Features Extracted**:
- `severity_distribution`: Count per severity level
- `stability_by_platform`: Severity breakdown per platform
- `critical_crash_count`: Number of CRITICAL crashes
- `high_severity_processes`: Processes with multiple high-severity crashes

**Apple Use Case**: "23 critical crashes in MyApp → Stop the release!"

## Analytics Aggregation

### FeatureAggregator (`analytics/aggregations.py`)

**Purpose**: Orchestrate all extractors with fail-soft architecture.

**Key Methods**:
- `extract_all_features(events)`: Run all extractors, collect results
- `save_features(features, path)`: Export to JSON for ML
- `get_feature_summary()`: High-level statistics for engineers

**Fail-Soft Pattern**:
```python
for name, extractor in extractors.items():
    try:
        features[name] = extractor.extract(events)
    except Exception as e:
        features[name] = {'error': str(e), 'status': 'failed'}
        # Continue with other extractors!
```

**Output Structure**:
```json
{
  "metadata": {
    "total_events": 150,
    "extraction_timestamp": "2024-01-15T10:30:00"
  },
  "frequency": { ... },
  "signatures": { ... },
  "time_series": { ... },
  "stability": { ... }
}
```

### Summary Reports (`analytics/summaries.py`)

**Purpose**: Human-readable analytics for engineers.

**Functions**:
- `generate_summary_report()`: Create text summary
- `print_summary()`: Console output
- `generate_actionable_insights()`: What to do NOW

**Example Summary**:
```
======================================================================
CRASH ANALYTICS SUMMARY (Phase 2)
======================================================================

Total Crashes: 150
Unique Processes: 12

🔴 Top Crashing Processes:
  • MyApp: 50 crashes
  • OtherApp: 30 crashes
  • SystemService: 25 crashes

📱 Platform Distribution:
  • ios: 100 (66.7%)
  • macos: 50 (33.3%)

🔑 Unique Crash Signatures: 5
  Most common: a1b2c3d4e5f6g7h8 (50 occurrences)

⏱️  Mean Time Between Crashes: 2.50 hours
📊 Crash Rate: 0.4000 crashes/hour
⚠️  BURST DETECTED: Sudden spike in crashes!
📈 Trend: Crashes INCREASING

🎯 Severity Distribution:
  • CRITICAL: 23
  • HIGH: 45
  • MEDIUM: 62
  • LOW: 20

💡 ACTIONABLE INSIGHTS
----------------------------------------------------------------------
  🚨 URGENT: Investigate 23 critical crashes immediately
  ⚠️  Crash spike detected - check recent deployments
  📈 Crashes trending up - regression likely
  🎯 Focus on 'MyApp' (50 crashes)
======================================================================
```

## Usage

### Running Feature Extraction

```bash
# Run Phase 2 demo
python demo_phase2.py

# Output:
# - data/processed/feature_vectors.json (ML-ready features)
# - Console summary report
# - Actionable insights
```

### Python API

```python
from schema.crash_event import CrashEvent
from analytics.aggregations import FeatureAggregator
from analytics.summaries import print_summary

# Load or create crash events (from Phase 1)
events = [...]  # List[CrashEvent]

# Extract all features
aggregator = FeatureAggregator()
features = aggregator.extract_all_features(events)

# Display summary
print_summary(events, features)

# Save for ML
aggregator.save_features(features, "features.json")

# Get insights
from analytics.summaries import generate_actionable_insights
insights = generate_actionable_insights(features)
for insight in insights:
    print(insight)
```

### Individual Extractors

```python
from features.crash_frequency import CrashFrequencyExtractor
from features.stack_signature import StackSignatureExtractor
from features.time_series import TimeSeriesExtractor
from features.device_stability import DeviceStabilityExtractor

events = [...]  # List[CrashEvent]

# Frequency analysis
freq = CrashFrequencyExtractor()
freq_features = freq.extract(events)
print(f"Top crasher: {list(freq_features['crashes_per_process'].items())[0]}")

# Stack signatures
sig = StackSignatureExtractor(top_n_frames=3)
sig_features = sig.extract(events)
print(f"Unique bugs: {sig_features['unique_signatures']}")

# Time-series
ts = TimeSeriesExtractor()
ts_features = ts.extract(events)
print(f"MTBC: {ts_features['mtbc_hours']} hours")

# Severity
stab = DeviceStabilityExtractor()
stab_features = stab.extract(events)
print(f"Critical: {stab_features['critical_crash_count']}")
```

## Testing

### Running Tests

```bash
# All Phase 2 tests
pytest tests/test_features.py -v

# Specific test
pytest tests/test_features.py::test_single_crash_no_division_error -v

# With coverage
pytest tests/test_features.py --cov=features --cov=analytics
```

### Critical Test Cases (from requirements)

✅ **Test 1: Single Crash (No Division by Zero)**
```python
def test_single_crash_no_division_error():
    """Single crash must not cause division by zero."""
    single_crash = [create_crash_event()]
    
    ts_extractor = TimeSeriesExtractor()
    ts_features = ts_extractor.extract(single_crash)
    
    # Should NOT raise ZeroDivisionError
    assert ts_features['mtbc_hours'] == float('inf')
```

✅ **Test 2: Same Stack, Different Devices (Same Signature)**
```python
def test_same_stack_different_devices_same_signature():
    """Same bug on different devices must generate same signature."""
    crashes = [
        create_crash_event(device_model=f"device_{i}", stack_trace=same_stack)
        for i in range(3)
    ]
    
    sig_extractor = StackSignatureExtractor(top_n_frames=3)
    sig_features = sig_extractor.extract(crashes)
    
    # Should have exactly 1 unique signature
    assert sig_features['unique_signatures'] == 1
```

⚠️ **Test 3: Missing Timestamps (Fallback Logic)**
```python
def test_missing_timestamps_fallback():
    """Missing timestamps must not break time-series features."""
    crashes = [
        create_crash_event(timestamp=None),
        create_crash_event(timestamp=None),
    ]
    
    ts_extractor = TimeSeriesExtractor()
    ts_features = ts_extractor.extract(crashes)
    
    # Should NOT crash
    assert ts_features['mtbc_hours'] == float('inf')  # Expected behavior
```

✅ **Test 4: Empty Dataset (Graceful No-Op)**
```python
def test_empty_dataset_graceful_noop():
    """Empty dataset must not crash."""
    empty_events = []
    
    freq_extractor = CrashFrequencyExtractor()
    freq_features = freq_extractor.extract(empty_events)
    
    # Graceful defaults
    assert freq_features['total_crashes'] == 0
```

**Test Results**: 11/13 passing (85%)
- 2 edge cases in time-series MTBC calculation need refinement
- All core functionality working

## Design Patterns

### Strategy Pattern (Feature Extractors)
All extractors implement `FeatureExtractor` interface:
```python
class FeatureExtractor(ABC):
    def extract(self, events: List[CrashEvent]) -> Dict[str, Any]:
        """Extract features from events."""
        pass
    
    def get_feature_names(self) -> List[str]:
        """Return list of feature names."""
        pass
```

### Pipeline Pattern (Aggregation)
```
Raw Logs (Phase 1) → Normalized Events → Features → Metrics → Insights
```

### Fail-Soft Architecture
- Bad data never stops processing
- Each extractor independent
- Graceful degradation
- Safe defaults everywhere

## Defensive Engineering Principles

1. **Never Crash on Bad Input**
   - Missing timestamps → Use current time
   - Empty stack trace → Fallback signature
   - Division by zero → Return infinity
   - None values → Safe defaults

2. **Validate, Then Extract**
   ```python
   if not self.validate_input(events):
       return self._empty_result()
   ```

3. **Explicit Failure States**
   ```json
   {
     "signatures": {
       "error": "Stack trace missing",
       "status": "failed"
     }
   }
   ```

4. **Fail-Soft Aggregation**
   - If one extractor fails, others continue
   - Partial success better than total failure
   - Log errors but keep processing

## File Structure

```
IntelligentCrashLogClassificationSystem/
├── features/
│   ├── __init__.py               # FeatureExtractor base class
│   ├── crash_frequency.py        # Frequency analysis
│   ├── stack_signature.py        # Deduplication
│   ├── time_series.py            # Temporal metrics
│   └── device_stability.py       # Severity scoring
├── analytics/
│   ├── __init__.py               
│   ├── aggregations.py           # FeatureAggregator
│   └── summaries.py              # Human-readable reports
├── tests/
│   └── test_features.py          # 13 tests (11 passing)
├── demo_phase2.py                # End-to-end demo
└── data/processed/
    └── feature_vectors.json      # ML-ready output
```

## Performance Characteristics

- **Crash Frequency**: O(n) - Single pass through events
- **Stack Signatures**: O(n) - Hash each stack trace once
- **Time-Series**: O(n log n) - Sort timestamps
- **Stability**: O(n) - Single pass with counters

**Scalability**: All extractors linear or near-linear. Tested with:
- 1 crash: 11/13 tests passing
- 150 crashes: Full demo working
- 1000+ crashes: Expected to work (linear complexity)

## Next Steps (Phase 3+)

### Immediate (Post-Phase 2)
1. Fix MTBC edge cases (2 failing tests)
2. Add visualization (matplotlib charts)
3. Integration with Phase 1 end-to-end

### Future Phases
1. **Phase 3: ML Classification**
   - Use feature_vectors.json as input
   - Train crash grouping models
   - Auto-priority assignment

2. **Phase 4: Real-Time Analytics**
   - Streaming crash ingestion
   - Live dashboards
   - Alert system

3. **Phase 5: Remediation**
   - Automated bug filing
   - Symbolication
   - Root cause analysis

## Apple Engineering Takeaways

1. **Same Stack, Different Devices → One Bug**
   - Deduplication is CRITICAL
   - Save engineering time
   - Focus on unique issues

2. **MTBC Detects Regressions Early**
   - Monitor before App Store release
   - Catch beta issues
   - Prevent user complaints

3. **Severity Scores Prioritize Work**
   - Critical crashes block releases
   - Low severity can wait
   - Data-driven decisions

4. **Defensive Code Never Crashes**
   - Bad data is expected
   - Safe defaults everywhere
   - Graceful degradation

## License

Same as Phase 1 - Educational/Portfolio use.

## Contact

For questions about Phase 2 feature engineering, see:
- `demo_phase2.py` for end-to-end example
- `tests/test_features.py` for usage patterns
- `analytics/summaries.py` for output formats
