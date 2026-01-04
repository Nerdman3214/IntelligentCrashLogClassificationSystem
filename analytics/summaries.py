"""
Summary Report Generation - Phase 2

Creates human-readable analytics summaries.

Apple UX: Engineers need clear, actionable information.
"""

from typing import List, Dict, Any
from schema.crash_event import CrashEvent


def generate_summary_report(events: List[CrashEvent],
                            features: Dict[str, Any]) -> str:
    """
    Generate text summary of crash analytics.
    
    Apple Pattern: Clear, actionable, no jargon.
    """
    if not events:
        return "No crash data available."
    
    report_lines = [
        "=" * 70,
        "CRASH ANALYTICS SUMMARY (Phase 2)",
        "=" * 70,
        ""
    ]
    
    # Basic stats
    report_lines.append(f"Total Crashes: {len(events)}")
    
    # Frequency insights
    if 'frequency' in features:
        freq = features['frequency']
        report_lines.append(f"Unique Processes: {freq.get('unique_processes', 0)}")
        
        # Top crashers
        crashes_per_process = freq.get('crashes_per_process', {})
        if crashes_per_process:
            report_lines.append("\n🔴 Top Crashing Processes:")
            for process, count in list(crashes_per_process.items())[:5]:
                report_lines.append(f"  • {process}: {count} crashes")
        
        # Platform breakdown
        crashes_per_platform = freq.get('crashes_per_platform', {})
        if crashes_per_platform:
            report_lines.append("\n📱 Platform Distribution:")
            for platform, count in crashes_per_platform.items():
                pct = (count / len(events)) * 100
                report_lines.append(f"  • {platform}: {count} ({pct:.1f}%)")
    
    # Signature insights
    if 'signatures' in features:
        sigs = features['signatures']
        unique = sigs.get('unique_signatures', 0)
        report_lines.append(f"\n🔑 Unique Crash Signatures: {unique}")
        
        # Most common signature
        most_common = sigs.get('most_common_signature')
        if most_common:
            sig_hash, count = most_common
            report_lines.append(
                f"  Most common: {sig_hash} ({count} occurrences)"
            )
    
    # Time-series insights
    if 'time_series' in features:
        ts = features['time_series']
        mtbc = ts.get('mtbc_hours', 0)
        
        if mtbc != float('inf'):
            report_lines.append(f"\n⏱️  Mean Time Between Crashes: {mtbc:.2f} hours")
        
        crash_rate = ts.get('crashes_per_hour', 0)
        report_lines.append(f"📊 Crash Rate: {crash_rate:.4f} crashes/hour")
        
        if ts.get('burst_detected'):
            report_lines.append("⚠️  BURST DETECTED: Sudden spike in crashes!")
        
        # Daily trend
        trend = ts.get('daily_trend', {})
        if trend.get('increasing'):
            report_lines.append("📈 Trend: Crashes INCREASING")
        else:
            report_lines.append("📉 Trend: Crashes stable/decreasing")
    
    # Severity insights
    if 'stability' in features:
        stab = features['stability']
        
        severity_dist = stab.get('severity_distribution', {})
        if severity_dist:
            report_lines.append("\n🎯 Severity Distribution:")
            for severity, count in sorted(severity_dist.items()):
                report_lines.append(f"  • {severity}: {count}")
        
        critical = stab.get('critical_crash_count', 0)
        if critical > 0:
            report_lines.append(f"\n🚨 CRITICAL: {critical} critical crashes detected!")
        
        # Unstable processes
        unstable = stab.get('high_severity_processes', [])
        if unstable:
            report_lines.append("\n⚠️  High-Severity Processes:")
            for proc in unstable[:5]:
                report_lines.append(
                    f"  • {proc['process']}: "
                    f"{proc['critical_crashes']} critical, "
                    f"{proc['high_crashes']} high"
                )
    
    report_lines.append("\n" + "=" * 70)
    
    return "\n".join(report_lines)


def print_summary(events: List[CrashEvent], features: Dict[str, Any]):
    """Print summary report to console."""
    report = generate_summary_report(events, features)
    print(report)


def generate_actionable_insights(features: Dict[str, Any]) -> List[str]:
    """
    Generate actionable recommendations for engineers.
    
    Apple Pattern: Tell engineers WHAT to do, not just what's wrong.
    """
    insights = []
    
    # Critical crashes
    if 'stability' in features:
        critical = features['stability'].get('critical_crash_count', 0)
        if critical > 0:
            insights.append(
                f"🚨 URGENT: Investigate {critical} critical crashes immediately"
            )
    
    # Burst detection
    if 'time_series' in features:
        if features['time_series'].get('burst_detected'):
            insights.append(
                "⚠️  Crash spike detected - check recent deployments"
            )
        
        trend = features['time_series'].get('daily_trend', {})
        if trend.get('increasing'):
            insights.append(
                "📈 Crashes trending up - regression likely"
            )
    
    # Top crashers
    if 'frequency' in features:
        crashes_per_process = features['frequency'].get('crashes_per_process', {})
        if crashes_per_process:
            top_process = list(crashes_per_process.items())[0]
            insights.append(
                f"🎯 Focus on '{top_process[0]}' ({top_process[1]} crashes)"
            )
    
    # Deduplication opportunity
    if 'signatures' in features:
        total = features.get('metadata', {}).get('total_events', 0)
        unique = features['signatures'].get('unique_signatures', 0)
        
        if unique > 0 and total > 0:
            dedup_ratio = total / unique
            if dedup_ratio > 5:
                insights.append(
                    f"📋 High duplication: {total} crashes → "
                    f"{unique} unique signatures"
                )
    
    if not insights:
        insights.append("✅ No critical issues detected")
    
    return insights
