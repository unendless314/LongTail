"""
Luigi task implementations for Phase 6 workflow orchestration.

Provides Step1Task, Step2Task, and Step3Task that wrap existing writer functions
with idempotent, resumable execution using pattern-based completion detection
and atomic file operations with .done markers.
"""

from __future__ import annotations

import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

import luigi
from luigi import Task, Parameter, BoolParameter, IntParameter

from ..core.input_adapter import process_csv  
from ..core.hash_basis import build_hash_basis
from ..writers.step_writers import write_step1, write_step2, write_step3
from ..utils.timezone import now_utc_iso
from ..utils.env import patched_env
from .path_resolver import PathResolver, create_path_resolver
from .validation import FileValidator, PatternTarget, create_done_marker, ValidationResult
from .constants import STEP1, STEP2, STEP3, PIPELINE

logger = logging.getLogger(__name__)


class Phase6BaseTask(Task):
    """
    Base task class for Phase 6 workflow with common parameters and behavior.
    
    Provides standard Luigi parameters and helper methods for all Phase 6 tasks.
    Implements idempotent execution with pattern-based completion detection.
    """
    
    # Core parameters
    run_id = Parameter(description="Run identifier for this execution")
    paramhash6 = Parameter(description="6-character parameter hash for idempotency")
    schema_version = Parameter(default="1.0.0", description="Output schema version")
    input_file = Parameter(description="Path to input file")
    
    # Execution control
    force = BoolParameter(default=False, description="Force re-execution even if output exists")
    strict_validation = BoolParameter(default=True, description="Enable strict schema validation")
    
    # Processing parameters
    processing_mode = Parameter(default="balanced", description="Processing mode (economy/balanced/precision)")
    crawl_mode = Parameter(default="stub", description="Crawling mode (stub/live)")
    concurrency = IntParameter(default=4, description="Maximum concurrent operations")
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.path_resolver = create_path_resolver()
        self.file_validator = FileValidator()
        self._output_target = None
    
    def output(self) -> PatternTarget:
        """Return Luigi target for this task's output."""
        if self._output_target is None:
            self._output_target = PatternTarget(
                path_resolver=self.path_resolver,
                run_id=self.run_id,
                paramhash6=self.paramhash6,
                schema_version=self.schema_version,
                step=self.get_step_name(),
                use_done_marker=True,
                strict_validation=self.strict_validation,
                file_validator=self.file_validator
            )
        return self._output_target
    
    def complete(self) -> bool:
        """
        Check if task is complete using pattern matching and validation.
        
        Returns False if force=True to enable re-execution.
        """
        if self.force:
            logger.info(f"Force mode enabled, marking {self.__class__.__name__} as incomplete")
            return False
        
        return self.output().exists()
    
    def get_step_name(self) -> str:
        """Get step name for this task type. Override in subclasses."""
        raise NotImplementedError("Subclasses must implement get_step_name()")
    
    def get_output_directory(self) -> Path:
        """Get output directory for this task."""
        return self.path_resolver.get_run_directory(self.run_id)
    
    def load_input_data(self) -> List[Dict[str, Any]]:
        """Load and parse input data. Override in subclasses if needed."""
        input_path = Path(self.input_file)
        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {self.input_file}")
        
        # Use process_csv function from input_adapter
        items, _, _, _ = process_csv(input_path, "+00:00", threshold=7.0)
        return items
    
    def create_metadata(self, additional_params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Create metadata dict for output files."""
        params = {
            "processing_mode": self.processing_mode,
            "crawl_mode": self.crawl_mode,
            "concurrency": self.concurrency,
            "force": self.force,
            "strict_validation": self.strict_validation
        }
        
        if additional_params:
            params.update(additional_params)
        
        return params
    
    def write_output_files(self) -> List[Path]:
        """Write output files for this task. Override in subclasses."""
        raise NotImplementedError("Subclasses must implement write_output_files()")
    
    def validate_outputs(self, output_files: List[Path]) -> List[ValidationResult]:
        """Validate output files."""
        results = []
        step_name = self.get_step_name()
        
        for file_path in output_files:
            if step_name == STEP2:
                # Step2 has JSONL and meta files
                if file_path.suffix == ".jsonl":
                    file_type = "step2_jsonl"
                elif file_path.name.endswith(".meta.json"):
                    file_type = "step2_meta"
                else:
                    file_type = "step2_jsonl"  # Default fallback
            else:
                file_type = step_name
            
            result = self.file_validator.validate_file(
                file_path, file_type, self.strict_validation
            )
            results.append(result)
        
        return results
    
    def run(self):
        """
        Main task execution with atomic output and .done marker creation.
        
        This method orchestrates the complete task execution:
        1. Write output files using existing writer functions
        2. Validate outputs
        3. Create .done marker atomically
        """
        logger.info(f"Starting {self.__class__.__name__} - {self.run_id}")
        
        try:
            # Ensure output directory exists
            output_dir = self.get_output_directory()
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Write output files
            output_files = self.write_output_files()
            
            # Validate outputs
            validation_results = self.validate_outputs(output_files)
            
            # Check if any validation failed in strict mode
            failed_validations = [r for r in validation_results if not r.valid]
            if failed_validations and self.strict_validation:
                error_msg = f"Output validation failed: {[r.errors for r in failed_validations]}"
                logger.error(error_msg)
                raise RuntimeError(error_msg)
            
            # Create .done marker
            done_path = self.path_resolver.get_done_marker_path(
                self.run_id, self.paramhash6, self.schema_version, self.get_step_name()
            )
            
            metadata = {
                "task_class": self.__class__.__name__,
                "parameters": {
                    "run_id": self.run_id,
                    "paramhash6": self.paramhash6,
                    "schema_version": self.schema_version,
                    "input_file": self.input_file,
                    "processing_mode": self.processing_mode,
                    "crawl_mode": self.crawl_mode,
                    "concurrency": self.concurrency
                },
                "execution_summary": {
                    "files_created": len(output_files),
                    "validation_passed": len([r for r in validation_results if r.valid]),
                    "validation_failed": len(failed_validations)
                }
            }
            
            create_done_marker(done_path, output_files, validation_results, metadata)
            
            logger.info(f"Completed {self.__class__.__name__} - created {len(output_files)} files")
            
        except Exception as e:
            logger.error(f"Error in {self.__class__.__name__}: {e}")
            # Clean up any partial outputs on failure
            # Note: .done marker is not created on failure, so Luigi will retry
            raise e


class Step1Task(Phase6BaseTask):
    """
    Step 1: Title filtering task.
    
    Wraps write_step1() with Luigi orchestration, creating JSON output
    with relevant articles identified by AI analysis.
    """
    
    def get_step_name(self) -> str:
        return STEP1
    
    def write_output_files(self) -> List[Path]:
        """Execute Step 1 title filtering."""
        # Load input data
        input_data = self.load_input_data()
        logger.info(f"Step1Task processing {len(input_data)} input items")
        
        # Create parameters for writer
        params = self.create_metadata({
            "threshold": float(os.getenv("RELEVANCE_THRESHOLD", "5.0")),
            "dry_run": self.crawl_mode == "stub"
        })
        
        # Call existing writer function
        output_file = write_step1(
            out_dir=self.get_output_directory(),
            run_id=self.run_id,
            paramhash6=self.paramhash6,
            schema_version=self.schema_version,
            generated_at=now_utc_iso(),
            input_file=self.input_file,
            params=params,
            items=input_data
        )
        
        return [output_file]


class Step2Task(Phase6BaseTask):
    """
    Step 2: Content crawling and extraction task.
    
    Depends on Step1Task and wraps write_step2() with Luigi orchestration,
    creating JSONL output with crawled content and meta.json with statistics.
    """
    
    def requires(self):
        """Declare dependency on Step1Task."""
        return Step1Task(
            run_id=self.run_id,
            paramhash6=self.paramhash6,
            schema_version=self.schema_version,
            input_file=self.input_file,
            force=self.force,
            strict_validation=self.strict_validation,
            processing_mode=self.processing_mode,
            crawl_mode=self.crawl_mode,
            concurrency=self.concurrency
        )
    
    def get_step_name(self) -> str:
        return STEP2
    
    def load_step1_data(self) -> List[Dict[str, Any]]:
        """Load Step 1 output data."""
        step1_files = self.path_resolver.get_step1_files(
            self.run_id, self.paramhash6, self.schema_version
        )
        
        if not step1_files:
            raise RuntimeError(f"No Step 1 files found for {self.run_id}/{self.paramhash6}")
        
        # Use most recent Step 1 file
        step1_file = step1_files[0]
        
        with step1_file.path.open('r', encoding='utf-8') as f:
            data = json.load(f)
        
        return data.get("relevant_articles", [])
    
    def write_output_files(self) -> List[Path]:
        """Execute Step 2 content crawling."""
        # Load Step 1 data
        step1_items = self.load_step1_data()
        logger.info(f"Step2Task processing {len(step1_items)} articles from Step 1")
        
        # Call existing writer function with isolated environment variables
        # Note: Don't use dry_run mode - stub mode should use real write_step2 with StubFetcher
        # The CRAWL_MODE environment variable will select appropriate crawler
        dry_run = False
        
        with patched_env({
            "CRAWL_MODE": self.crawl_mode,
            "CONCURRENT_REQUESTS": str(self.concurrency),
            "PROCESSING_MODE": self.processing_mode
        }):
            jsonl_file, meta_file = write_step2(
                out_dir=self.get_output_directory(),
                run_id=self.run_id,
                paramhash6=self.paramhash6,
                schema_version=self.schema_version,
                input_file=self.input_file,
                items_step1=step1_items,
                dry_run=dry_run
            )
        
        return [jsonl_file, meta_file]


class Step3Task(Phase6BaseTask):
    """
    Step 3: Project analysis task.
    
    Depends on Step2Task and wraps write_step3() with Luigi orchestration,
    creating JSON output with discovered projects from content analysis.
    """
    
    def requires(self):
        """Declare dependency on Step2Task.""" 
        return Step2Task(
            run_id=self.run_id,
            paramhash6=self.paramhash6,
            schema_version=self.schema_version,
            input_file=self.input_file,
            force=self.force,
            strict_validation=self.strict_validation,
            processing_mode=self.processing_mode,
            crawl_mode=self.crawl_mode,
            concurrency=self.concurrency
        )
    
    def get_step_name(self) -> str:
        return STEP3
    
    def get_step2_jsonl_path(self) -> str:
        """Get Step 2 JSONL file path for input."""
        jsonl_files, _ = self.path_resolver.get_step2_files(
            self.run_id, self.paramhash6, self.schema_version
        )
        
        if not jsonl_files:
            raise RuntimeError(f"No Step 2 JSONL files found for {self.run_id}/{self.paramhash6}")
        
        # Use most recent JSONL file
        return str(jsonl_files[0].path)
    
    def write_output_files(self) -> List[Path]:
        """Execute Step 3 project analysis."""
        # Get Step 2 JSONL file path
        step2_jsonl_path = self.get_step2_jsonl_path()
        logger.info(f"Step3Task analyzing content from {step2_jsonl_path}")
        
        # Call existing writer function with isolated environment variables
        with patched_env({
            "PROCESSING_MODE": self.processing_mode
        }):
            output_file = write_step3(
                out_dir=self.get_output_directory(),
                run_id=self.run_id,
                paramhash6=self.paramhash6,
                schema_version=self.schema_version,
                input_file=step2_jsonl_path
            )
        
        return [output_file]


# Convenience function for running complete pipeline
class Phase6Pipeline(Phase6BaseTask):
    """
    Complete Phase 6 pipeline task that runs Step 1-3 in sequence.
    
    This task depends on Step3Task, which transitively depends on 
    Step2Task and Step1Task, ensuring the complete pipeline runs.
    """
    
    def requires(self):
        """Declare dependency on Step3Task (which pulls in Steps 1-2)."""
        return Step3Task(
            run_id=self.run_id,
            paramhash6=self.paramhash6,
            schema_version=self.schema_version,
            input_file=self.input_file,
            force=self.force,
            strict_validation=self.strict_validation,
            processing_mode=self.processing_mode,
            crawl_mode=self.crawl_mode,
            concurrency=self.concurrency
        )
    
    def get_step_name(self) -> str:
        return PIPELINE
    
    def complete(self) -> bool:
        """Pipeline is complete when Step 3 is complete."""
        return self.requires().complete()
    
    def run(self):
        """Pipeline task doesn't need to do anything - dependencies handle execution."""
        logger.info(f"Phase6Pipeline {self.run_id} completed successfully")
        pass