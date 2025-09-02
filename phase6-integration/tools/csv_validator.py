#!/usr/bin/env python3
"""
CSV validation and normalization tool for Phase 6.

Validates and normalizes Phase 1 → Phase 6 input CSV files, reusing input_adapter logic.
Outputs standardized CSV and validation summary.
"""
import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import logging

# Import from input_adapter for consistency
sys.path.append(str(Path(__file__).parent.parent))
from src.phase6.core.input_adapter import process_csv, ALIASES


@dataclass 
class ValidationSummary:
    """Summary of CSV validation and normalization."""
    total_records: int
    valid_records: int
    skipped_records: int
    field_mapping: Dict[str, Optional[str]]
    timezone_fixes: int
    url_fixes: int
    errors: List[str]
    warnings: List[str]
    
    @property
    def success_rate(self) -> float:
        if self.total_records == 0:
            return 1.0
        return self.valid_records / self.total_records


class CSVValidator:
    """CSV validator and normalizer using input_adapter logic."""
    
    def __init__(self, timezone_fallback: str = "+00:00"):
        self.timezone_fallback = timezone_fallback
        self.logger = logging.getLogger(__name__)
    
    def validate_and_normalize(
        self, 
        input_path: Path, 
        output_path: Optional[Path] = None,
        all_fields: bool = False
    ) -> Tuple[ValidationSummary, Optional[Path]]:
        """
        Validate and normalize CSV file.
        
        Args:
            input_path: Input CSV file path
            output_path: Output CSV file path (optional)
            
        Returns:
            Tuple of (validation_summary, output_file_path)
        """
        if not input_path.exists():
            raise FileNotFoundError(f"Input CSV file not found: {input_path}")
        
        self.logger.info(f"Processing CSV file: {input_path}")
        
        # Use input_adapter logic to process the CSV
        try:
            items, field_mapping, counters, events = process_csv(
                input_path, self.timezone_fallback
            )
            
            # Extract statistics from counters and events
            total_records = counters.get('records_total', 0)
            valid_records = counters.get('records_kept', 0)
            skipped_records = counters.get('records_skipped', 0)
            
            # Count fixes and issues from events
            timezone_fixes = sum(1 for e in events if 'timezone' in e.get('event', ''))
            url_fixes = sum(1 for e in events if 'url' in e.get('event', ''))
            
            errors = [e['event'] for e in events if e.get('level') == 'error']
            warnings = [e['event'] for e in events if e.get('level') == 'warn']
            
            # Create validation summary
            summary = ValidationSummary(
                total_records=total_records,
                valid_records=valid_records,
                skipped_records=skipped_records,
                field_mapping=field_mapping,
                timezone_fixes=timezone_fixes,
                url_fixes=url_fixes,
                errors=errors,
                warnings=warnings
            )
            
            # Write normalized CSV if requested
            output_file_path = None
            if output_path:
                output_file_path = self._write_normalized_csv(items, field_mapping, output_path, all_fields)
                
            return summary, output_file_path
            
        except Exception as e:
            self.logger.error(f"Error processing CSV: {e}")
            raise
    
    def _write_normalized_csv(
        self, 
        items: List[Dict], 
        field_mapping: Dict[str, Optional[str]], 
        output_path: Path,
        all_fields: bool = False
    ) -> Path:
        """Write normalized CSV output."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Define canonical field order (fixed 9-field output as per spec)
        canonical_fields = [
            'id', 'title', 'url', 'publish_time', 'source', 'project_name',
            'relevance_score', 'urgency', 'confidence'
        ]
        
        # Filter to only fields that were found in the input, unless --all-fields
        if all_fields:
            output_fields = canonical_fields
        else:
            output_fields = [f for f in canonical_fields if field_mapping.get(f)]
        
        with output_path.open('w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=output_fields)
            writer.writeheader()
            
            for item in items:
                # Extract only the fields that should be in output
                # Write empty string for None values to avoid literal 'None' in CSV
                row = {field: ("" if item.get(field) is None else item.get(field)) for field in output_fields}
                writer.writerow(row)
        
        self.logger.info(f"Normalized CSV written to: {output_path}")
        return output_path
    
    def generate_summary_report(self, summary: ValidationSummary) -> Dict[str, Any]:
        """Generate detailed validation summary report."""
        return {
            "validation_summary": {
                "total_records": summary.total_records,
                "valid_records": summary.valid_records,
                "skipped_records": summary.skipped_records,
                "success_rate": round(summary.success_rate, 3)
            },
            "field_mapping": {
                canonical: actual for canonical, actual in summary.field_mapping.items()
                if actual is not None
            },
            "data_quality": {
                "timezone_fixes_applied": summary.timezone_fixes,
                "url_fixes_applied": summary.url_fixes,
                "total_errors": len(summary.errors),
                "total_warnings": len(summary.warnings)
            },
            "supported_field_aliases": ALIASES,
            "errors": summary.errors,
            "warnings": summary.warnings
        }


def main():
    parser = argparse.ArgumentParser(
        description="Validate and normalize Phase 1 → Phase 6 CSV inputs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Validate CSV and show summary
  python tools/csv_validator.py --input data.csv
  
  # Validate and create normalized output
  python tools/csv_validator.py --input data.csv --output clean_data.csv
  
  # Generate JSON summary report
  python tools/csv_validator.py --input data.csv --summary-json report.json
  
  # Use custom timezone fallback
  python tools/csv_validator.py --input data.csv --timezone-fallback "+08:00"
        """
    )
    
    parser.add_argument(
        '--input', '-i',
        type=Path,
        required=True,
        help='Input CSV file to validate'
    )
    
    parser.add_argument(
        '--output', '-o',
        type=Path,
        help='Output path for normalized CSV'
    )
    
    parser.add_argument(
        '--summary-json',
        type=Path,
        help='Output path for JSON validation summary'
    )
    
    parser.add_argument(
        '--timezone-fallback',
        default='+00:00',
        help='Default timezone for naive datetime values (default: +00:00)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(levelname)s: %(message)s'
    )
    
    # Initialize validator
    validator = CSVValidator(timezone_fallback=args.timezone_fallback)
    
    try:
        # Process CSV
        summary, output_file = validator.validate_and_normalize(
            args.input, args.output
        )
        
        # Print summary to console
        print(f"\n📊 CSV Validation Summary")
        print(f"{'='*50}")
        print(f"📁 Input file: {args.input}")
        print(f"📈 Total records: {summary.total_records}")
        print(f"✅ Valid records: {summary.valid_records}")
        print(f"❌ Skipped records: {summary.skipped_records}")
        print(f"🎯 Success rate: {summary.success_rate:.1%}")
        
        if summary.field_mapping:
            print(f"\n🔄 Field mapping:")
            for canonical, actual in summary.field_mapping.items():
                if actual:
                    print(f"  {canonical} ← {actual}")
        
        if summary.timezone_fixes or summary.url_fixes:
            print(f"\n🔧 Data fixes applied:")
            if summary.timezone_fixes:
                print(f"  Timezone normalizations: {summary.timezone_fixes}")
            if summary.url_fixes:
                print(f"  URL normalizations: {summary.url_fixes}")
        
        if summary.warnings:
            print(f"\n⚠️  Warnings: {len(summary.warnings)}")
            for warning in summary.warnings[:3]:  # Show first 3
                print(f"  • {warning}")
            if len(summary.warnings) > 3:
                print(f"  ... and {len(summary.warnings) - 3} more")
        
        if summary.errors:
            print(f"\n🚨 Errors: {len(summary.errors)}")
            for error in summary.errors[:3]:  # Show first 3
                print(f"  • {error}")
            if len(summary.errors) > 3:
                print(f"  ... and {len(summary.errors) - 3} more")
        
        if output_file:
            print(f"\n📄 Normalized CSV: {output_file}")
        
        # Write JSON summary if requested
        if args.summary_json:
            report = validator.generate_summary_report(summary)
            args.summary_json.parent.mkdir(parents=True, exist_ok=True)
            args.summary_json.write_text(
                json.dumps(report, ensure_ascii=False, indent=2), 
                encoding='utf-8'
            )
            print(f"📋 Summary report: {args.summary_json}")
        
        # Exit with appropriate code
        if summary.errors or summary.success_rate < 0.5:
            print(f"\n❌ Validation failed (success rate: {summary.success_rate:.1%})")
            sys.exit(1)
        else:
            print(f"\n✅ Validation successful!")
            sys.exit(0)
            
    except Exception as e:
        print(f"\n💥 Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
