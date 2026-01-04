# Code Documentation Guide

## Project: Intelligent Crash Log Classification System

This document provides comprehensive inline documentation for all project files.

## Documentation Standards

All code follows these documentation principles:
1. **Module-level docstrings**: Explain what the module does
2. **Class docstrings**: Describe purpose, attributes, and design patterns
3. **Method docstrings**: Document parameters, returns, and side effects
4. **Inline comments**: Explain complex logic, algorithms, and edge cases

## File Structure and Documentation

### Phase 1: Defensive Crash Log Parsing

#### `schema/crash_event.py`
**Purpose**: Core data model for crash events using Pydantic for validation.

**Key Components**:
- `CrashEvent`: Main crash event model with defensive validation
- `validate_timestamp()`: Ensures timestamps are valid datetime objects
- `validate_exception_type()`: Normalizes exception type strings
- All fields have type hints and validation rules

**Design Pattern**: Pydantic BaseModel for automatic validation

#### `schema/base_parser.py`
**Purpose**: Abstract base parser interface for crash log parsing.

**Key Components**:
- `BaseParser`: Abstract class defining parser interface
- `parse()`: Abstract method that all parsers must implement
- `_normalize_log()`: Defensive text normalization
- `_extract_timestamp()`: Parse timestamps with fallback handling

**Design Pattern**: Strategy pattern - different parsers for different platforms

#### `schema/ios_parser.py`
**Purpose**: iOS-specific crash log parser.

**Key Components**:
- `IOSParser`: Parses iOS crash logs (CrashReporter format)
- Regex patterns for iOS-specific fields
- Handles both simulator and device logs

**Platform**: iOS/iPadOS crash logs

#### `schema/macos_parser.py`
**Purpose**: macOS-specific crash log parser.

**Key Components**:
- `MacOSParser`: Parses macOS crash logs
- Handles Console.app format
- Extracts macOS-specific metadata (hardware model, OS version)

**Platform**: macOS crash logs

#### `schema/fallback_parser.py`
**Purpose**: Generic fallback parser for unknown log formats.

**Key Components**:
- `FallbackParser`: Handles logs that don't match iOS/macOS patterns
- Generic field extraction
- Maximum defensive parsing (always succeeds)

**Design**: Last resort parser when platform detection fails

#### `parser/crash_parser.py`
**Purpose**: Main entry point for crash log parsing with parser selection.

**Key Components**:
- `CrashLogParser`: Orchestrates parser selection and execution
- `parse_log()`: Main method - tries parsers in priority order
- Parser priority: iOS → macOS → Fallback
- Defensive error handling (never raises)

**Design Pattern**: Chain of Responsibility + Factory

---

### Phase 2: Feature Engineering

#### `features/crash_frequency.py`
**Purpose**: Extract crash frequency features for ML models.

**Key Features Extracted**:
- Total crash count
- Crashes per time window (hourly, daily)
- Crash rate trends
- Peak crash times

**ML Use**: Helps predict severity (frequent = higher severity)

#### `features/device_stability.py`
**Purpose**: Device-specific stability metrics.

**Key Features Extracted**:
- Unique device count affected
- Device diversity (spread across models)
- Per-device crash rate
- Most affected devices

**ML Use**: Wide device impact = higher severity

#### `features/stack_signature.py`
**Purpose**: Stack trace signature analysis.

**Key Features Extracted**:
- Stack trace similarity scores
- Common exception patterns
- Signature diversity (consistent vs scattered)
- Function call depth

**ML Use**: Consistent signatures = easier to fix, diverse = complex issue

#### `features/time_series.py`
**Purpose**: Time-based trend analysis.

**Key Features Extracted**:
- Crash trends over time
- Seasonality detection (weekly patterns)
- Time-to-first-crash
- Recency scores

**ML Use**: Recent spikes = urgent, old issues = lower priority

---

### Phase 3: ML Clustering & Prioritization

#### `clustering/vectorizer.py`
**Purpose**: Convert crash logs to numerical vectors for ML.

**Vectorization Methods**:
- TF-IDF on stack traces (text vectorization)
- Feature concatenation (frequency, device, time features)
- Dimensionality reduction (PCA optional)

