#!/usr/bin/env python3
"""
Timezone compliance auditor for Phase 6 outputs.

Validates that all timestamp fields contain proper timezone information (Z or ±HH:MM).
Supports both strict (full scan) and sampling modes.
"""
import argparse
import json
import pathlib
import re
import glob
import sys
import random
from typing import List, Dict, Tuple, Optional


TZ_REGEX = re.compile(r"(Z|[+-]\d{2}:\d{2})$")


def has_timezone(timestamp: str) -> bool:
    """Check if timestamp has valid timezone suffix."""
    if not timestamp:
        return True  # Empty timestamps are not violations
    return bool(TZ_REGEX.search(timestamp))


def audit_step1_file(file_path: pathlib.Path) -> List[str]:
    """Audit Step 1 JSON file for timezone compliance."""
    violations = []
    
    try:
        doc = json.loads(file_path.read_text(encoding='utf-8'))
        
        # Check metadata.generated_at
        generated_at = doc.get('metadata', {}).get('generated_at')
        if generated_at and not has_timezone(generated_at):
            violations.append(f'Missing TZ in metadata.generated_at: {file_path}')
        
        # Check relevant_articles[].publish_time
        for i, rec in enumerate(doc.get('relevant_articles', [])):
            publish_time = rec.get('publish_time')
            if publish_time and not has_timezone(publish_time):
                violations.append(f'Missing TZ in article[{i}].publish_time: {file_path}')
                
    except Exception as e:
        violations.append(f'Error reading {file_path}: {e}')
    
    return violations


def audit_step2_file(file_path: pathlib.Path) -> List[str]:
    """Audit Step 2 JSONL file for timezone compliance."""
    violations = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    rec = json.loads(line)
                    
                    # Check crawl_timestamp
                    crawl_timestamp = rec.get('crawl_timestamp')
                    if crawl_timestamp and not has_timezone(crawl_timestamp):
                        violations.append(f'Missing TZ in crawl_timestamp: {file_path}:{line_num}')
                    
                    # Check publish_time (inherited from Step 1)
                    publish_time = rec.get('publish_time')
                    if publish_time and not has_timezone(publish_time):
                        violations.append(f'Missing TZ in publish_time: {file_path}:{line_num}')
                        
                except json.JSONDecodeError as e:
                    violations.append(f'JSON decode error at {file_path}:{line_num}: {e}')
                    
    except Exception as e:
        violations.append(f'Error reading {file_path}: {e}')
    
    return violations


def audit_step3_file(file_path: pathlib.Path) -> List[str]:
    """Audit Step 3 JSON file for timezone compliance."""
    violations = []
    
    try:
        doc = json.loads(file_path.read_text(encoding='utf-8'))
        
        # Check metadata.generated_at
        generated_at = doc.get('metadata', {}).get('generated_at')
        if generated_at and not has_timezone(generated_at):
            violations.append(f'Missing TZ in metadata.generated_at: {file_path}')
        
        # Check projects[].discovered_at
        for i, rec in enumerate(doc.get('projects', [])):
            discovered_at = rec.get('discovered_at')
            if discovered_at and not has_timezone(discovered_at):
                violations.append(f'Missing TZ in project[{i}].discovered_at: {file_path}')
                
    except Exception as e:
        violations.append(f'Error reading {file_path}: {e}')
    
    return violations


def find_files_by_pattern(input_dir: pathlib.Path, pattern: str) -> List[pathlib.Path]:
    """Find files matching glob pattern in input directory."""
    pattern_path = str(input_dir / "**" / pattern)
    matches = glob.glob(pattern_path, recursive=True)
    return [pathlib.Path(p) for p in matches]


def sample_files(files: List[pathlib.Path], sample_size: int) -> List[pathlib.Path]:
    """Sample N files randomly from the list."""
    if len(files) <= sample_size:
        return files
    return random.sample(files, sample_size)


def audit_url_index_file(file_path: pathlib.Path) -> List[str]:
    """Audit Step 2 URL index JSONL file for timezone compliance."""
    violations = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    rec = json.loads(line)
                    
                    # Check fetched_at timestamp
                    fetched_at = rec.get('fetched_at')
                    if fetched_at and not has_timezone(fetched_at):
                        violations.append(f'Missing TZ in fetched_at: {file_path}:{line_num}')
                        
                except json.JSONDecodeError as e:
                    violations.append(f'JSON decode error at {file_path}:{line_num}: {e}')
                    
    except Exception as e:
        violations.append(f'Error reading {file_path}: {e}')
    
    return violations


