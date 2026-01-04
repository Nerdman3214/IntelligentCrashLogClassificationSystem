"""
Crash Log Ingestion Pipeline - Phase 1 orchestrator.

This is the main entry point for parsing crash logs.
Apple-style: Tries platform-specific parsers, falls back gracefully.
"""

import os
import json
from typing import List, Dict, Optional
from pathlib import Path

from schema.crash_event import CrashEvent, IngestionStatus
from schema.ios_parser import iOSParser
from schema.macos_parser import macOSParser
from schema.fallback_parser import FallbackParser
from validation.validator import CrashLogValidator


class CrashLogPipeline:
    """
    Main crash log ingestion pipeline.
    
    Apple Philosophy:
    1. Validate input first
    2. Try specific parsers in priority order
    3. Fall back to generic parser
    4. ALWAYS return structured data
    """
    
    def __init__(self):
        # Parser priority order: native Apple platforms first
        self.parsers = [
            iOSParser(),
            macOSParser(),
            FallbackParser()  # Always last
        ]
        self.validator = CrashLogValidator()
        
        # Statistics for progress tracking
        self.stats = {
            'total': 0,
            'full_success': 0,
            'partial_success': 0,
            'fallback': 0,
            'failed': 0,
            'validation_failures': 0
        }
    
    def process_file(self, file_path: str) -> Optional[CrashEvent]:
        """
        Process a single crash log file.
        
        Returns None only if validation completely fails.
        """
        self.stats['total'] += 1
        
        # Step 1: Validate
        validation = self.validator.validate_file(file_path)
        if not validation.is_valid:
            self.stats['validation_failures'] += 1
            print(f"❌ Validation failed: {validation.error_message}")
            return None
        
        # Use sanitized content if available
        content = validation.sanitized_content
        if validation.warning_message:
            print(f"⚠️  {validation.warning_message}")
        
        # Step 2: Parse with appropriate parser
        event = self._parse_with_best_parser(content)
        
        # Step 3: Update statistics
        self._update_stats(event)
        
        return event
    
    def process_directory(self, directory: str,
                         pattern: str = "*.txt") -> List[CrashEvent]:
        """
        Process all crash logs in a directory.
        
        Apple Pattern: Batch processing with progress indication.
        """
        dir_path = Path(directory)
        if not dir_path.exists():
            print(f"❌ Directory not found: {directory}")
            return []
        
        # Find all matching files
        log_files = list(dir_path.glob(pattern))
        if not log_files:
            print(f"⚠️  No files matching '{pattern}' in {directory}")
            return []
        
        print(f"📂 Processing {len(log_files)} files from {directory}\n")
        
        events = []
        for i, log_file in enumerate(log_files, 1):
            print(f"[{i}/{len(log_files)}] Processing {log_file.name}...")
            event = self.process_file(str(log_file))
            if event:
                events.append(event)
        
        return events
    
    def process_raw_log(self, raw_log: str) -> CrashEvent:
        """
        Process raw log string directly.
        
        Useful for API endpoints and testing.
        """
        self.stats['total'] += 1
        
        # Validate content
        validation = self.validator.validate_content(raw_log)
        content = validation.sanitized_content or raw_log
        
        # Parse
        event = self._parse_with_best_parser(content)
        self._update_stats(event)
        
        return event
    
    def _parse_with_best_parser(self, content: str) -> CrashEvent:
        """
        Try parsers in priority order.
        
        Apple Engineering: Specific before generic.
        """
        for parser in self.parsers:
            if parser.can_parse(content):
                event = parser.parse(content)
                parser_name = parser.__class__.__name__
                print(f"  ✓ Parsed with {parser_name}")
                return event
        
        # Should never reach here (FallbackParser accepts everything)
        # But defensive programming says: handle it anyway
        print("  ⚠️  No parser matched - using emergency fallback")
        return FallbackParser().parse(content)
    
    def _update_stats(self, event: CrashEvent):
        """Update ingestion statistics."""
        status = event.ingestion_status
        if status == IngestionStatus.FULL_SUCCESS.value:
            self.stats['full_success'] += 1
        elif status == IngestionStatus.PARTIAL_SUCCESS.value:
            self.stats['partial_success'] += 1
        elif status == IngestionStatus.FALLBACK.value:
            self.stats['fallback'] += 1
        else:
            self.stats['failed'] += 1
    
    def get_statistics(self) -> Dict:
        """Get current ingestion statistics."""
        return self.stats.copy()
    
    def print_summary(self):
        """
        Print ingestion summary.
        
        Apple UX: Show user what happened.
        """
        total = self.stats['total']
        if total == 0:
            print("\nNo logs processed")
            return
        
        print("\n" + "="*60)
        print("INGESTION SUMMARY")
        print("="*60)
        print(f"Total logs processed: {total}")
        print(f"  ✅ Full success:     {self.stats['full_success']} "
              f"({self.stats['full_success']/total*100:.1f}%)")
        print(f"  ⚠️  Partial success:  {self.stats['partial_success']} "
              f"({self.stats['partial_success']/total*100:.1f}%)")
        print(f"  🔧 Fallback:         {self.stats['fallback']} "
              f"({self.stats['fallback']/total*100:.1f}%)")
        print(f"  ❌ Failed:           {self.stats['failed']} "
              f"({self.stats['failed']/total*100:.1f}%)")
        if self.stats['validation_failures'] > 0:
            print(f"  🚫 Validation fails: {self.stats['validation_failures']}")
        print("="*60)
    
    def save_results(self, events: List[CrashEvent],
                    output_path: str, format: str = 'json'):
        """
        Save parsed events to file.
        
        Supports JSON (default) and can be extended for Parquet.
        """
        if format == 'json':
            self._save_json(events, output_path)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def _save_json(self, events: List[CrashEvent], output_path: str):
        """Save events as JSON."""
        data = [event.to_dict() for event in events]
        
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        print(f"💾 Saved {len(events)} events to {output_path}")


# Convenience function for simple use cases
def parse_crash_log(log_content: str) -> CrashEvent:
    """
    Simple function to parse a single crash log.
    
    For quick testing and simple scripts.
    """
    pipeline = CrashLogPipeline()
    return pipeline.process_raw_log(log_content)
