#!/usr/bin/env python3
"""
Events Report Tool for Phase 6 structured event logs.

Generates markdown summaries from logs/{run_id}.events.jsonl files.
Provides insights into processing statistics, errors, and execution flow.
"""
import argparse
import json
import sys
from collections import defaultdict, Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime


@dataclass
class EventStats:
    """Statistics extracted from event logs."""
    total_events: int = 0
    events_by_step: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    events_by_level: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    step_durations: Dict[str, int] = field(default_factory=dict)  # milliseconds
    processing_counts: Dict[str, Dict[str, int]] = field(default_factory=lambda: defaultdict(dict))
    errors: List[Dict] = field(default_factory=list)
    warnings: List[Dict] = field(default_factory=list)
    output_files: List[str] = field(default_factory=list)
    first_event_time: Optional[str] = None
    last_event_time: Optional[str] = None


class EventsReportGenerator:
    """Generate markdown reports from Phase 6 event logs."""
    
    def __init__(self):
        self.stats = EventStats()
    
    def parse_events_file(self, events_file: Path) -> EventStats:
        """Parse events JSONL file and extract statistics."""
        if not events_file.exists():
            raise FileNotFoundError(f"Events file not found: {events_file}")
        
        self.stats = EventStats()
        
        with events_file.open('r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    event = json.loads(line)
                    self._process_event(event)
                except json.JSONDecodeError as e:
                    print(f"Warning: Invalid JSON at line {line_num}: {e}", file=sys.stderr)
                    continue
        
        return self.stats
    
    def _process_event(self, event: Dict[str, Any]) -> None:
        """Process a single event and update statistics."""
        self.stats.total_events += 1
        
        # Extract basic fields
        step = event.get("step", "unknown")
        level = event.get("level", "info")
        event_type = event.get("event", "unknown")
        timestamp = event.get("ts")
        
        # Update counters
        self.stats.events_by_step[step] += 1
        self.stats.events_by_level[level] += 1
        
        # Track timestamps
        if timestamp:
            if not self.stats.first_event_time:
                self.stats.first_event_time = timestamp
            self.stats.last_event_time = timestamp
        
        # Process step durations
        if event_type == "step_complete" and "durations_ms" in event:
            duration_data = event["durations_ms"]
            if "step_total" in duration_data:
                self.stats.step_durations[step] = duration_data["step_total"]
        
        # Process counts
        if "counts" in event:
            counts = event["counts"]
            if step not in self.stats.processing_counts:
                self.stats.processing_counts[step] = {}
            self.stats.processing_counts[step].update(counts)
        
        # Collect errors and warnings
        if level == "error":
            self.stats.errors.append({
                "step": step,
                "event": event_type,
                "message": event.get("message", ""),
                "timestamp": timestamp
            })
        elif level == "warn":
            self.stats.warnings.append({
                "step": step,
                "event": event_type,
                "message": event.get("message", ""),
                "timestamp": timestamp
            })
        
        # Collect output files (support both new 'file_written' and legacy 'written' events)
        if (event_type == "file_written" or event_type == "written") and "file" in event:
            file_info = event["file"]
            if "output_path" in file_info:
                self.stats.output_files.append(file_info["output_path"])
    
    def _calculate_total_duration(self) -> Optional[int]:
        """Calculate total processing duration from first to last event."""
        if not self.stats.first_event_time or not self.stats.last_event_time:
            return None
        
        try:
            from dateutil import parser
            start = parser.parse(self.stats.first_event_time)
            end = parser.parse(self.stats.last_event_time)
            return int((end - start).total_seconds() * 1000)
        except (ImportError, Exception):
            # Fallback without dateutil
            return None
    
    def generate_markdown_report(self, run_id: str) -> str:
        """Generate markdown report from parsed statistics."""
        total_duration = self._calculate_total_duration()
        
        report = f"""# Phase 6 Events Report

**Run ID**: `{run_id}`  
**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Total Events**: {self.stats.total_events}

## ⏱️ Execution Summary

"""
        
        # Duration information
        if total_duration is not None:
            report += f"**Total Duration**: {total_duration:,}ms ({total_duration/1000:.1f}s)\n\n"
        
        if self.stats.step_durations:
            report += "**Step Durations**:\n"
            for step, duration in self.stats.step_durations.items():
                report += f"- {step}: {duration:,}ms ({duration/1000:.1f}s)\n"
            report += "\n"
        
        # Event breakdown
        report += "## 📊 Event Statistics\n\n"
        report += "### By Step\n"
        for step, count in sorted(self.stats.events_by_step.items()):
            report += f"- **{step}**: {count} events\n"
        
        report += "\n### By Level\n"
        for level, count in sorted(self.stats.events_by_level.items()):
            emoji = {"info": "ℹ️", "warn": "⚠️", "error": "❌"}.get(level, "📝")
            report += f"- {emoji} **{level}**: {count} events\n"
        
        # Processing counts
        if self.stats.processing_counts:
            report += "\n## 🔢 Processing Statistics\n\n"
            for step, counts in self.stats.processing_counts.items():
                if counts:
                    report += f"### {step.title()}\n"
                    for key, value in sorted(counts.items()):
                        report += f"- {key.replace('_', ' ').title()}: {value:,}\n"
                    report += "\n"
        
        # Errors
        if self.stats.errors:
            report += f"## ❌ Errors ({len(self.stats.errors)})\n\n"
            for i, error in enumerate(self.stats.errors[:10], 1):  # Show first 10
                report += f"{i}. **{error['step']}** - {error['event']}\n"
                if error.get('message'):
                    report += f"   - {error['message']}\n"
                if error.get('timestamp'):
                    report += f"   - Time: {error['timestamp']}\n"
                report += "\n"
            
            if len(self.stats.errors) > 10:
                report += f"... and {len(self.stats.errors) - 10} more errors\n\n"
        
        # Warnings
        if self.stats.warnings:
            report += f"## ⚠️ Warnings ({len(self.stats.warnings)})\n\n"
            for i, warning in enumerate(self.stats.warnings[:5], 1):  # Show first 5
                report += f"{i}. **{warning['step']}** - {warning['event']}\n"
                if warning.get('message'):
                    report += f"   - {warning['message']}\n"
                report += "\n"
            
            if len(self.stats.warnings) > 5:
                report += f"... and {len(self.stats.warnings) - 5} more warnings\n\n"
        
        # Output files
        if self.stats.output_files:
            report += f"## 📄 Output Files ({len(self.stats.output_files)})\n\n"
            for file_path in self.stats.output_files:
                report += f"- `{file_path}`\n"
            report += "\n"
        
        # Summary
        success_indicator = "✅" if not self.stats.errors else "❌"
        report += f"## {success_indicator} Summary\n\n"
        
        if not self.stats.errors and not self.stats.warnings:
            report += "✅ **Status**: Success - No errors or warnings detected\n"
        elif not self.stats.errors:
            report += f"⚠️ **Status**: Completed with {len(self.stats.warnings)} warnings\n"
        else:
            report += f"❌ **Status**: Failed with {len(self.stats.errors)} errors and {len(self.stats.warnings)} warnings\n"
        
        if self.stats.processing_counts:
            # Find key metrics across all steps
            total_processed = sum(
                counts.get('total_processed', counts.get('processed', counts.get('input_articles', 0)))
                for counts in self.stats.processing_counts.values()
            )
            if total_processed > 0:
                report += f"📈 **Articles Processed**: {total_processed:,}\n"
        
        if self.stats.output_files:
            report += f"📤 **Files Generated**: {len(self.stats.output_files)}\n"
        
        report += f"\n---\n*Generated by Phase 6 Events Report Tool*"
        
        return report


def main():
    parser = argparse.ArgumentParser(
        description="Generate markdown reports from Phase 6 event logs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate report from specific run
  python tools/events_report.py --run-id 20250902T120000Z-abc123
  
  # Generate report from events file directly
  python tools/events_report.py --file logs/20250902T120000Z-abc123.events.jsonl
  
  # Save report to file
  python tools/events_report.py --run-id 20250902T120000Z-abc123 --output report.md
        """
    )
    
    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--run-id', 
        help='Run ID to generate report for (looks for logs/{run_id}.events.jsonl)'
    )
    input_group.add_argument(
        '--file', '-f',
        type=Path,
        help='Direct path to events JSONL file'
    )
    
    # Output options
    parser.add_argument(
        '--output', '-o',
        type=Path,
        help='Output markdown file (default: print to stdout)'
    )
    
    parser.add_argument(
        '--logs-root',
        default='logs',
        help='Root directory for log files (default: logs)'
    )
    
    args = parser.parse_args()
    
    # Determine events file path
    if args.run_id:
        logs_dir = Path(args.logs_root)
        events_file = logs_dir / f"{args.run_id}.events.jsonl"
        report_run_id = args.run_id
    else:
        events_file = args.file
        # Extract run_id from filename if possible
        report_run_id = events_file.stem.replace('.events', '') if events_file else 'unknown'
    
    # Validate events file exists
    if not events_file.exists():
        print(f"Error: Events file not found: {events_file}", file=sys.stderr)
        return 1
    
    try:
        # Generate report
        generator = EventsReportGenerator()
        generator.parse_events_file(events_file)
        report = generator.generate_markdown_report(report_run_id)
        
        # Output report
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(report, encoding='utf-8')
            print(f"Report generated: {args.output}")
        else:
            print(report)
        
        return 0
        
    except Exception as e:
        print(f"Error generating report: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())