def audit_directory(input_dir: pathlib.Path, sample_size: Optional[int] = None) -> Tuple[List[str], Dict[str, int]]:
    """
    Audit all Phase 6 output files in directory for timezone compliance.
    
    Args:
        input_dir: Directory containing Phase 6 outputs
        sample_size: If specified, randomly sample N files per step type
        
    Returns:
        Tuple of (violations_list, file_counts_dict)
    """
    violations = []
    file_counts = {'step1': 0, 'step2': 0, 'step3': 0, 'url_index': 0}
    
    # Find all files by type
    step1_files = find_files_by_pattern(input_dir, "step1_*.json")
    step2_files = find_files_by_pattern(input_dir, "step2*.jsonl")
    step3_files = find_files_by_pattern(input_dir, "projects_*.json")
    url_index_files = find_files_by_pattern(input_dir, "step2_url_index*.jsonl")
    
    # Apply sampling if requested
    if sample_size:
        step1_files = sample_files(step1_files, sample_size)
        step2_files = sample_files(step2_files, sample_size)
        step3_files = sample_files(step3_files, sample_size)
        url_index_files = sample_files(url_index_files, sample_size)
    
    # Update counts
    file_counts['step1'] = len(step1_files)
    file_counts['step2'] = len(step2_files)
    file_counts['step3'] = len(step3_files)
    file_counts['url_index'] = len(url_index_files)
    
    # Audit each file type
    for file_path in step1_files:
        violations.extend(audit_step1_file(file_path))
    
    for file_path in step2_files:
        violations.extend(audit_step2_file(file_path))
    
    for file_path in step3_files:
        violations.extend(audit_step3_file(file_path))
    
    for file_path in url_index_files:
        violations.extend(audit_url_index_file(file_path))
    
    return violations, file_counts


def main():
    parser = argparse.ArgumentParser(
        description='Audit Phase 6 outputs for timezone compliance',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Audit all files in directory (strict mode)
  python tools/timezone_auditor.py --input-dir data/output --strict
  
  # Sample 10 files per step type
  python tools/timezone_auditor.py --input-dir data/output --sample 10
  
  # Audit with specific seed for reproducible sampling
  python tools/timezone_auditor.py --input-dir data/output --sample 5 --seed 42
        """
    )
    
    parser.add_argument(
        '--input-dir', 
        type=pathlib.Path,
        required=True,
        help='Directory containing Phase 6 output files'
    )
    
    parser.add_argument(
        '--strict', 
        action='store_true',
        help='Audit all files (full scan mode)'
    )
    
    parser.add_argument(
        '--sample', 
        type=int,
        help='Random sample size per step type (alternative to --strict)'
    )
    
    parser.add_argument(
        '--seed',
        type=int,
        default=42,
        help='Random seed for reproducible sampling (default: 42)'
    )
    
    args = parser.parse_args()
    
    # Validate arguments
    if not args.input_dir.exists():
        print(f'ERROR: Input directory does not exist: {args.input_dir}')
        sys.exit(1)
    
    if args.strict and args.sample:
        print('ERROR: Cannot specify both --strict and --sample')
        sys.exit(1)
    
    if not args.strict and not args.sample:
        print('ERROR: Must specify either --strict or --sample N')
        sys.exit(1)
    
    # Set random seed for reproducible sampling
    random.seed(args.seed)
    
    # Determine sample size
    sample_size = None if args.strict else args.sample
    
    # Run audit
    print(f'Auditing timezone compliance in {args.input_dir}')
    if sample_size:
        print(f'Sampling mode: {sample_size} files per step type (seed: {args.seed})')
    else:
        print('Strict mode: auditing all files')
    
    violations, file_counts = audit_directory(args.input_dir, sample_size)
    
    # Report results
    total_files = sum(file_counts.values())
    print(f'\nFiles audited: {total_files} total ({file_counts})')
    
    if violations:
        print(f'\nERROR: Found {len(violations)} timezone compliance violations:')
        for violation in violations:
            print(f'  - {violation}')
        sys.exit(1)
    else:
        print('\nSUCCESS: All timestamp fields have proper timezone information')
        sys.exit(0)


if __name__ == '__main__':
    main()