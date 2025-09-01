"""
Luigi workflow path resolver and validation utilities.

Provides centralized path resolution logic for Step 1-3 output files based on
run_id, paramhash6, and schema_version parameters. Supports pattern matching
for timestamp-based filenames and Luigi task completion detection.
"""

from __future__ import annotations

import os
import re
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from ..utils.timezone import compact_ts
from .constants import (
    STEP1, STEP2, STEP3,
    STEP1_FILENAME_RE, STEP2_JSONL_FILENAME_RE, STEP2_META_FILENAME_RE, STEP3_FILENAME_RE,
    FILE_TYPE_STEP1, FILE_TYPE_STEP2_JSONL, FILE_TYPE_STEP2_META, FILE_TYPE_STEP3,
    get_pattern_by_step, get_step2_meta_glob_pattern,
    STEP1_FILENAME_TEMPLATE, STEP2_JSONL_FILENAME_TEMPLATE, STEP2_META_FILENAME_TEMPLATE, 
    STEP3_FILENAME_TEMPLATE
)


@dataclass
class OutputFileInfo:
    """Information about a resolved output file."""
    path: Path
    pattern: str
    file_type: str  # "step1", "step2_jsonl", "step2_meta", "step3", "done"
    run_id: str
    paramhash6: str
    schema_version: str
    timestamp: Optional[str] = None


