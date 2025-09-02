"""
Luigi workflow command for Phase 6.

Provides idempotent, resumable execution using Luigi orchestration.
"""

import os
from pathlib import Path

import click

from ...core.hash_basis import build_hash_basis
from ...utils.timezone import now_utc_iso, compact_ts
from ...version import SCHEMA_VERSION
from ...luigi.path_resolver import PathResolver


@click.command(name="luigi-flow")
@click.option('--input-file', required=True, help='Path to input CSV file')
@click.option('--run-id', help='Override run ID (default: auto-generated from timestamp)')
@click.option('--paramhash6', help='Override parameter hash (default: computed from inputs)')
@click.option('--schema-version', default=SCHEMA_VERSION, help='Output schema version')
@click.option('--force', is_flag=True, help='Force re-execution even if output exists')
@click.option('--strict/--no-strict', default=True, help='Enable/disable strict validation')
@click.option('--processing-mode', default='balanced', 
              type=click.Choice(['economy', 'balanced', 'precision']),
              help='Processing mode')
@click.option('--crawl-mode', default='stub',
              type=click.Choice(['stub', 'live', 'crawl4ai']),
              help='Crawling mode')
@click.option('--concurrency', default=4, type=int, help='Maximum concurrent operations')
@click.option('--step', default='pipeline',
              type=click.Choice(['step1', 'step2', 'step3', 'pipeline']),
              help='Specific step to run (default: full pipeline)')
@click.option('--local-scheduler/--central-scheduler', default=True,
              help='Use local Luigi scheduler vs central scheduler')
@click.option('--workers', default=1, type=int, help='Number of Luigi workers')
@click.pass_context
def luigi_flow(ctx, input_file, run_id, paramhash6, schema_version, force, strict,
               processing_mode, crawl_mode, concurrency, step, local_scheduler, workers):
    """Run Phase 6 workflow using Luigi orchestration.
    
    This command provides idempotent, resumable execution of the Phase 6 analysis pipeline
    using Luigi task orchestration. Tasks automatically detect existing outputs and skip
    re-execution unless --force is used.
    
    Examples:
    
    # Run complete pipeline
    python run.py luigi-flow --input-file data/input.csv
    
    # Run only Step 2 (requires Step 1 to exist)
    python run.py luigi-flow --input-file data/input.csv --step step2
    
    # Force re-execution with live crawling
    python run.py luigi-flow --input-file data/input.csv --force --crawl-mode live
    
    # Run with high concurrency and precision mode
    python run.py luigi-flow --input-file data/input.csv --processing-mode precision --concurrency 8
    """
    try:
        import luigi
        from ...luigi.tasks import Step1Task, Step2Task, Step3Task, Phase6Pipeline
    except ImportError as e:
        raise click.ClickException(f"Luigi not available: {e}")
    
    # Validate input file
    input_path = Path(input_file)
    if not input_path.exists():
        raise click.ClickException(f"Input file not found: {input_file}")
    
    # Generate run_id and paramhash6 if not provided
    if not run_id or not paramhash6:
        hash_basis, computed_paramhash6 = build_hash_basis(input_path, dry_run=(crawl_mode == 'stub'))
        
        if not run_id:
            generated_at = now_utc_iso()
            run_id = f"{compact_ts(generated_at)}-{computed_paramhash6}"
        
        if not paramhash6:
            paramhash6 = computed_paramhash6
    
    # Set environment variables for tasks
    os.environ['PROCESSING_MODE'] = processing_mode
    os.environ['CRAWL_MODE'] = crawl_mode
    os.environ['CONCURRENT_REQUESTS'] = str(concurrency)
    
    if ctx.obj['verbose']:
        click.echo(f"Starting Luigi workflow:")
        click.echo(f"  Run ID: {run_id}")
        click.echo(f"  Parameter hash: {paramhash6}")
        click.echo(f"  Input file: {input_file}")
        click.echo(f"  Step: {step}")
        click.echo(f"  Processing mode: {processing_mode}")
        click.echo(f"  Crawl mode: {crawl_mode}")
        click.echo(f"  Concurrency: {concurrency}")
    
    # Create task based on step selection
    task_params = {
        'run_id': run_id,
        'paramhash6': paramhash6,
        'schema_version': schema_version,
        'input_file': str(input_path),
        'force': force,
        'strict_validation': strict,
        'processing_mode': processing_mode,
        'crawl_mode': crawl_mode,
        'concurrency': concurrency
    }
    
    if step == 'step1':
        task = Step1Task(**task_params)
    elif step == 'step2':
        task = Step2Task(**task_params)
    elif step == 'step3':
        task = Step3Task(**task_params)
    else:  # pipeline
        task = Phase6Pipeline(**task_params)
    
    # Configure Luigi
    luigi_config = {
        'local_scheduler': local_scheduler,
        'workers': workers,
        'log_level': 'INFO',
        'no_lock': True  # Use no_lock instead of no_configure_logging
    }
    
    if ctx.obj['verbose']:
        luigi_config['log_level'] = 'DEBUG'
    
    # Run Luigi build
    try:
        result = luigi.build([task], **luigi_config)
        
        if result:
            click.echo(f"✅ Luigi workflow completed successfully!")
            if ctx.obj['verbose']:
                path_resolver = PathResolver()
                output_dir = path_resolver.get_run_directory(run_id)
                click.echo(f"Run outputs are in: {output_dir}/")
        else:
            click.echo("❌ Luigi workflow failed or was interrupted")
            raise click.ClickException("Workflow execution failed")
            
    except KeyboardInterrupt:
        click.echo("\n🛑 Workflow interrupted by user")
        raise click.Abort()
    except Exception as e:
        raise click.ClickException(f"Luigi workflow error: {e}")