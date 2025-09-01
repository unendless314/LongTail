"""
File-level validation utilities for Phase 6 workflow.

Provides FileValidator class that validates complete files (JSON, JSONL, meta files)
using schema validators and additional file-specific checks.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

from .schema import SchemaValidator, ValidationResult

logger = logging.getLogger(__name__)


class FileValidator:
    """Validates Phase 6 output files using schema and file-level checks."""
    
    def __init__(self, schema_validator: Optional[SchemaValidator] = None):
        """
        Initialize file validator.
        
        Args:
            schema_validator: SchemaValidator instance. If None, creates default one.
        """
        self.schema_validator = schema_validator or SchemaValidator()
    
    def validate_file(self, file_path: Path, file_type: str, strict: bool = True) -> ValidationResult:
        """
        Validate a file based on its type.
        
        Args:
            file_path: Path to file to validate
            file_type: Type identifier ("step1", "step2_jsonl", "step2_meta", "step3")
            strict: Enable strict validation mode
            
        Returns:
            ValidationResult with validation outcome
        """
        if not file_path.exists():
            return ValidationResult(valid=False, errors=[f"File does not exist: {file_path}"])
        
        try:
            if file_type == "step1":
                return self._validate_step1_file(file_path, strict)
            elif file_type == "step2_jsonl":
                return self._validate_step2_jsonl_file(file_path, strict)
            elif file_type == "step2_meta":
                return self._validate_step2_meta_file(file_path, strict)
            elif file_type == "step3":
                return self._validate_step3_file(file_path, strict)
            else:
                return ValidationResult(valid=False, errors=[f"Unknown file type: {file_type}"])
        
        except Exception as e:
            logger.error(f"File validation error for {file_path}: {e}")
            return ValidationResult(valid=False, errors=[f"Validation exception: {e}"])
    
    def _validate_step1_file(self, file_path: Path, strict: bool) -> ValidationResult:
        """Validate Step 1 JSON file."""
        try:
            with file_path.open('r', encoding='utf-8') as f:
                data = json.load(f)
            
            return self.schema_validator.validate_step1_schema(data, strict)
            
        except json.JSONDecodeError as e:
            return ValidationResult(valid=False, errors=[f"Invalid JSON: {e}"])
        except Exception as e:
            return ValidationResult(valid=False, errors=[f"File read error: {e}"])
    
    def _validate_step2_jsonl_file(self, file_path: Path, strict: bool) -> ValidationResult:
        """Validate Step 2 JSONL file."""
        errors = []
        total_records = 0
        valid_records = 0
        
        try:
            with file_path.open('r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue  # Skip empty lines
                    
                    total_records += 1
                    
                    try:
                        record = json.loads(line)
                        result = self.schema_validator.validate_step2_record_schema(record, strict)
                        
                        if result.valid:
                            valid_records += 1
                        else:
                            if strict:
                                errors.extend([f"Line {line_num}: {err}" for err in result.errors])
                            # In non-strict mode, log warnings but don't fail
                            elif result.errors:
                                logger.warning(f"Step2 JSONL line {line_num} issues: {result.errors}")
                    
                    except json.JSONDecodeError as e:
                        error_msg = f"Line {line_num}: Invalid JSON: {e}"
                        if strict:
                            errors.append(error_msg)
                        else:
                            logger.warning(f"Step2 JSONL {error_msg}")
            
            # File-level validations
            # Having zero records is valid (e.g., no input articles to process)
            # The JSON schema already ensures file structure is correct
            
            # In strict mode, all records must be valid
            if strict and valid_records < total_records:
                errors.append(f"Only {valid_records}/{total_records} records are valid in strict mode")
            
            return ValidationResult(
                valid=(len(errors) == 0),
                errors=errors,
                file_info={
                    "total_records": total_records,
                    "valid_records": valid_records
                }
            )
            
        except Exception as e:
            return ValidationResult(valid=False, errors=[f"JSONL file read error: {e}"])
    
    def _validate_step2_meta_file(self, file_path: Path, strict: bool) -> ValidationResult:
        """Validate Step 2 meta.json file."""
        try:
            with file_path.open('r', encoding='utf-8') as f:
                data = json.load(f)
            
            return self.schema_validator.validate_step2_meta_schema(data, strict)
            
        except json.JSONDecodeError as e:
            return ValidationResult(valid=False, errors=[f"Invalid JSON: {e}"])
        except Exception as e:
            return ValidationResult(valid=False, errors=[f"File read error: {e}"])
    
    def _validate_step3_file(self, file_path: Path, strict: bool) -> ValidationResult:
        """Validate Step 3 projects JSON file."""
        try:
            with file_path.open('r', encoding='utf-8') as f:
                data = json.load(f)
            
            return self.schema_validator.validate_step3_schema(data, strict)
            
        except json.JSONDecodeError as e:
            return ValidationResult(valid=False, errors=[f"Invalid JSON: {e}"])
        except Exception as e:
            return ValidationResult(valid=False, errors=[f"File read error: {e}"])
    
    def validate_step2_pair(self, jsonl_files: List[Path], meta_files: List[Path], strict: bool = True) -> ValidationResult:
        """
        Validate Step 2 file pairs (JSONL + meta) with matching timestamps.
        
        This method ensures that Step 2 outputs are complete and consistent,
        with both JSONL and meta files present and valid.
        """
        errors = []
        
        if not jsonl_files:
            errors.append("No Step 2 JSONL files found")
        if not meta_files:
            errors.append("No Step 2 meta files found")
        
        if errors:
            return ValidationResult(valid=False, errors=errors)
        
        # Extract timestamps from filenames for pairing
        def extract_timestamp(file_path: Path) -> Optional[str]:
            import re
            from .constants import TIMESTAMP_RE
            match = re.search(rf"({TIMESTAMP_RE})", file_path.name)
            return match.group(1) if match else None
        
        # Group files by timestamp
        jsonl_by_ts = {extract_timestamp(f): f for f in jsonl_files if extract_timestamp(f)}
        meta_by_ts = {extract_timestamp(f): f for f in meta_files if extract_timestamp(f)}
        
        # Find matching pairs
        common_timestamps = set(jsonl_by_ts.keys()) & set(meta_by_ts.keys())
        
        if not common_timestamps:
            errors.append("No matching JSONL/meta file pairs found by timestamp")
            return ValidationResult(valid=False, errors=errors)
        
        # Validate the most recent pair
        latest_ts = max(common_timestamps)
        jsonl_file = jsonl_by_ts[latest_ts]
        meta_file = meta_by_ts[latest_ts]
        
        # Validate both files using the provided strict parameter
        jsonl_result = self._validate_step2_jsonl_file(jsonl_file, strict=strict)
        meta_result = self._validate_step2_meta_file(meta_file, strict=strict)
        
        combined_errors = []
        if not jsonl_result.valid:
            combined_errors.extend([f"JSONL: {err}" for err in jsonl_result.errors])
        if not meta_result.valid:
            combined_errors.extend([f"Meta: {err}" for err in meta_result.errors])
        
        return ValidationResult(
            valid=(len(combined_errors) == 0),
            errors=combined_errors,
            file_info={
                "validated_timestamp": latest_ts,
                "jsonl_file": str(jsonl_file),
                "meta_file": str(meta_file)
            }
        )


def create_file_validator(schema_validator: Optional[SchemaValidator] = None) -> FileValidator:
    """Factory function to create FileValidator instance."""
    return FileValidator(schema_validator)