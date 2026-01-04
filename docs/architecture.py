"""
Architecture diagram generator for documentation.

Creates ASCII art diagram of system architecture.
"""

ARCHITECTURE = """
╔════════════════════════════════════════════════════════════════════════════╗
║        Intelligent Crash Log Classification System - Architecture         ║
╚════════════════════════════════════════════════════════════════════════════╝

┌─────────────────────────────────────────────────────────────────────────────┐
│                              INPUT SOURCES                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│  • Crash Log Files   • API Requests   • Real-time Streams   • Databases    │
└────────────────────────────┬────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         DEFENSIVE PARSER LAYER                              │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  CrashLogParser (Python)          CrashLogParser (C++ Bonus)        │   │
│  │  ───────────────────────           ──────────────────────────       │   │
│  │  • Never crashes                   • 10x faster performance         │   │
│  │  • Logs malformed entries          • Eigen-based features           │   │
│  │  • No format assumptions           • RAII memory safety             │   │
│  │  • Graceful degradation            • SIMD optimizations             │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  Output: ParsedLog objects (timestamp, error_type, message, stack_trace)   │
└────────────────────────────┬────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                       FEATURE EXTRACTION LAYER                              │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────┐    ┌───────────────────────────────────┐     │
│  │  TextFeatureExtractor    │    │  SemanticFeatureExtractor         │     │
│  │  ────────────────────    │    │  ────────────────────────         │     │
│  │  • TF-IDF vectors        │    │  • spaCy embeddings               │     │
│  │  • N-gram analysis       │    │  • Entity extraction              │     │
│  │  • Statistical features  │    │  • Document vectors               │     │
│  │  • Stack depth           │    │  • Contextual understanding       │     │
│  │  • Severity encoding     │    │                                   │     │
│  └──────────────────────────┘    └───────────────────────────────────┘     │
│                                                                             │
│  Output: Feature matrices (n_samples × n_features)                         │
└────────────────────────────┬────────────────────────────────────────────────┘
                             │
                ┌────────────┴────────────┐
                ▼                         ▼
┌──────────────────────────┐    ┌──────────────────────────────────────────┐
│  CLUSTERING LAYER        │    │  PRIORITY DETECTION LAYER                │
├──────────────────────────┤    ├──────────────────────────────────────────┤
│  LogClusterer            │    │  PriorityDetector                        │
│  ────────────            │    │  ────────────────                        │
│  • DBSCAN clustering     │    │  • Critical keyword detection            │
│  • Hierarchical          │    │  • Severity scoring (0-10)               │
│  • Cluster summaries     │    │  • High-priority filtering               │
│  • Noise detection       │    │  • Reason explanation                    │
│                          │    │                                          │
│  Output: Cluster labels  │    │  Output: Priority scores & levels        │
└────────────┬─────────────┘    └────────────┬─────────────────────────────┘
             │                               │
             └───────────┬───────────────────┘
                         ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           FASTAPI REST LAYER                                │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌────────────────┐  ┌─────────────────┐  ┌───────────────┐  ┌──────────┐ │
│  │ POST /logs     │  │ POST /clusters  │  │ POST /priority│  │ GET      │ │
│  │                │  │                 │  │               │  │ /health  │ │
│  │ Submit crash   │  │ Group similar   │  │ Identify      │  │          │ │
│  │ logs for       │  │ crashes         │  │ critical      │  │ System   │ │
│  │ parsing        │  │                 │  │ crashes       │  │ status   │ │
│  └────────────────┘  └─────────────────┘  └───────────────┘  └──────────┘ │
│                                                                             │
│  Features: CORS, Pydantic validation, Error handling, Metrics              │
└────────────────────────────┬────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              OUTPUT / CLIENTS                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  • JSON API responses   • Python clients   • Web dashboards   • Monitoring │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                        DEFENSIVE ENGINEERING LAYERS                         │
├─────────────────────────────────────────────────────────────────────────────┤
│  Layer 1: Input Validation    → Never assume format, accept all inputs     │
│  Layer 2: Exception Handling  → Catch all exceptions, log errors           │
│  Layer 3: Default Values       → UNKNOWN severity, empty arrays            │
│  Layer 4: Partial Results      → Return what can be parsed                 │
│  Layer 5: Metrics & Logging    → Track failures, malformed entries         │
└─────────────────────────────────────────────────────────────────────────────┘

Key Principles:
  ✓ Parser never crashes on any input
  ✓ Malformed entries logged for investigation
  ✓ Unknown patterns safely categorized
  ✓ No assumptions about log format
  ✓ Graceful degradation at every layer
  ✓ System remains operational under partial failures

Tech Stack:
  • Python 3.11        • scikit-learn 1.4   • spaCy 3.7      • FastAPI 0.110
  • C++ 17 (optional)  • Eigen 3.4          • pytest         • structlog
"""

if __name__ == "__main__":
    print(ARCHITECTURE)
