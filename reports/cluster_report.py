"""
Cluster Summary Reports - Phase 3

Generate engineer-readable reports from clustering results.

Apple Engineering:
"Engineers need actionable information, not just cluster IDs."

Output Format:
- JSON for programmatic access
- Human-readable console summary
- Export to bug tracker format
"""

from typing import List, Dict, Any
import json
from pathlib import Path
from datetime import datetime

from schema.crash_event import CrashEvent


class ClusterReportGenerator:
    """
    Generate comprehensive cluster reports.
    
    Apple Interview Gold:
    - Understand what engineers need to triage crashes
    - Design reports for different audiences
    - Balance detail vs readability
    """
    
    def __init__(self):
        """Initialize report generator."""
        self.report_data: Dict[str, Any] = {}
    
    def generate_report(self,
                        ranked_clusters: List[Dict[str, Any]],
                        clustering_metrics: Dict[str, Any],
                        all_events: List[CrashEvent]) -> Dict[str, Any]:
        """
        Generate complete cluster report.
        
        Args:
            ranked_clusters: Clusters ranked by impact
            clustering_metrics: Quality metrics
            all_events: All crash events
            
        Returns:
            Complete report dictionary
        """
        self.report_data = {
            'metadata': self._create_metadata(all_events),
            'clustering_info': clustering_metrics,
            'clusters': ranked_clusters,
            'summary_statistics': self._calculate_summary_stats(
                ranked_clusters
            )
        }
        
        return self.report_data
    
    def save_json(self, filepath: str):
        """
        Save report as JSON.
        
        Args:
            filepath: Output path
        """
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, 'w') as f:
            json.dump(self.report_data, f, indent=2)
    
    def print_summary(self):
        """Print human-readable summary to console."""
        if not self.report_data:
            print("No report data available.")
            return
        
        print("=" * 70)
        print("CRASH CLUSTER ANALYSIS REPORT (Phase 3)")
        print("=" * 70)
        print()
        
        # Metadata
        meta = self.report_data.get('metadata', {})
        print(f"Total Crashes: {meta.get('total_crashes', 0)}")
        print(f"Generated: {meta.get('generation_time', 'unknown')}")
        print()
        
        # Clustering quality
        cinfo = self.report_data.get('clustering_info', {})
        print("📊 Clustering Quality:")
        print(f"  Algorithm: {cinfo.get('algorithm', 'unknown')}")
        print(f"  Clusters Found: {cinfo.get('n_clusters', 0)}")
        print(f"  Silhouette Score: {cinfo.get('silhouette_score', 0):.3f}")
        
        if 'noise_ratio' in cinfo:
            noise_pct = cinfo.get('noise_ratio', 0) * 100
            print(f"  Noise Ratio: {noise_pct:.1f}%")
        print()
        
        # Top clusters
        clusters = self.report_data.get('clusters', [])
        if clusters:
            print("🎯 Top Priority Clusters (by Impact):")
            print()
            
            for i, cluster in enumerate(clusters[:5], 1):
                self._print_cluster_summary(i, cluster)
        
        # Summary stats
        stats = self.report_data.get('summary_statistics', {})
        print("📈 Summary Statistics:")
        print(f"  Total Impact Coverage: "
              f"{stats.get('total_impact_coverage', 0):.1%}")
        print(f"  Avg Cluster Size: {stats.get('avg_cluster_size', 0):.1f}")
        print(f"  Largest Cluster: {stats.get('largest_cluster_size', 0)}")
        print()
        
        print("=" * 70)
    
    def _print_cluster_summary(self, rank: int, cluster: Dict[str, Any]):
        """Print single cluster summary."""
        print(f"#{rank} - Cluster {cluster.get('cluster_id', '?')}")
        print(f"   Impact Score: {cluster.get('impact_score', 0):.3f}")
        print(f"   Crashes: {cluster.get('crash_count', 0)}")
        print(f"   Devices: {cluster.get('affected_devices', 0)}")
        print(f"   Exception: {cluster.get('top_exception', 'unknown')}")
        print(f"   Period: {cluster.get('first_seen', '?')} → "
              f"{cluster.get('last_seen', '?')}")
        
        # Sample stack trace
        sample_stack = cluster.get('sample_stack', [])
        if sample_stack:
            print(f"   Sample Stack:")
            for frame in sample_stack[:3]:
                print(f"     {frame}")
        print()
    
    def _create_metadata(self, events: List[CrashEvent]) -> Dict[str, Any]:
        """Create report metadata."""
        return {
            'total_crashes': len(events),
            'generation_time': datetime.utcnow().isoformat(),
            'report_version': '1.0',
            'phase': 'Phase 3 - Clustering & Prioritization'
        }
    
    def _calculate_summary_stats(self,
                                  clusters: List[Dict[str, Any]]) -> Dict:
        """Calculate high-level statistics."""
        if not clusters:
            return {
                'total_impact_coverage': 0.0,
                'avg_cluster_size': 0.0,
                'largest_cluster_size': 0
            }
        
        # Total impact of top 5 clusters
        top_5_impact = sum(
            c.get('impact_score', 0) for c in clusters[:5]
        )
        
        # Average cluster size
        cluster_sizes = [c.get('crash_count', 0) for c in clusters]
        avg_size = sum(cluster_sizes) / len(cluster_sizes)
        
        # Largest cluster
        largest = max(cluster_sizes) if cluster_sizes else 0
        
        return {
            'total_impact_coverage': top_5_impact / 5.0,  # Normalized
            'avg_cluster_size': avg_size,
            'largest_cluster_size': largest,
            'n_clusters': len(clusters)
        }
    
    def export_to_bug_tracker_format(self) -> List[Dict[str, Any]]:
        """
        Export clusters in bug tracker format.
        
        Format compatible with Jira, GitHub Issues, etc.
        
        Returns:
            List of bug reports
        """
        clusters = self.report_data.get('clusters', [])
        bug_reports = []
        
        for cluster in clusters:
            # Only export high-impact clusters
            if cluster.get('impact_score', 0) < 0.3:
                continue
            
            # Determine priority
            impact = cluster.get('impact_score', 0)
            if impact >= 0.8:
                priority = "CRITICAL"
            elif impact >= 0.6:
                priority = "HIGH"
            elif impact >= 0.4:
                priority = "MEDIUM"
            else:
                priority = "LOW"
            
            bug_report = {
                'title': (
                    f"Crash Cluster #{cluster.get('cluster_id', '?')}: "
                    f"{cluster.get('top_exception', 'Unknown')}"
                ),
                'priority': priority,
                'severity': "Crash",
                'affected_users': cluster.get('affected_devices', 0),
                'occurrence_count': cluster.get('crash_count', 0),
                'first_occurrence': cluster.get('first_seen', 'unknown'),
                'last_occurrence': cluster.get('last_seen', 'unknown'),
                'description': self._create_bug_description(cluster),
                'labels': ['crash', 'automated-triage', 'phase3']
            }
            
            bug_reports.append(bug_report)
        
        return bug_reports
    
    def _create_bug_description(self, cluster: Dict[str, Any]) -> str:
        """Create bug report description."""
        lines = [
            "## Automated Crash Cluster Report",
            "",
            f"**Impact Score:** {cluster.get('impact_score', 0):.3f}",
            f"**Crash Count:** {cluster.get('crash_count', 0)}",
            f"**Affected Devices:** {cluster.get('affected_devices', 0)}",
            f"**Exception Type:** {cluster.get('top_exception', 'unknown')}",
            "",
            "### Timeline",
            f"- First Seen: {cluster.get('first_seen', 'unknown')}",
            f"- Last Seen: {cluster.get('last_seen', 'unknown')}",
            "",
            "### Sample Stack Trace",
            "```",
        ]
        
        sample_stack = cluster.get('sample_stack', [])
        for frame in sample_stack:
            lines.append(frame)
        
        lines.append("```")
        lines.append("")
        lines.append("*This issue was automatically generated by "
                     "Phase 3 clustering.*")
        
        return "\n".join(lines)
