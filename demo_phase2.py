"""
Phase 2 Demo - Feature Engineering & Statistical Signals

Demonstrates:
1. Load parsed crash events from Phase 1
2. Extract features (frequency, signatures, time-series, stability)
3. Generate summary reports
4. Save feature vectors for ML

Run: python demo_phase2.py
"""

import json
from pathlib import Path
from datetime import datetime
from schema.crash_event import CrashEvent, Platform, IngestionStatus
from analytics.aggregations import FeatureAggregator
from analytics.summaries import (
    print_summary, 
    generate_actionable_insights
)


def load_parsed_crashes(filepath: str = "data/processed/parsed_logs.json"):
    """Load crashes from Phase 1 output."""
    path = Path(filepath)
    
    if not path.exists():
        print(f"⚠️  {filepath} not found. Run Phase 1 demo first.")
        return []
    
    with open(path) as f:
        data = json.load(f)
    
    # Convert JSON back to CrashEvent objects
    events = []
    for item in data:
        try:
            # Parse timestamp
            ts = item.get('timestamp')
            if ts:
                ts = datetime.fromisoformat(ts)
            
            event = CrashEvent(
                raw_log=item.get('raw_log', ''),
                ingestion_status=IngestionStatus(
                    item.get('ingestion_status', 'FALLBACK')
                ),
                platform=Platform(item.get('platform', 'UNKNOWN')),
                timestamp=ts,
                process_name=item.get('process_name'),
                os_version=item.get('os_version'),
                exception_type=item.get('exception_type'),
                signal=item.get('signal'),
                crashed_thread_index=item.get('crashed_thread_index'),
                stack_trace=item.get('stack_trace'),
                device_id=item.get('device_id'),
                app_version=item.get('app_version')
            )
            events.append(event)
        except Exception as e:
            print(f"⚠️  Failed to load event: {e}")
    
    return events


def main():
    """Run Phase 2 feature extraction demo."""
    print("=" * 70)
    print("PHASE 2 DEMO: Feature Engineering & Statistical Signals")
    print("=" * 70)
    print()
    
    # Step 1: Load parsed crashes from Phase 1
    print("📂 Loading parsed crashes from Phase 1...")
    events = load_parsed_crashes()
    
    if not events:
        print("❌ No crashes loaded. Run Phase 1 demo first:")
        print("   python demo_phase1.py")
        return
    
    print(f"✅ Loaded {len(events)} crash events\n")
    
    # Step 2: Extract features
    print("🔧 Extracting features...")
    aggregator = FeatureAggregator()
    features = aggregator.extract_all_features(events)
    print("✅ Feature extraction complete\n")
    
    # Step 3: Display summary
    print_summary(events, features)
    print()
    
    # Step 4: Actionable insights
    print("💡 ACTIONABLE INSIGHTS")
    print("-" * 70)
    insights = generate_actionable_insights(features)
    for insight in insights:
        print(f"  {insight}")
    print()
    
    # Step 5: Save feature vectors
    output_path = "data/processed/feature_vectors.json"
    print(f"💾 Saving feature vectors to {output_path}...")
    aggregator.save_features(features, output_path)
    print("✅ Feature vectors saved\n")
    
    # Step 6: Show feature details
    print("📊 FEATURE BREAKDOWN")
    print("-" * 70)
    
    # Frequency features
    if 'frequency' in features:
        freq = features['frequency']
        print(f"\n🔢 Crash Frequency Features:")
        print(f"  • Total crashes: {freq['total_crashes']}")
        print(f"  • Unique processes: {freq['unique_processes']}")
        print(f"  • Unique platforms: {freq['unique_platforms']}")
        print(f"  • Unique OS versions: {freq['unique_os_versions']}")
    
    # Stack signatures
    if 'signatures' in features:
        sigs = features['signatures']
        print(f"\n🔑 Stack Signatures:")
        print(f"  • Unique signatures: {sigs['unique_signatures']}")
        
        stats = sigs.get('signature_stats', [])
        if stats:
            print(f"  • Top signature: {stats[0]['signature'][:16]}...")
            print(f"    - Occurrences: {stats[0]['count']}")
            print(f"    - Affected devices: {stats[0]['unique_devices']}")
    
    # Time-series metrics
    if 'time_series' in features:
        ts = features['time_series']
        print(f"\n⏱️  Time-Series Metrics:")
        mtbc = ts.get('mtbc_hours', float('inf'))
        if mtbc != float('inf'):
            print(f"  • MTBC: {mtbc:.2f} hours")
        else:
            print(f"  • MTBC: Not enough data")
        
        print(f"  • Crash rate: {ts['crashes_per_hour']:.4f} crashes/hour")
        print(f"  • Burst detected: {ts['burst_detected']}")
        
        trend = ts.get('daily_trend', {})
        if trend.get('increasing'):
            print(f"  • Trend: INCREASING ⚠️")
        else:
            print(f"  • Trend: Stable/decreasing ✅")
    
    # Stability metrics
    if 'stability' in features:
        stab = features['stability']
        print(f"\n🎯 Stability Metrics:")
        
        sev_dist = stab.get('severity_distribution', {})
        for severity, count in sorted(sev_dist.items()):
            emoji = "🚨" if severity == "CRITICAL" else "⚠️" if severity == "HIGH" else "ℹ️"
            print(f"  {emoji} {severity}: {count}")
        
        unstable = stab.get('high_severity_processes', [])
        if unstable:
            print(f"\n  ⚠️  Unstable processes:")
            for proc in unstable[:3]:
                print(f"    • {proc['process']}: "
                      f"{proc['critical_crashes']} critical, "
                      f"{proc['high_crashes']} high")
    
    print()
    print("=" * 70)
    print("✅ Phase 2 Demo Complete!")
    print("=" * 70)
    print()
    print("Next Steps:")
    print("  1. Review feature_vectors.json for ML inputs")
    print("  2. Investigate high-severity processes")
    print("  3. Check if crash trend is increasing")
    print()


if __name__ == "__main__":
    main()
