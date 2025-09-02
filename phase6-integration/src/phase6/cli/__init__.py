"""
Phase 6 CLI package.

Provides command-line interface for Phase 6 workflow orchestration.
"""

import click
from dotenv import load_dotenv


def load_env() -> None:
    """Load environment variables from .env file."""
    load_dotenv(override=False)


@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.pass_context
def cli(ctx, verbose):
    """Phase 6 intelligent analysis system."""
    ctx.ensure_object(dict)
    ctx.obj['verbose'] = verbose
    load_env()


# Register commands
from .commands.legacy import legacy_cli
from .commands.luigi_flow import luigi_flow
from .commands.tools import tools_cli
from .commands.stats import stats_cli

cli.add_command(legacy_cli, name="legacy")
cli.add_command(luigi_flow)
cli.add_command(tools_cli, name="tools")
cli.add_command(stats_cli, name="stats")