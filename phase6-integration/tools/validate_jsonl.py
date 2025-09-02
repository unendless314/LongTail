#!/usr/bin/env python3
"""
Local JSONL/JSON validation tool for Phase 6 outputs.

Validates Step 1, Step 2, and Step 3 outputs against their JSON schemas.
Supports both single files and directory globbing with automatic schema detection.

Usage:
    python tools/validate_jsonl.py --schema-dir docs/api --input data/output/run/step2_*.jsonl
    python tools/validate_jsonl.py --input data/output/run/projects_*.json --strict
    python tools/validate_jsonl.py --input-dir data/output/examples
"""

import argparse
import json
import sys
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging

# Optional dependency - will gracefully degrade if not available
try:
    import jsonschema
    from jsonschema import Draft202012Validator
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False


@dataclass
class ValidationResult:
    """Result of validating a single file."""
    file_path: Path
    schema_name: str
    total_records: int
    valid_records: int
    errors: List[Dict[str, Any]]
    success: bool
    
    @property
    def error_count(self) -> int:
        return len(self.errors)
    
    @property
    def success_rate(self) -> float:
        if self.total_records == 0:
            return 1.0
        return self.valid_records / self.total_records


@dataclass
class ValidationSummary:
    """Summary of validation across multiple files."""
    results: List[ValidationResult]
    
    @property
    def total_files(self) -> int:
        return len(self.results)
    
    @property
    def successful_files(self) -> int:
        return sum(1 for r in self.results if r.success)
    
    @property
    def total_records(self) -> int:
        return sum(r.total_records for r in self.results)
    
    @property
    def total_errors(self) -> int:
        return sum(r.error_count for r in self.results)