class PathResolver:
    """Centralized path resolution for Luigi workflow outputs."""
    
    def __init__(self, output_root: Optional[str] = None):
        """
        Initialize path resolver.
        
        Args:
            output_root: Override default OUTPUT_ROOT. If None, uses environment variable.
        """
        self.output_root = Path(output_root or os.getenv("OUTPUT_ROOT", "data/output"))
    
    def get_run_directory(self, run_id: str) -> Path:
        """Get the directory for a specific run."""
        return self.output_root / run_id
    
    def get_step1_pattern(self, paramhash6: str, schema_version: str) -> str:
        """Get glob pattern for Step 1 JSON files."""
        return get_pattern_by_step(STEP1, paramhash6, schema_version)
    
    def get_step2_jsonl_pattern(self, paramhash6: str, schema_version: str) -> str:
        """Get glob pattern for Step 2 JSONL files."""
        return get_pattern_by_step(STEP2, paramhash6, schema_version)
    
    def get_step2_meta_pattern(self, paramhash6: str, schema_version: str) -> str:
        """Get glob pattern for Step 2 meta.json files."""
        return get_step2_meta_glob_pattern(paramhash6, schema_version)
    
    def get_step3_pattern(self, paramhash6: str, schema_version: str) -> str:
        """Get glob pattern for Step 3 projects JSON files."""
        return get_pattern_by_step(STEP3, paramhash6, schema_version)
    
    def find_matching_files(
        self, 
        run_id: str, 
        pattern: str
    ) -> List[OutputFileInfo]:
        """
        Find all files matching the given pattern in the run directory.
        
        Args:
            run_id: Run identifier
            pattern: Glob pattern to match
            
        Returns:
            List of OutputFileInfo objects for matching files
        """
        run_dir = self.get_run_directory(run_id)
        if not run_dir.exists():
            return []
        
        matching_files = []
        for file_path in run_dir.glob(pattern):
            if not file_path.is_file():
                continue
                
            # Extract components from filename
            info = self._parse_filename(file_path, pattern)
            if info:
                matching_files.append(info)
        
        # Sort by timestamp (newest first)
        matching_files.sort(key=lambda x: x.timestamp or "", reverse=True)
        return matching_files
    
    def _parse_filename(self, file_path: Path, pattern: str) -> Optional[OutputFileInfo]:
        """Parse filename to extract components."""
        filename = file_path.name
        
        # Use constants for regex patterns and file types
        if "step1_" in pattern:
            regex = STEP1_FILENAME_RE
            file_type = FILE_TYPE_STEP1
        elif "step2_" in pattern and ".jsonl" in pattern:
            regex = STEP2_JSONL_FILENAME_RE
            file_type = FILE_TYPE_STEP2_JSONL
        elif "step2_" in pattern and ".meta.json" in pattern:
            regex = STEP2_META_FILENAME_RE
            file_type = FILE_TYPE_STEP2_META
        elif "projects_" in pattern:
            regex = STEP3_FILENAME_RE
            file_type = FILE_TYPE_STEP3
        else:
            return None
        
        match = re.match(regex, filename)
        if not match:
            return None
        
        timestamp, paramhash6, schema_version = match.groups()
        
        # Extract run_id from parent directory
        run_id = file_path.parent.name
        
        return OutputFileInfo(
            path=file_path,
            pattern=pattern,
            file_type=file_type,
            run_id=run_id,
            paramhash6=paramhash6,
            schema_version=schema_version,
            timestamp=timestamp
        )
    
    def get_step1_files(
        self, 
        run_id: str, 
        paramhash6: str, 
        schema_version: str
    ) -> List[OutputFileInfo]:
        """Get all Step 1 files matching the criteria."""
        pattern = self.get_step1_pattern(paramhash6, schema_version)
        return self.find_matching_files(run_id, pattern)
    
    def get_step2_files(
        self, 
        run_id: str, 
        paramhash6: str, 
        schema_version: str
    ) -> Tuple[List[OutputFileInfo], List[OutputFileInfo]]:
        """Get Step 2 JSONL and meta files matching the criteria."""
        jsonl_pattern = self.get_step2_jsonl_pattern(paramhash6, schema_version)
        meta_pattern = self.get_step2_meta_pattern(paramhash6, schema_version)
        
        jsonl_files = self.find_matching_files(run_id, jsonl_pattern)
        meta_files = self.find_matching_files(run_id, meta_pattern)
        
        return jsonl_files, meta_files
    
    def get_step3_files(
        self, 
        run_id: str, 
        paramhash6: str, 
        schema_version: str
    ) -> List[OutputFileInfo]:
        """Get all Step 3 files matching the criteria."""
        pattern = self.get_step3_pattern(paramhash6, schema_version)
        return self.find_matching_files(run_id, pattern)
    
    def get_latest_file(
        self, 
        files: List[OutputFileInfo]
    ) -> Optional[OutputFileInfo]:
        """Get the most recent file from a list (already sorted by timestamp)."""
        return files[0] if files else None
    
    def get_done_marker_path(
        self, 
        run_id: str, 
        paramhash6: str, 
        schema_version: str,
        step: str
    ) -> Path:
        """
        Get path for .done marker file.
        
        Args:
            run_id: Run identifier
            paramhash6: Parameter hash
            schema_version: Schema version
            step: Step identifier ("step1", "step2", "step3")
        """
        run_dir = self.get_run_directory(run_id)
        return run_dir / f"{step}_{paramhash6}_v{schema_version}.done"
    
    def generate_output_path(
        self,
        run_id: str,
        paramhash6: str,
        schema_version: str,
        step: str,
        generated_at: str,
        extension: str = "json"
    ) -> Path:
        """
        Generate output path for new files.
        
        Args:
            run_id: Run identifier
            paramhash6: Parameter hash
            schema_version: Schema version  
            step: Step identifier ("step1", "step2", "projects")
            generated_at: ISO timestamp
            extension: File extension (default: "json")
        """
        run_dir = self.get_run_directory(run_id)
        run_dir.mkdir(parents=True, exist_ok=True)
        
        ts = compact_ts(generated_at)
        filename = f"{step}_{ts}_{paramhash6}_v{schema_version}.{extension}"
        
        return run_dir / filename
    
    def find_across_runs(
        self,
        paramhash6: str,
        schema_version: str,
        step: str,
        limit: int = 10
    ) -> List[OutputFileInfo]:
        """
        Find files across all run directories for idempotency checks.
        
        Args:
            paramhash6: Parameter hash to match
            schema_version: Schema version to match
            step: Step type ("step1", "step2", "step3")
            limit: Maximum number of files to return
        """
        if step == STEP1:
            pattern = self.get_step1_pattern(paramhash6, schema_version)
        elif step == STEP2:
            pattern = self.get_step2_jsonl_pattern(paramhash6, schema_version)
        elif step == STEP3:
            pattern = self.get_step3_pattern(paramhash6, schema_version)
        else:
            return []
        
        all_files = []
        
        if not self.output_root.exists():
            return []
        
        # Search across all run directories
        for run_dir in self.output_root.iterdir():
            if not run_dir.is_dir():
                continue
            
            run_id = run_dir.name
            matching_files = self.find_matching_files(run_id, pattern)
            all_files.extend(matching_files)
        
        # Sort by timestamp (newest first) and limit results
        all_files.sort(key=lambda x: x.timestamp or "", reverse=True)
        return all_files[:limit]


def create_path_resolver(output_root: Optional[str] = None) -> PathResolver:
    """Factory function to create PathResolver instance."""
    return PathResolver(output_root)