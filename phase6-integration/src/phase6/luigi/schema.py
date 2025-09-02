"""
JSON Schema validation utilities for Phase 6 output files.

Provides ValidationResult dataclass and SchemaValidator for validating
output files against JSON schemas with configurable strictness.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict

import jsonschema

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of file validation."""
    valid: bool
    errors: List[str]
    file_info: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)


class SchemaValidator:
    """JSON Schema validator for Phase 6 output files."""
    
    def __init__(self, schema_dir: Optional[Path] = None):
        """
        Initialize validator with schema directory.
        
        Args:
            schema_dir: Path to directory containing schema files. 
                       If None, uses default docs/api directory.
        """
        if schema_dir is None:
            # Default to docs/api in project root
            schema_dir = Path(__file__).parent.parent.parent.parent / "docs" / "api"
        
        self.schema_dir = schema_dir
        self._schemas: Dict[str, Dict] = {}
    
    def _load_schema(self, schema_name: str) -> Dict:
        """Load schema from file, with caching."""
        if schema_name in self._schemas:
            return self._schemas[schema_name]
        
        schema_path = self.schema_dir / f"{schema_name}.schema.json"
        if not schema_path.exists():
            raise FileNotFoundError(f"Schema file not found: {schema_path}")
        
        with schema_path.open('r', encoding='utf-8') as f:
            schema = json.load(f)
        
        self._schemas[schema_name] = schema
        return schema
    
    def validate_step1_schema(self, data: Dict, strict: bool = True) -> ValidationResult:
        """Validate Step 1 JSON output against schema."""
        try:
            schema = self._load_schema("STEP1_TITLE_FILTER")
            jsonschema.validate(data, schema)
            
            # Additional checks for Step 1
            errors = []
            relevant_articles = data.get("relevant_articles", [])
            
            # In strict mode, only fail if there are truly no articles due to an error condition
            # Having zero relevant articles due to filtering is a valid outcome
            # We'll rely on the JSON schema validation for required structure checks
            # Additional business logic validation can be added here if needed
            
            return ValidationResult(
                valid=(len(errors) == 0), 
                errors=errors,
                file_info={"articles_count": len(relevant_articles)}
            )
            
        except jsonschema.ValidationError as e:
            return ValidationResult(valid=False, errors=[f"Schema validation error: {e.message}"])
        except FileNotFoundError as e:
            return ValidationResult(valid=False, errors=[str(e)])
        except Exception as e:
            return ValidationResult(valid=False, errors=[f"Validation error: {e}"])
    
    def validate_step2_record_schema(self, record: Dict, strict: bool = True) -> ValidationResult:
        """Validate individual Step 2 JSONL record against schema."""
        try:
            full_schema = self._load_schema("STEP2_CONTENT_CRAWL")
            # Extract the individual record schema from crawled_articles.items
            record_schema = full_schema["properties"]["crawled_articles"]["items"]
            jsonschema.validate(record, record_schema)
            
            # Additional Step 2 record checks
            errors = []
            
            # Check required content fields
            if not record.get("content_path"):
                errors.append("Missing content_path")
            if not record.get("checksum_sha256"):
                errors.append("Missing checksum_sha256")
            
            # Strict mode additional validations
            if strict:
                text_length = record.get("text_length", 0)
                if text_length == 0:
                    errors.append("Zero text length in strict mode")
            
            return ValidationResult(
                valid=(len(errors) == 0),
                errors=errors,
                file_info={"text_length": record.get("text_length", 0)}
            )
            
        except jsonschema.ValidationError as e:
            return ValidationResult(valid=False, errors=[f"Schema validation error: {e.message}"])
        except FileNotFoundError as e:
            return ValidationResult(valid=False, errors=[str(e)])
        except Exception as e:
            return ValidationResult(valid=False, errors=[f"Validation error: {e}"])
    
    def validate_step2_meta_schema(self, data: Dict, strict: bool = True) -> ValidationResult:
        """Validate Step 2 meta.json against schema."""
        try:
            schema = self._load_schema("STEP2_META")
            jsonschema.validate(data, schema)
            
            # Additional meta file checks
            errors = []
            
            # Check for required processing stats
            processing_stats = data.get("processing_stats", {})
            if "total_processed" not in processing_stats:
                errors.append("Missing processing_stats.total_processed")
            
            # Check idempotency stats in strict mode
            if strict:
                idempotency_stats = data.get("idempotency_stats")
                if not idempotency_stats:
                    errors.append("Missing idempotency_stats in strict mode")
            
            return ValidationResult(
                valid=(len(errors) == 0),
                errors=errors,
                file_info={
                    "total_processed": processing_stats.get("total_processed", 0),
                    "successful_crawls": processing_stats.get("successful_crawls", 0)
                }
            )
            
        except jsonschema.ValidationError as e:
            return ValidationResult(valid=False, errors=[f"Schema validation error: {e.message}"])
        except FileNotFoundError as e:
            return ValidationResult(valid=False, errors=[str(e)])
        except Exception as e:
            return ValidationResult(valid=False, errors=[f"Validation error: {e}"])
    
    def validate_step3_schema(self, data: Dict, strict: bool = True) -> ValidationResult:
        """Validate Step 3 projects JSON against schema."""
        try:
            schema = self._load_schema("STEP3_PROJECTS")
            jsonschema.validate(data, schema)
            
            # Additional Step 3 checks
            errors = []
            projects = data.get("projects", [])  # Use 'projects' to match actual schema
            
            # In strict mode, having zero projects is a valid outcome
            # (e.g., if content doesn't contain any project references)
            # We'll rely on the JSON schema validation for required structure checks
            
            return ValidationResult(
                valid=(len(errors) == 0),
                errors=errors,
                file_info={"projects_count": len(projects)}
            )
            
        except jsonschema.ValidationError as e:
            return ValidationResult(valid=False, errors=[f"Schema validation error: {e.message}"])
        except FileNotFoundError as e:
            return ValidationResult(valid=False, errors=[str(e)])
        except Exception as e:
            return ValidationResult(valid=False, errors=[f"Validation error: {e}"])


def create_schema_validator(schema_dir: Optional[Path] = None) -> SchemaValidator:
    """Factory function to create SchemaValidator instance."""
    return SchemaValidator(schema_dir)