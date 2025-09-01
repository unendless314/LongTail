"""
Luigi Target implementations and .done marker utilities for Phase 6 workflow.

Provides PatternTarget for pattern-based completion detection and utilities
for creating/managing .done marker files with atomic operations.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

from luigi import Target

from .path_resolver import PathResolver
from .file_validation import FileValidator
from .schema import ValidationResult
from .constants import STEP2, FILE_TYPE_STEP2_JSONL, FILE_TYPE_STEP2_META

logger = logging.getLogger(__name__)


class PatternTarget(Target):
    """
    Luigi Target that uses pattern matching for completion detection.
    
    Supports Step 1-3 output files with timestamp-based naming and
    validates completion using both file existence and .done markers.
    """
    
    def __init__(
        self, 
        path_resolver: PathResolver,
        run_id: str,
        paramhash6: str,
        schema_version: str,
        step: str,
        use_done_marker: bool = True,
        strict_validation: bool = True,
        file_validator: Optional[FileValidator] = None
    ):
        """
        Initialize pattern-based target.
        
        Args:
            path_resolver: PathResolver instance for file discovery
            run_id: Run identifier
            paramhash6: Parameter hash (6 chars)
            schema_version: Schema version in semver format
            step: Step identifier ("step1", "step2", "step3")
            use_done_marker: Whether to check for .done marker files
            strict_validation: Enable strict schema validation
            file_validator: FileValidator instance (optional)
        """
        self.path_resolver = path_resolver
        self.run_id = run_id
        self.paramhash6 = paramhash6
        self.schema_version = schema_version
        self.step = step
        self.use_done_marker = use_done_marker
        self.strict_validation = strict_validation
        self.file_validator = file_validator or FileValidator()
    
    def exists(self) -> bool:
        """
        Check if target exists and is valid.
        
        Uses pattern matching to find output files, validates them,
        and optionally checks for .done markers.
        """
        try:
            # Check for .done marker first (if enabled)
            if self.use_done_marker:
                done_path = self.path_resolver.get_done_marker_path(
                    self.run_id, self.paramhash6, self.schema_version, self.step
                )
                
                if done_path.exists():
                    # Validate that files referenced in .done marker still exist and are valid
                    if self._validate_done_marker_files(done_path):
                        return True
                    # If .done exists but files are invalid, fall through to pattern matching
            
            # Pattern-based validation as fallback
            return self._validate_pattern_files()
            
        except Exception as e:
            logger.error(f"Error checking PatternTarget existence for {self.step}: {e}")
            return False
    
    def _validate_done_marker_files(self, done_path: Path) -> bool:
        """Validate files referenced in .done marker."""
        try:
            with done_path.open('r', encoding='utf-8') as f:
                done_data = json.load(f)
            
            files_in_done = done_data.get('files', [])
            if not files_in_done:
                logger.warning(f"Done marker {done_path} contains no file references")
                return False
            
            # Check that all files exist and are valid
            for file_item in files_in_done:
                # Handle both legacy list[dict] and new list[str] formats
                if isinstance(file_item, dict):
                    file_path = Path(file_item.get('path', ''))
                else:
                    file_path = Path(file_item)
                
                if not file_path.exists():
                    logger.warning(f"Done marker references missing file: {file_path}")
                    return False
                
                # Determine file type for validation
                file_type = self._determine_file_type(file_path)
                if file_type:
                    result = self.file_validator.validate_file(
                        file_path, file_type, self.strict_validation
                    )
                    if not result.valid:
                        logger.warning(f"Done marker references invalid file: {file_path}, errors: {result.errors}")
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating done marker {done_path}: {e}")
            return False
    
    def _validate_pattern_files(self) -> bool:
        """Validate files using pattern matching (fallback method)."""
        if self.step == STEP2:
            # Step 2 requires both JSONL and meta files
            return self._validate_step2_pattern()
        else:
            # Steps 1 and 3 have single files
            return self._validate_single_file_pattern()
    
    def _validate_step2_pattern(self) -> bool:
        """Validate Step 2 JSONL + meta file pair."""
        jsonl_files, meta_files = self.path_resolver.get_step2_files(
            self.run_id, self.paramhash6, self.schema_version
        )
        
        if not jsonl_files or not meta_files:
            return False
        
        # Use file validator's Step 2 pair validation
        result = self.file_validator.validate_step2_pair(
            [f.path for f in jsonl_files],
            [f.path for f in meta_files],
            strict=self.strict_validation
        )
        
        if not result.valid:
            logger.debug(f"Step 2 file validation failed: {result.errors}")
        
        return result.valid
    
    def _validate_single_file_pattern(self) -> bool:
        """Validate single file steps (Step 1, Step 3)."""
        if self.step == "step1":
            files = self.path_resolver.get_step1_files(
                self.run_id, self.paramhash6, self.schema_version
            )
            file_type = "step1"
        elif self.step == "step3":
            files = self.path_resolver.get_step3_files(
                self.run_id, self.paramhash6, self.schema_version
            )
            file_type = "step3"
        else:
            return False
        
        if not files:
            return False
        
        # Validate the most recent file
        latest_file = files[0]  # files are sorted by timestamp (newest first)
        result = self.file_validator.validate_file(
            latest_file.path, file_type, self.strict_validation
        )
        
        if not result.valid:
            logger.debug(f"File validation failed for {latest_file.path}: {result.errors}")
        
        return result.valid
    
    def _determine_file_type(self, file_path: Path) -> Optional[str]:
        """Determine file type from path for validation."""
        name = file_path.name
        
        if name.startswith("step1_") and name.endswith(".json"):
            return "step1"
        elif name.startswith("step2_") and name.endswith(".jsonl"):
            return FILE_TYPE_STEP2_JSONL
        elif name.startswith("step2_") and name.endswith(".meta.json"):
            return FILE_TYPE_STEP2_META
        elif name.startswith("projects_") and name.endswith(".json"):
            return "step3"
        
        return None


def create_done_marker(
    done_path: Path,
    output_files: List[Path],
    validation_results: List[ValidationResult],
    metadata: Dict[str, Any]
) -> None:
    """
    Create .done marker file with atomic operation.
    
    Args:
        done_path: Path where .done marker should be created
        output_files: List of output files that were created
        validation_results: List of validation results for the files
        metadata: Additional metadata to include in the marker
    """
    try:
        # Prepare .done marker content with both new and legacy formats
        done_content = {
            "completed_at": metadata.get("generated_at", "unknown"),
            "files": [str(f.absolute()) for f in output_files],
            "validation_summary": {
                "total_files": len(output_files),
                "valid_files": len([r for r in validation_results if r.valid]),
                "validation_errors": sum(len(r.errors) for r in validation_results)
            },
            "metadata": metadata,
            # Legacy format for backward compatibility
            "validation_results": [result.to_dict() for result in validation_results]
        }
        
        # Add individual file validation details
        file_details = {}
        for file_path, result in zip(output_files, validation_results):
            file_details[str(file_path.name)] = {
                "valid": result.valid,
                "errors": result.errors,
                "info": result.file_info or {}
            }
        done_content["file_validation"] = file_details
        
        # Ensure parent directory exists
        done_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Atomic write using temporary file
        temp_path = done_path.with_suffix('.tmp')
        try:
            with temp_path.open('w', encoding='utf-8') as f:
                json.dump(done_content, f, ensure_ascii=False, indent=2)
            
            # Atomic rename
            temp_path.rename(done_path)
            
            logger.info(f"Created .done marker: {done_path}")
            
        except Exception as e:
            # Clean up temp file on failure
            if temp_path.exists():
                temp_path.unlink()
            raise e
            
    except Exception as e:
        logger.error(f"Failed to create .done marker {done_path}: {e}")
        raise RuntimeError(f"Could not create .done marker: {e}") from e