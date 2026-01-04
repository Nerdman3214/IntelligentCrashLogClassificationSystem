"""
Phase 1 Demo - Crash Log Parsing & Normalization

Demonstrates defensive parsing following Apple's principles.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from crash_log_pipeline import CrashLogPipeline


def main():
    print("""
╔════════════════════════════════════════════════════════════════╗
║                                                                ║
║         PHASE 1: Crash Log Parsing & Normalization            ║
║              Apple-Style Defensive Engineering                 ║
║                                                                ║
╚════════════════════════════════════════════════════════════════╝

Apple Philosophy Demonstrated:
  ✓ Never crashes on bad input
  ✓ Extracts structured data from messy logs
  ✓ Produces clean, normalized records
  ✓ Tracks what went wrong for debugging
  ✓ Graceful degradation on incomplete data

""")
    
    pipeline = CrashLogPipeline()
    
    # Process sample crash logs
    data_dir = project_root / "data" / "raw"
    
    if not data_dir.exists():
        print(f"❌ Data directory not found: {data_dir}")
        print("Creating sample logs...")
        data_dir.mkdir(parents=True, exist_ok=True)
        create_sample_logs(data_dir)
    
    print("Processing crash logs from data/raw/...\n")
    events = pipeline.process_directory(str(data_dir))
    
    # Show summary
    print("\n")
    pipeline.print_summary()
    
    # Show detailed examples
    print("\n" + "="*60)
    print("DETAILED PARSE EXAMPLES")
    print("="*60)
    
    for i, event in enumerate(events[:3], 1):  # Show first 3
        print(f"\n--- Event {i} ---")
        print(f"Platform:         {event.platform}")
        print(f"Process:          {event.process_name} [{event.process_id}]")
        print(f"Exception:        {event.exception_type}")
        print(f"Signal:           {event.signal}")
        print(f"Stack Depth:      {event.stack_depth}")
        print(f"Status:           {event.ingestion_status}")
        if event.missing_fields:
            print(f"Missing Fields:   {', '.join(event.missing_fields[:5])}")
        if event.parser_warnings:
            print(f"Warnings:         {len(event.parser_warnings)}")
    
    # Save to JSON
    output_file = project_root / "data" / "processed" / "parsed_logs.json"
    output_file.parent.mkdir(exist_ok=True)
    
    pipeline.save_results(events, str(output_file))
    
    print(f"\n✅ Phase 1 complete! Processed {len(events)} logs")
    print(f"📊 Results saved to: {output_file}")
    
    # Show Apple Interview talking points
    print("\n" + "="*60)
    print("🍎 APPLE INTERVIEW TALKING POINTS")
    print("="*60)
    print("""
1. DEFENSIVE ENGINEERING
   - Parser never crashes, even on garbage input
   - Multiple layers of validation and fallback
   - Partial results > no results

2. STRUCTURED OUTPUT
   - Every log becomes same normalized schema
   - Missing data explicitly tracked
   - Ready for ML/analysis in Phase 2

3. OBSERVABILITY
   - Statistics show parse success rates
   - Warnings logged for debugging
   - Hash raw logs for privacy/storage

4. GRACEFUL DEGRADATION
   - Platform-specific parsers first
   - Generic fallback parser last
   - Always return valid CrashEvent

This foundation enables:
  → Clustering similar crashes (Phase 2)
  → Priority detection (Phase 2)
  → ML feature extraction (Phase 2)
    """)


def create_sample_logs(data_dir):
    """Create sample crash logs for demo."""
    ios_log = """Process: MyApp [1234]
Thread 0 Crashed:
0   libsystem_kernel.dylib   0x00007fff203a33fa __pthread_kill + 10
1   MyApp                   0x0000000100abc123 main + 456

Exception Type: EXC_BAD_ACCESS (SIGSEGV)
Termination Signal: Segmentation fault: 11
OS Version: iOS 15.0 (19A346)
"""
    
    macos_log = """Process: Calculator [98765]
Thread 0 Crashed:
0   libsystem_c.dylib    0x00007fff20a33fa1 strlen + 1
1   Calculator           0x00000001004d4321 -[CalculatorView updateDisplay] + 67

Exception Type: EXC_BAD_ACCESS (SIGSEGV)
OS Version: macOS 12.0 (21A344)
"""
    
    malformed = """This is not a crash log.
Random text here.
12345
"""
    
    (data_dir / "ios_crash_1.txt").write_text(ios_log)
    (data_dir / "macos_crash_1.txt").write_text(macos_log)
    (data_dir / "malformed_log.txt").write_text(malformed)
    print("✓ Sample logs created")


if __name__ == "__main__":
    main()
