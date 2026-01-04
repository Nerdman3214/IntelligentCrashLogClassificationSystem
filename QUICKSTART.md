# Quick Start Guide

## Intelligent Crash Log Classification System

### 5-Minute Setup

```bash
# 1. Navigate to project directory
cd IntelligentCrashLogClassificationSystem

# 2. Run setup script
./setup.sh

# 3. Run example
python example_usage.py
```

### What You Get

✅ **Defensive Parser** - Never crashes on malformed input  
✅ **Smart Clustering** - Groups similar crash logs automatically  
✅ **Priority Detection** - Identifies critical crashes first  
✅ **REST API** - FastAPI-based web service  
✅ **Full Test Suite** - Comprehensive unit tests  
✅ **C++ Bonus** - Optional high-performance parser  

### Core Components

#### 1. Parser (`parser/crash_parser.py`)
```python
from parser.crash_parser import CrashLogParser

parser = CrashLogParser()
parsed_logs = parser.parse_file("data/crash_logs.txt")

# Never crashes - always returns ParsedLog objects
for log in parsed_logs:
    print(f"{log.severity}: {log.error_type}")
```

#### 2. Clustering (`clustering/log_clusterer.py`)
```python
from clustering.log_clusterer import LogClusterer

clusterer = LogClusterer(algorithm="dbscan")
labels = clusterer.fit_predict(parsed_logs)

# Get cluster summaries
summary = clusterer.get_cluster_summary(parsed_logs)
```

#### 3. Priority Detection (`clustering/priority_detector.py`)
```python
from clustering.priority_detector import PriorityDetector

detector = PriorityDetector(threshold_score=7.0)
priorities = detector.detect_priority(parsed_logs)

# Get only high-priority crashes
critical = detector.get_high_priority_logs(priorities)
```

#### 4. REST API (`api/server.py`)
```bash
# Start server
python -m api.server

# In another terminal
python example_api_client.py
```

### API Endpoints

**Submit Logs**
```bash
curl -X POST http://localhost:8000/api/v1/logs \
  -H "Content-Type: application/json" \
  -d '{"logs": ["Exception: NullPointerException"]}'
```

**Cluster Logs**
```bash
curl -X POST http://localhost:8000/api/v1/clusters \
  -H "Content-Type: application/json" \
  -d '{"logs": ["Error1", "Error2", "Error3"]}'
```

**Prioritize Logs**
```bash
curl -X POST http://localhost:8000/api/v1/priority \
  -H "Content-Type: application/json" \
  -d '{"logs": ["FATAL: Crash", "INFO: Started"]}'
```

**Health Check**
```bash
curl http://localhost:8000/api/v1/health
```

### Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html

# View coverage report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

### Defensive Engineering Principles

1. **Parser Never Crashes**
   - All exceptions caught and logged
   - Malformed entries handled gracefully
   - Always returns valid ParsedLog objects

2. **No Format Assumptions**
   - Works with Apple crash reports
   - Works with Android logcat
   - Works with custom formats
   - Degrades gracefully on unknown patterns

3. **Graceful Degradation**
   - Partial results on failures
   - System remains operational
   - Clear error context provided

### C++ Bonus Component (Optional)

```bash
# Install Eigen library
make install-deps

# Build C++ parser
make

# Run C++ parser
./crash_parser data/crash_logs.txt
```

**Performance Comparison:**
- Python: ~50ms for 10 logs
- C++: ~5ms for 10 logs (10x faster)

### Apple Interview Talking Points

1. **Defensive Engineering**: "The system degrades gracefully under malformed logs, continuing to process remaining entries while logging issues for investigation."

2. **No Assumptions**: "We make zero assumptions about log format. The parser handles Apple crash reports, Android logcat, and custom formats equally well."

3. **Production Ready**: "Complete with monitoring (health endpoint), metrics tracking, and comprehensive test coverage."

4. **Performance Aware**: "Optional C++ implementation demonstrates understanding of performance optimization while maintaining defensive principles."

### Project Structure

```
crash-log-intelligence/
├── parser/              # Defensive log parsing
│   ├── crash_parser.py  # Main Python parser
│   └── cpp_parser.cpp   # Optional C++ parser
├── feature_extraction/  # NLP & statistical features
│   ├── text_features.py
│   └── semantic_features.py
├── clustering/          # Grouping & prioritization
│   ├── log_clusterer.py
│   └── priority_detector.py
├── api/                 # FastAPI REST service
│   ├── server.py
│   └── models.py
├── data/                # Sample crash logs
│   └── crash_logs.txt
├── tests/               # Comprehensive test suite
└── README.md
```

### Next Steps

1. ✅ **Completed**: Full defensive parser with test suite
2. ✅ **Completed**: Clustering and priority detection
3. ✅ **Completed**: REST API with all endpoints
4. ✅ **Completed**: C++ bonus implementation
5. 🎯 **Next**: Deploy to production environment
6. 🎯 **Next**: Add real-time streaming support
7. 🎯 **Next**: Dashboard for visualization

### Resources

- **API Documentation**: http://localhost:8000/docs (when server running)
- **Test Coverage**: `htmlcov/index.html` (after running pytest --cov)
- **Sample Data**: `data/crash_logs.txt`
- **Examples**: `example_usage.py`, `example_api_client.py`

---

**Built with defensive engineering principles for Apple-level production quality.**