class SchemaValidator:
    """JSON Schema validator for Phase 6 outputs."""
    
    def __init__(self, schema_dir: Path):
        """Initialize validator with schema directory."""
        self.schema_dir = schema_dir
        self.schemas = {}
        self.validators = {}
        self._load_schemas()
    
    def _load_schemas(self) -> None:
        """Load all JSON schemas from the schema directory."""
        if not HAS_JSONSCHEMA:
            logging.warning("jsonschema package not available. Install with: pip install jsonschema")
            return
        
        schema_files = {
            "STEP1_TITLE_FILTER": "STEP1_TITLE_FILTER.schema.json",
            "STEP2_CONTENT_CRAWL": "STEP2_CONTENT_CRAWL.schema.json",
            "STEP2_META": "STEP2_META.schema.json",
            "STEP2_URL_INDEX": "STEP2_URL_INDEX.schema.json",
            "STEP3_PROJECTS": "STEP3_PROJECTS.schema.json",
            "PROJECTS_REGISTRY": "PROJECTS_REGISTRY.schema.json"
        }
        
        for schema_name, filename in schema_files.items():
            schema_path = self.schema_dir / filename
            if schema_path.exists():
                try:
                    with schema_path.open('r', encoding='utf-8') as f:
                        schema = json.load(f)
                    self.schemas[schema_name] = schema
                    self.validators[schema_name] = Draft202012Validator(schema)
                    logging.debug(f"Loaded schema: {schema_name}")
                except Exception as e:
                    logging.error(f"Error loading schema {schema_path}: {e}")
            else:
                logging.warning(f"Schema file not found: {schema_path}")
    
    def _detect_schema(self, file_path: Path) -> Optional[str]:
        """Auto-detect schema based on filename pattern."""
        filename = file_path.name.lower()
        
        # Step 1: step1_*.json or step1.json
        if re.match(r'step1_.*\.json$', filename) or filename.endswith('step1.json'):
            return "STEP1_TITLE_FILTER"
        
        # Step 2 Meta: step2_*.meta.json (check before .jsonl)
        elif re.match(r'step2_.*\.meta\.json$', filename) or filename.endswith('step2.meta.json'):
            return "STEP2_META"
        
        # Step 2 URL Index: step2_url_index*.jsonl (check before generic step2)
        elif re.match(r'step2_url_index.*\.jsonl$', filename) or filename.endswith('step2_url_index.jsonl'):
            return "STEP2_URL_INDEX"
            
        # Step 2 JSONL: step2_*.jsonl
        elif re.match(r'step2_.*\.jsonl$', filename) or filename.endswith('step2.jsonl'):
            return "STEP2_CONTENT_CRAWL"
        
        # Projects Registry: projects_registry.json, projects_registry-*.jsonl (check before generic projects_*)
        elif re.match(r'projects_registry.*\.(json|jsonl)$', filename):
            return "PROJECTS_REGISTRY"
        
        # Step 3: projects_*.json or step3.json  
        elif re.match(r'projects_.*\.json$', filename) or filename.endswith('step3.json'):
            return "STEP3_PROJECTS"
        
        return None
    
    def validate_file(
        self, 
        file_path: Path, 
        schema_name: Optional[str] = None,
        strict: bool = False
    ) -> ValidationResult:
        """Validate a single file against its schema."""
        if not HAS_JSONSCHEMA:
            return ValidationResult(
                file_path=file_path,
                schema_name="N/A",
                total_records=0,
                valid_records=0,
                errors=[{"error": "jsonschema package not available"}],
                success=False
            )
        
        # Auto-detect schema if not provided
        if not schema_name:
            schema_name = self._detect_schema(file_path)
            if not schema_name:
                return ValidationResult(
                    file_path=file_path,
                    schema_name="UNKNOWN",
                    total_records=0,
                    valid_records=0,
                    errors=[{"error": f"Could not detect schema for {file_path.name}"}],
                    success=False
                )
        
        # Check if we have the schema
        if schema_name not in self.validators:
            return ValidationResult(
                file_path=file_path,
                schema_name=schema_name,
                total_records=0,
                valid_records=0,
                errors=[{"error": f"Schema {schema_name} not loaded"}],
                success=False
            )
        
        validator = self.validators[schema_name]
        
        # Handle JSONL vs JSON
        if file_path.suffix == '.jsonl':
            return self._validate_jsonl(file_path, schema_name, validator, strict)
        else:
            return self._validate_json(file_path, schema_name, validator, strict)
    
    def _validate_json(
        self, 
        file_path: Path, 
        schema_name: str, 
        validator: Draft202012Validator,
        strict: bool
    ) -> ValidationResult:
        """Validate a single JSON file."""
        errors = []
        
        try:
            with file_path.open('r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Validate against schema
            schema_errors = list(validator.iter_errors(data))
            for error in schema_errors:
                errors.append({
                    "type": "schema_validation",
                    "path": " -> ".join(str(p) for p in error.absolute_path),
                    "message": error.message,
                    "value": error.instance if len(str(error.instance)) < 100 else "...",
                })
            
            # Strict mode additional checks
            if strict and not schema_errors:
                strict_errors = self._strict_checks(data, schema_name)
                errors.extend(strict_errors)
            
            return ValidationResult(
                file_path=file_path,
                schema_name=schema_name,
                total_records=1,
                valid_records=1 if not errors else 0,
                errors=errors,
                success=len(errors) == 0
            )
        
        except Exception as e:
            return ValidationResult(
                file_path=file_path,
                schema_name=schema_name,
                total_records=1,
                valid_records=0,
                errors=[{"type": "file_error", "message": str(e)}],
                success=False
            )
    
    def _validate_jsonl(
        self, 
        file_path: Path, 
        schema_name: str, 
        validator: Draft202012Validator,
        strict: bool
    ) -> ValidationResult:
        """Validate a JSONL file line by line."""
        errors = []
        total_records = 0
        valid_records = 0
        
        try:
            with file_path.open('r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    
                    total_records += 1
                    
                    try:
                        record = json.loads(line)
                        
                        # Handle different JSONL formats
                        if schema_name == "STEP2_CONTENT_CRAWL":
                            # For Step 2 JSONL, validate individual records
                            # Schema expects {"metadata": ..., "crawled_articles": [...]},
                            # but JSONL contains individual article records
                            items_schema = self.schemas[schema_name]["properties"]["crawled_articles"]["items"]
                            items_validator = Draft202012Validator(items_schema)
                            schema_errors = list(items_validator.iter_errors(record))
                        elif schema_name == "PROJECTS_REGISTRY":
                            # For Projects Registry JSONL, validate individual entries
                            # Schema expects {"metadata": ..., "entries": [...]},
                            # but JSONL contains individual entry records
                            entries_schema = self.schemas[schema_name]["properties"]["entries"]["items"]
                            entries_validator = Draft202012Validator(entries_schema)
                            schema_errors = list(entries_validator.iter_errors(record))
                        else:
                            schema_errors = list(validator.iter_errors(record))
                        
                        if schema_errors:
                            for error in schema_errors:
                                errors.append({
                                    "type": "schema_validation",
                                    "line": line_num,
                                    "path": " -> ".join(str(p) for p in error.absolute_path),
                                    "message": error.message,
                                    "value": error.instance if len(str(error.instance)) < 100 else "...",
                                })
                        else:
                            valid_records += 1
                            
                            # Strict mode checks
                            if strict:
                                strict_errors = self._strict_checks(record, schema_name, line_num)
                                if strict_errors:
                                    errors.extend(strict_errors)
                                    valid_records -= 1  # Mark as invalid if strict checks fail
                    
                    except json.JSONDecodeError as e:
                        errors.append({
                            "type": "json_parse_error",
                            "line": line_num,
                            "message": f"Invalid JSON: {e}",
                            "content": line[:100] + "..." if len(line) > 100 else line
                        })
        
        except Exception as e:
            errors.append({"type": "file_error", "message": str(e)})
        
        return ValidationResult(
            file_path=file_path,
            schema_name=schema_name,
            total_records=total_records,
            valid_records=valid_records,
            errors=errors,
            success=len(errors) == 0
        )
    
    def _strict_checks(self, data: Dict, schema_name: str, line_num: Optional[int] = None) -> List[Dict]:
        """Additional strict mode validations."""
        errors = []
        
        # Check for Z-suffixed timestamps
        def check_timestamp(value, path):
            if isinstance(value, str) and re.match(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}', value):
                if not value.endswith('Z'):
                    error = {
                        "type": "strict_validation",
                        "path": path,
                        "message": f"Timestamp should end with 'Z' for UTC: {value}"
                    }
                    if line_num:
                        error["line"] = line_num
                    errors.append(error)
        
        # Check for valid checksum format (if not empty)
        def check_checksum(value, path):
            if isinstance(value, str) and value and len(value) == 64:
                if not re.match(r'^[a-f0-9]{64}$', value):
                    error = {
                        "type": "strict_validation", 
                        "path": path,
                        "message": f"Invalid SHA256 checksum format: {value}"
                    }
                    if line_num:
                        error["line"] = line_num
                    errors.append(error)
        
        # Recursively check nested structures
        def traverse(obj, path=""):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    current_path = f"{path}.{key}" if path else key
                    
                    # Check timestamp fields
                    if key in ["generated_at", "publish_time", "crawl_timestamp", "discovered_at", "original_crawl_timestamp"]:
                        check_timestamp(value, current_path)
                    
                    # Check checksum fields
                    if key == "checksum_sha256":
                        check_checksum(value, current_path)
                    
                    traverse(value, current_path)
            
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    traverse(item, f"{path}[{i}]")
        
        traverse(data)
        return errors


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Validate Phase 6 JSON/JSONL outputs against schemas",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python tools/validate_jsonl.py --input data/output/run/step2_*.jsonl
  python tools/validate_jsonl.py --input-dir data/output/examples --strict
  python tools/validate_jsonl.py --schema-dir docs/api --input projects_*.json
        """
    )
    
    parser.add_argument(
        "--schema-dir", 
        type=Path, 
        default=Path("docs/api"),
        help="Directory containing JSON schema files (default: docs/api)"
    )
    
    parser.add_argument(
        "--input",
        type=str,
        help="Input file or glob pattern (e.g., 'step2_*.jsonl')"
    )
    
    parser.add_argument(
        "--input-dir",
        type=Path,
        help="Input directory to scan for files"
    )
    
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Enable strict validation (Z-only timestamps, SHA256 format checks). Stricter than CI baseline."
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    # Configure logging
    level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=level, format='%(levelname)s: %(message)s')
    
    # Check dependencies
    if not HAS_JSONSCHEMA:
        print("ERROR: jsonschema package not installed. Install with: pip install jsonschema", file=sys.stderr)
        sys.exit(1)
    
    # Validate arguments
    if not args.input and not args.input_dir:
        parser.error("Either --input or --input-dir must be specified")
    
    if not args.schema_dir.exists():
        parser.error(f"Schema directory does not exist: {args.schema_dir}")
    
    # Initialize validator
    validator = SchemaValidator(args.schema_dir)
    
    # Collect files to validate
    files_to_validate = []
    
    if args.input:
        # Handle glob patterns
        if '*' in args.input or '?' in args.input:
            files_to_validate.extend(Path.cwd().glob(args.input))
        else:
            file_path = Path(args.input)
            if file_path.exists():
                files_to_validate.append(file_path)
            else:
                print(f"ERROR: File not found: {args.input}", file=sys.stderr)
                sys.exit(1)
    
    if args.input_dir:
        if not args.input_dir.exists():
            parser.error(f"Input directory does not exist: {args.input_dir}")
        
        # Find all relevant files recursively
        patterns = [
            "step1_*.json", "step1.json", 
            "step2_*.jsonl", "step2.jsonl",
            "step2_*.meta.json", "step2.meta.json",
            "step2_url_index*.jsonl",  # Add URL index pattern
            "projects_*.json", "step3.json",
            "projects_registry*.json", "projects_registry*.jsonl"  # Add registry patterns
        ]
        for pattern in patterns:
            files_to_validate.extend(args.input_dir.rglob(pattern))  # Use rglob for recursive
    
    if not files_to_validate:
        print("ERROR: No files found to validate", file=sys.stderr)
        sys.exit(1)
    
    # Remove duplicates and sort
    files_to_validate = sorted(set(files_to_validate))
    
    print(f"Validating {len(files_to_validate)} files...")
    print()
    
    # Validate each file
    results = []
    for file_path in files_to_validate:
        print(f"Validating {file_path.name}...")
        result = validator.validate_file(file_path, strict=args.strict)
        results.append(result)
        
        # Print immediate results
        if result.success:
            print(f"  ✅ PASS - {result.valid_records}/{result.total_records} records valid")
        else:
            print(f"  ❌ FAIL - {result.valid_records}/{result.total_records} records valid, {result.error_count} errors")
            
            # Show first few errors
            for i, error in enumerate(result.errors[:3]):
                if "line" in error:
                    print(f"    Line {error['line']}: {error.get('message', error)}")
                else:
                    print(f"    {error.get('path', '')}: {error.get('message', error)}")
            
            if result.error_count > 3:
                print(f"    ... and {result.error_count - 3} more errors")
        
        print()
    
    # Print summary
    summary = ValidationSummary(results)
    print("=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)
    print(f"Files processed: {summary.total_files}")
    print(f"Files passed: {summary.successful_files}")
    print(f"Files failed: {summary.total_files - summary.successful_files}")
    print(f"Total records: {summary.total_records}")
    print(f"Total errors: {summary.total_errors}")
    
    if summary.total_errors == 0:
        print("\n🎉 All validations passed!")
        sys.exit(0)
    else:
        print(f"\n💥 {summary.total_errors} validation errors found")
        sys.exit(1)


if __name__ == "__main__":
    main()