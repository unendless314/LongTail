"""
Legacy validation module - provides backward compatibility.

This module re-exports components from the new modular structure:
- schema.py: ValidationResult, SchemaValidator
- file_validation.py: FileValidator  
- targets.py: PatternTarget, create_done_marker

All existing import paths continue to work unchanged.
"""

# Re-export from new modules for backward compatibility
from .schema import ValidationResult, SchemaValidator, create_schema_validator
from .file_validation import FileValidator, create_file_validator
from .targets import PatternTarget, create_done_marker

# Preserve all existing APIs
__all__ = [
    'ValidationResult',
    'SchemaValidator', 
    'FileValidator',
    'PatternTarget',
    'create_done_marker',
    'create_schema_validator',
    'create_file_validator'
]