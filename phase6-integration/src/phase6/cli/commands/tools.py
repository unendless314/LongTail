#!/usr/bin/env python3
"""
Phase 6 CLI tools commands.

Provides csv-validate and csv-normalize commands wrapping tools/csv_validator.py functionality.
"""
import sys
import json
from pathlib import Path
from typing import Optional

import click

# Import CSV validator using relative import strategy
try:
    from tools.csv_validator import CSVValidator
except ImportError:
    # Fallback: add project root to sys.path
    project_root = Path(__file__).parent.parent.parent.parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    from tools.csv_validator import CSVValidator


@click.group(name="tools")
def tools_cli():
    """Phase 6 CSV validation and normalization tools."""
    pass


@tools_cli.command("csv-validate")
@click.option(
    '--input', '-i',
    type=click.Path(exists=True, path_type=Path),
    required=True,
    help='Input CSV file to validate'
)
@click.option(
    '--summary-json',
    type=click.Path(path_type=Path),
    help='Output path for JSON validation summary (for CI use)'
)
@click.option(
    '--timezone-fallback',
    default='+00:00',
    help='Default timezone for naive datetime values (default: +00:00)'
)
@click.option(
    '--strict',
    is_flag=True,
    help='Strict mode: treat warnings as errors'
)
@click.option(
    '--fail-under',
    type=float,
    default=0.5,
    help='Success rate threshold, exit code 1 if below (default: 0.5)'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Enable verbose logging'
)
@click.pass_context
def csv_validate_cmd(
    ctx,
    input: Path,
    summary_json: Optional[Path],
    timezone_fallback: str,
    strict: bool,
    fail_under: float,
    verbose: bool
):
    """
    Validate Phase 1 → Phase 6 input CSV files.
    
    Validates CSV format, field mapping, data quality, and generates
    detailed validation reports. Exit code 0 for success, 1 for failure.
    
    Examples:
    \b
      # Basic validation
      python run.py tools csv-validate -i data/export.csv
    
      # Generate JSON report for CI
      python run.py tools csv-validate -i data/export.csv --summary-json report.json
    
      # Strict mode with custom threshold
      python run.py tools csv-validate -i data/export.csv --strict --fail-under 0.8
    """
    try:
        # Initialize validator
        validator = CSVValidator(timezone_fallback=timezone_fallback)
        
        # Process CSV
        summary, _ = validator.validate_and_normalize(input, output_path=None)
        
        # Apply strict mode logic: treat warnings as errors
        effective_errors = summary.errors.copy()
        if strict and summary.warnings:
            effective_errors.extend(summary.warnings)
        
        # Print summary to console
        click.echo(f"\n📊 CSV Validation Summary")
        click.echo(f"{'='*50}")
        click.echo(f"📁 Input file: {input}")
        click.echo(f"📈 Total records: {summary.total_records}")
        click.echo(f"✅ Valid records: {summary.valid_records}")
        click.echo(f"❌ Skipped records: {summary.skipped_records}")
        click.echo(f"🎯 Success rate: {summary.success_rate:.1%}")
        
        if summary.field_mapping:
            click.echo(f"\n🔄 Field mapping:")
            for canonical, actual in summary.field_mapping.items():
                if actual:
                    click.echo(f"  {canonical} ← {actual}")
        
        if summary.timezone_fixes or summary.url_fixes:
            click.echo(f"\n🔧 Data fixes applied:")
            if summary.timezone_fixes:
                click.echo(f"  Timezone normalizations: {summary.timezone_fixes}")
            if summary.url_fixes:
                click.echo(f"  URL normalizations: {summary.url_fixes}")
        
        if summary.warnings:
            click.echo(f"\n⚠️  Warnings: {len(summary.warnings)}")
            for warning in summary.warnings[:3]:  # Show first 3
                click.echo(f"  • {warning}")
            if len(summary.warnings) > 3:
                click.echo(f"  ... and {len(summary.warnings) - 3} more")
        
        if summary.errors:
            click.echo(f"\n🚨 Errors: {len(summary.errors)}")
            for error in summary.errors[:3]:  # Show first 3
                click.echo(f"  • {error}")
            if len(summary.errors) > 3:
                click.echo(f"  ... and {len(summary.errors) - 3} more")
        
        # Write JSON summary if requested
        if summary_json:
            report = validator.generate_summary_report(summary)
            summary_json.parent.mkdir(parents=True, exist_ok=True)
            summary_json.write_text(
                json.dumps(report, ensure_ascii=False, indent=2),
                encoding='utf-8'
            )
            click.echo(f"📋 Summary report: {summary_json}")
        
        # Determine success/failure
        has_errors = len(effective_errors) > 0
        below_threshold = summary.success_rate < fail_under
        
        if has_errors or below_threshold:
            if strict and summary.warnings:
                click.echo(f"\n❌ Validation failed (strict mode: warnings treated as errors)")
            elif below_threshold:
                click.echo(f"\n❌ Validation failed (success rate {summary.success_rate:.1%} < {fail_under:.1%})")
            else:
                click.echo(f"\n❌ Validation failed ({len(effective_errors)} errors)")
            
            raise click.ClickException("CSV validation failed")
        else:
            click.echo(f"\n✅ Validation successful!")
            
    except Exception as e:
        if isinstance(e, click.ClickException):
            raise
        raise click.ClickException(f"Error processing CSV: {e}")


