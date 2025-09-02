"""
Legacy CLI command for backward compatibility.

Provides the original interface for Phase 6 processing.
"""

import argparse
from types import SimpleNamespace

import click

from ..orchestration import legacy_runner
from ..parsers.args import get_export_format_default


@click.command()
@click.option('--input', required=True, help='Input CSV path')
@click.option('--dry-run', is_flag=True, help='Enable dry-run synthetic mode')
@click.option('--format', default='json', help='Compatibility flag (ignored): json')
@click.option('--export-format', help='Optional human-readable export (csv/none)')
@click.option('--steps', default='1,2,3', help='Comma-separated steps to run (default: 1,2,3)')
@click.option('--crawl-mode', help='Override CRAWL_MODE env var for this run (stub|live|crawl4ai)')
def legacy_cli(input, dry_run, format, export_format, steps, crawl_mode):
    """Legacy processing interface (equivalent to original run.py main)."""
    
    # Convert click args to namespace object for legacy_runner compatibility
    args = SimpleNamespace(
        input=input,
        dry_run=dry_run,
        format=format,
        export_format=export_format or get_export_format_default(),
        steps=steps,
        crawl_mode=crawl_mode
    )
    
    # Call the extracted business logic
    legacy_runner.run(args)


def create_argparse_main():
    """Create argparse-based main for backward compatibility."""
    def main():
        from ...utils.env import get_env_with_fallback
        
        ap = argparse.ArgumentParser(description="Phase 6 runner (minimal dry-run)")
        ap.add_argument("--input", required=True, help="Input CSV path")
        ap.add_argument("--dry-run", action="store_true", help="Enable dry-run synthetic mode")
        ap.add_argument("--format", default="json", help="Compatibility flag (ignored): json")
        ap.add_argument("--export-format", default=get_export_format_default(), help="Optional human-readable export (csv/none)")
        ap.add_argument("--steps", default="1,2,3", help="Comma-separated steps to run (default: 1,2,3)")
        ap.add_argument("--crawl-mode", help="Override CRAWL_MODE env var for this run (stub|live|crawl4ai)")
        args = ap.parse_args()

        # Call the extracted business logic
        legacy_runner.run(args)
    
    return main