**Output**: Numerical vectors suitable for clustering algorithms

#### `clustering/dbscan_cluster.py`
**Purpose**: Density-based clustering for crash logs.

**Algorithm**: DBSCAN (Density-Based Spatial Clustering)
**Advantages**:
- Finds clusters of arbitrary shape
- Identifies outliers (noise points)
- No need to specify number of clusters

**Parameters**:
- eps: Maximum distance between samples
- min_samples: Minimum cluster size

#### `clustering/kmeans_cluster.py`
**Purpose**: K-means clustering for crash logs.

**Algorithm**: K-Means Clustering
**Advantages**:
- Fast and scalable
- Good for spherical clusters
- Predictable number of clusters

**Auto-tuning**: Elbow method to find optimal K

#### `clustering/priority_detector.py`
**Purpose**: Assign priority scores to crash clusters.

**Priority Factors**:
- Impact score (frequency × device count)
- Recency (recent crashes = higher priority)
- Severity (launch crashes, critical exceptions)
- Trend (increasing = higher priority)

**Output**: Priority score 0-1 (1 = highest priority)

---

### Phase 4: REST API & Services

#### `api/server.py`
**Purpose**: FastAPI server providing REST endpoints.

**Endpoints**:
- POST /logs: Submit crash logs
- GET /clusters: Get crash clusters
- GET /priority: Get prioritized crashes
- GET /health: Health check

**Design**: Defensive API with error handling and validation

#### `api/routes/health.py`
**Purpose**: Health check and monitoring endpoints.

**Endpoints**:
- GET /health: System health status
- GET /metrics: Performance metrics

**Monitoring**: Uptime, request count, error rate

#### `api/routes/clusters.py`
**Purpose**: Cluster management endpoints.

**Endpoints**:
- GET /clusters: List all clusters
- GET /clusters/{id}: Get cluster details
- Filtering by severity, date range

#### `api/routes/crashes.py`
**Purpose**: Crash log management endpoints.

**Endpoints**:
- POST /crashes: Submit new crashes
- GET /crashes: List crashes
- GET /crashes/{id}: Get crash details

---

### Phase 5: ML-Assisted Triage

#### `ml/severity_model.py`
**Purpose**: Predict crash severity using interpretable ML.

**Model**: GradientBoostingClassifier (NOT deep learning)
**Why**: Interpretable via feature importance, fast, accurate

**Input Features**:
1. crash_frequency: How often crash occurs
2. stack_signature_diversity: Consistency of stack traces
3. device_diversity: Spread across devices
4. crashed_on_launch: Percentage of launch crashes
5. os_entropy: OS version distribution
6. recency_score: How recent the crashes are

**Output**: SeverityPrediction with:
- severity_score (0-1)
- confidence (0-1)
- top_factors (top 3 contributing features)
- recommendation (human-readable action)
- model_version

**Design**: Human-in-the-loop (recommends, never auto-executes)

#### `ml/trend_forecasting.py`
**Purpose**: Forecast future crash rates using time series analysis.

**Methods**:
1. **EWMA** (Exponential Weighted Moving Average)
   - Apple's preferred method
   - More responsive to recent changes
   - Formula: EWMA_t = α × rate_t + (1-α) × EWMA_{t-1}

2. **Rolling Average**
   - Simple baseline method
   - Mean of last N values
   - Good for stable trends

3. **Linear Trend**
   - Fits linear regression to historical data
   - Detects steady increasing/decreasing trends
   - Slope indicates trend strength

**Output**: TrendForecast with:
- forecasted_rate
- confidence_interval (min, max)
- trend_direction (increasing/decreasing/stable)
- trend_strength (0-1)
- method used

#### `ml/regression_detection.py`
**Purpose**: Detect crash spikes using statistical methods.

**Algorithm**: 3-Sigma Rule (Statistical Process Control)

**How it Works**:
1. Calculate baseline mean and std deviation from historical data
2. Compute sigma deviation: (current_rate - baseline_mean) / baseline_std
3. Classify severity:
   - CRITICAL: ≥ 5 sigma (99.9999% confidence)
   - MAJOR: ≥ 3 sigma (99.7% confidence)
   - MINOR: ≥ 2 sigma (95% confidence)