@tools_cli.command("csv-normalize")
@click.option(
    '--input', '-i',
    type=click.Path(exists=True, path_type=Path),
    required=True,
    help='Input CSV file to normalize'
)
@click.option(
    '--output', '-o',
    type=click.Path(path_type=Path),
    help='Output CSV file path'
)
@click.option(
    '--timezone-fallback',
    default='+00:00',
    help='Default timezone for naive datetime values (default: +00:00)'
)
@click.option(
    '--overwrite',
    is_flag=True,
    help='Allow overwriting existing output file'
)
@click.option(
    '--stdout',
    is_flag=True,
    help='Output normalized CSV to stdout (for pipeline processing)'
)
@click.option(
    '--all-fields',
    is_flag=True,
    help='Output all 9 canonical fields even if missing from input (CI-friendly)'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Enable verbose logging'
)
@click.pass_context
def csv_normalize_cmd(
    ctx,
    input: Path,
    output: Optional[Path],
    timezone_fallback: str,
    overwrite: bool,
    stdout: bool,
    all_fields: bool,
    verbose: bool
):
    """
    Normalize Phase 1 → Phase 6 CSV files to standard format.
    
    Outputs CSV with canonical field order and clean data format.
    Supports stdout output for pipeline processing.
    
    Examples:
    \b
      # Normalize to file
      python run.py tools csv-normalize -i data/export.csv -o clean.csv
    
      # Pipeline processing
      python run.py tools csv-normalize -i data/export.csv --stdout | head -5
      
      # Custom timezone with overwrite
      python run.py tools csv-normalize -i data/export.csv -o clean.csv --timezone-fallback "+08:00" --overwrite
      
      # CI-friendly: output all 9 fields even if missing
      python run.py tools csv-normalize -i data/export.csv --stdout --all-fields
    """
    try:
        # Validate arguments
        if not output and not stdout:
            raise click.ClickException("Either --output or --stdout must be specified")
        
        if output and stdout:
            raise click.ClickException("Cannot specify both --output and --stdout")
        
        if output and output.exists() and not overwrite:
            raise click.ClickException(f"Output file exists: {output}. Use --overwrite to force.")
        
        # Initialize validator
        validator = CSVValidator(timezone_fallback=timezone_fallback)
        
        # Process CSV
        if stdout:
            # For stdout mode, use a temporary output path
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w+', suffix='.csv', delete=False) as tmp_file:
                temp_path = Path(tmp_file.name)
            
            try:
                summary, output_file = validator.validate_and_normalize(input, temp_path, all_fields)
                
                # Read and output to stdout
                normalized_content = temp_path.read_text(encoding='utf-8')
                click.echo(normalized_content.rstrip())  # Remove trailing newline
                
                # Clean up temp file
                temp_path.unlink()
                
                if verbose:
                    click.echo(f"\n📊 Processed {summary.total_records} records, {summary.valid_records} kept", err=True)
                    
            except Exception:
                # Clean up temp file on error
                if temp_path.exists():
                    temp_path.unlink()
                raise
        else:
            # Regular file output mode
            summary, output_file = validator.validate_and_normalize(input, output, all_fields)
            
            # Show processing summary
            click.echo(f"📊 CSV Normalization Complete")
            click.echo(f"📁 Input: {input}")
            click.echo(f"📄 Output: {output_file}")
            click.echo(f"📈 Records processed: {summary.total_records}")
            click.echo(f"✅ Records kept: {summary.valid_records}")
            click.echo(f"🎯 Success rate: {summary.success_rate:.1%}")
            
            if summary.field_mapping and verbose:
                click.echo(f"\n🔄 Field mapping:")
                for canonical, actual in summary.field_mapping.items():
                    if actual:
                        click.echo(f"  {canonical} ← {actual}")
            
            if summary.warnings and verbose:
                click.echo(f"\n⚠️  Warnings: {len(summary.warnings)}")
                for warning in summary.warnings[:3]:
                    click.echo(f"  • {warning}")
            
            if summary.errors:
                click.echo(f"\n🚨 Errors: {len(summary.errors)}")
                for error in summary.errors[:3]:
                    click.echo(f"  • {error}")
        
        # Check for failure conditions
        if summary.errors or summary.success_rate < 0.5:
            raise click.ClickException("Normalization completed with errors or low success rate")
        
    except Exception as e:
        if isinstance(e, click.ClickException):
            raise
        raise click.ClickException(f"Error normalizing CSV: {e}")