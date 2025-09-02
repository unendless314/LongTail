#!/usr/bin/env python3
"""
Phase 6 command-line interface entry point.

Provides backward-compatible routing for both Click-based commands
and legacy argparse interface.
"""

import sys
from pathlib import Path

# Ensure 'src' package is importable when running as a script
sys.path.append(str(Path(__file__).resolve().parent))

from src.phase6.cli import cli, load_env
from src.phase6.cli.commands.legacy import create_argparse_main


def should_use_click_interface(args):
    """
    Determine if we should use Click interface or legacy argparse.
    
    Uses Click for:
    - No arguments or help/version flags
    - Explicit subcommands (luigi-flow, legacy)
    
    Uses legacy argparse for:
    - Direct parameter usage (backward compatibility)
    """
    if not args or args[0] in ['--help', '-h']:
        return True
    
    if args[0] in ['luigi-flow', 'legacy', 'stats', 'tools']:
        return True
        
    # If --input appears anywhere in args, use legacy mode for compatibility
    if any(arg.startswith('--input') for arg in args):
        return False
        
    return True


def main():
    """Main entry point with routing logic."""
    load_env()
    
    args = sys.argv[1:]
    
    if should_use_click_interface(args):
        # Use Click-based interface
        cli()
    else:
        # Use legacy argparse interface for backward compatibility
        legacy_main = create_argparse_main()
        legacy_main()


if __name__ == "__main__":
    main()