**Why Not ML**: Statistical rules are deterministic, explainable, require no training

**Output**: RegressionAlert with:
- is_regression (boolean)
- severity (critical/major/minor/none)
- sigma_deviation (how many std devs from baseline)
- recommended_action (what to do)
- confidence level

#### `ml/model_registry.py`
**Purpose**: Version control and approval workflow for ML models.

**Features**:
- Versioned model storage
- Approval workflow (pending → approved → rejected)
- Audit trail (who trained, who approved, when)
- Metadata tracking (accuracy, training samples)

**Apple Pattern**: Human validation required before production deployment

**Workflow**:
1. Engineer trains model → status: pending
2. Manager reviews metrics → approves or rejects
3. Only approved models used in production

**Guardrail**: Prevents unvalidated models from affecting users

#### `ml/transfer_learning.py`
**Purpose**: Export/import models for transfer learning and fine-tuning.

**Features**:
- Save complete model state (weights, config, metadata)
- Load models for fine-tuning on new data
- Track model lineage (parent models, iterations)
- Create training checkpoints for resuming
- Export in multiple formats (pickle, joblib)

**Use Cases**:
1. Train on one dataset, fine-tune on another
2. Resume interrupted training
3. Share models across teams
4. Version control for experimentation

**Methods**:
- `save_for_transfer_learning()`: Full export with metadata
- `load_for_transfer_learning()`: Import for fine-tuning
- `create_training_checkpoint()`: Save training state
- `load_checkpoint()`: Resume from checkpoint

---

### Alerts & Notifications

#### `alerts/alert_rules.py`
**Purpose**: Rule-based alert generation with actionable recommendations.

**Alert Types**:
- HIGH_IMPACT_CLUSTER: Widespread crashes
- CRASH_REGRESSION: Spike after release
- LAUNCH_CRASH: High % launch failures
- TRENDING_ISSUE: Increasing crash trend
- ANOMALY_DETECTED: Statistical anomaly

**Alert Rules**:
- Impact ≥ 0.8 → CRITICAL
- Impact ≥ 0.6 → HIGH
- Launch crashes ≥ 50% → HIGH
- Trend strength ≥ 0.5 → MEDIUM

**Every Alert Includes**:
- Title & description
- Recommended action (actionable!)
- Impact score
- Affected cluster/devices

**Design**: Alerts are actionable, not just informative

#### `alerts/notifier.py`
**Purpose**: Smart alert delivery with anti-spam features.

**Anti-Spam Features**:
1. **Deduplication**: Same alert within 30 min → skip
2. **Rate Limiting**: Max alerts per hour by severity
   - CRITICAL: 10/hour
   - HIGH: 20/hour
   - MEDIUM: 50/hour
   - LOW: 100/hour
3. **Severity Routing**: Route to appropriate channels
   - CRITICAL → all channels (log, email, slack, pagerduty)
   - HIGH → log, email, slack
   - MEDIUM → log, slack
   - LOW → log only

**Deduplication Key**: `{alert_type}:{cluster_id}:{severity}`

**Design**: Prevents alert fatigue while ensuring critical alerts get through

---

### Evaluation & Explainability

#### `evaluation/metrics.py`
**Purpose**: Track ML model performance over time.

**Metrics Tracked**:
- **Classification**: accuracy, precision, recall, F1, FPR, FNR
- **Alert Quality**: alert precision, spam rate
- **Regression Detection**: true/false positive rate
- **Model Drift**: detect accuracy degradation > 5%

**Use Cases**:
- Monitor model performance in production
- Detect when retraining needed
- Validate new model versions
- Track alert effectiveness

#### `evaluation/explainability.py`
**Purpose**: Make ML predictions interpretable for engineers.

**Features**:
- Feature importance ranking
- Natural language explanations
- Human-readable factor names
- Confidence scores

**Example Output**:
```
"Predicted CRITICAL severity with score 0.85. 
Top contributing factors:
- crash_frequency (value: 0.90, importance: 0.45): how often this crash occurs
- device_diversity (value: 0.70, importance: 0.35): spread across different devices

This prediction is based on interpretable machine learning using gradient boosting."
```

**Design**: Engineers trust ML more when they understand why

---

## Common Design Patterns

### 1. Defensive Programming
- Never raise exceptions in parsers (return None instead)
- Validate all inputs
- Provide sensible defaults
- Graceful degradation

### 2. Human-in-the-Loop
- ML recommends, humans decide
- Approval workflows for models
- Actionable alerts (tell engineers what to do)

### 3. Explainability First
- Feature importance for all ML models
- Natural language explanations
- Track why decisions were made

### 4. Anti-Spam
- Deduplication (don't repeat alerts)
- Rate limiting (prevent flooding)
- Severity-based routing

### 5. Versioning & Audit Trails
- Version all models
- Track who trained/approved
- Metadata for every prediction

---

## Testing Philosophy

Every module has comprehensive tests covering:
1. **Happy path**: Normal use cases
2. **Edge cases**: Empty inputs, missing data
3. **Error handling**: Invalid inputs, file not found
4. **Integration**: Multiple components working together

**Test Coverage Goals**:
- Phase 1 (Parsing): 85%+
- Phase 2 (Features): 85%+
- Phase 3 (Clustering): 50%+ (ML is harder to test)
- Phase 4 (API): 96%+
- Phase 5 (ML Triage): 98%+

---

## Performance Considerations

**Parsing**: ~1ms per log (fast, defensive)
**Clustering**: ~100ms for 1000 logs (DBSCAN)
**ML Prediction**: ~10ms per prediction
**API Response**: <100ms for most endpoints

**Optimization Strategies**:
- Vectorized operations (NumPy)
- Lazy evaluation (only compute when needed)
- Caching (feature vectors, model predictions)
- Batch processing (cluster multiple logs at once)

---

## Maintenance Guide

### Adding New Features
1. Create feature extractor in `features/`
2. Add unit tests in `tests/test_features.py`
3. Update ML model input features
4. Retrain and validate model
5. Update documentation

### Adding New ML Models
1. Implement in `ml/`
2. Use interpretable algorithms (GradientBoosting, LinearRegression)
3. Register in ModelRegistry
4. Require approval before production
5. Add explainability
6. Write comprehensive tests

### Debugging Tips
1. Check logs (structured logging with structlog)
2. Use defensive assertions
3. Validate inputs at boundaries
4. Test with real crash logs
5. Monitor metrics in production

---

## Security Considerations

**Input Validation**: All API inputs validated with Pydantic
**No Code Execution**: Never eval() or exec() user input
**Rate Limiting**: Prevent DoS attacks
**Authentication**: (Add JWT tokens for production)
**Data Privacy**: Sanitize logs before storage

---

## Deployment Checklist

- [ ] All tests passing
- [ ] Models approved in ModelRegistry
- [ ] Alert thresholds tuned
- [ ] Rate limits configured
- [ ] Monitoring dashboard set up
- [ ] Documentation updated
- [ ] Backup strategy for models
- [ ] Rollback plan ready

---

## Questions & Support

For questions about specific modules:
- **Parsing**: See `schema/` and `parser/`
- **Features**: See `features/`
- **ML Models**: See `ml/` and `PHASE5_README.md`
- **API**: See `api/` and test with `demo_phase4_api.py`
- **Alerts**: See `alerts/`

**Testing**: Run `pytest` with `-v` flag for detailed output

**Apple ML Philosophy**: See `PHASE5_README.md` for complete guide

---

## Future Enhancements

1. **Real-time Streaming**: Process logs as they arrive
2. **Auto-Retraining**: Periodic model updates with new data
3. **Multi-Modal Analysis**: Combine logs + metrics + traces
4. **Collaborative Filtering**: Find similar crashes across projects
5. **Root Cause Analysis**: Automated bisection and git blame
6. **A/B Testing**: Test model changes before full rollout

---

This documentation ensures every developer can understand and maintain the codebase. 
For line-by-line comments, see the inline docstrings in each file.
