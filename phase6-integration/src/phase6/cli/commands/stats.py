#!/usr/bin/env python3
"""
Phase 6 CLI stats commands.

Provides cross-run project statistics and analysis tools.
"""
import sys
import json
import logging
import csv
from collections import defaultdict, Counter
from pathlib import Path
from typing import Dict, List, Optional, Set, Any
from dataclasses import dataclass
from urllib.parse import urlparse

import click
from ...utils.timezone import now_utc_iso
from ...utils.domain_utils import extract_etld_plus1
from datetime import datetime, timezone
import re

logger = logging.getLogger(__name__)


@dataclass
class ProjectStats:
    """Aggregated project statistics across runs."""
    
    # Basic counts
    total_runs: int = 0
    total_projects: int = 0
    unique_projects_by_id: int = 0
    unique_projects_by_domain: int = 0
    projects_with_domain: int = 0  # Number of projects that have official_website
    
    # Duplication metrics
    duplicate_rate_by_id: float = 0.0
    duplicate_rate_by_domain: float = 0.0
    
    # Time range statistics
    first_run: Optional[str] = None
    last_run: Optional[str] = None
    time_span_days: Optional[float] = None
    avg_projects_per_run: float = 0.0
    
    # New vs revisit tracking
    runs_stats: Dict[str, Dict[str, int]] = None  # run_id -> {new: int, revisit: int}
    
    # Daily trends
    daily_trends: Dict[str, int] = None  # date -> new_projects_count
    trend_hotspots: List[tuple] = None  # [(date, count), ...] for dates with count > 2
    
    # Drift detection
    domain_to_ids: Dict[str, Set[str]] = None  # domain -> {id1, id2, ...}
    id_to_domains: Dict[str, Set[str]] = None  # id -> {domain1, domain2, ...}
    
    # Collision monitoring
    id_basis_collisions: Dict[str, Set[str]] = None  # id -> {basis_value1, basis_value2, ...}
    
    # Top sources
    top_sources: List[tuple] = None  # [(source, count), ...]
    
    # Quality indicators
    empty_runs: int = 0  # Runs with zero projects
    empty_run_rate: float = 0.0  # Percentage of runs with no projects
    
    # Confidence distribution
    confidence_histogram: Dict[str, int] = None  # confidence_range -> count
    avg_confidence: float = 0.0
    confidence_completeness: float = 0.0  # Percentage of projects with confidence data
    
    # Error tracking
    bad_files: int = 0  # Files that couldn't be read or parsed
    bad_file_paths: List[str] = None  # Paths of bad files
    schema_versions: Dict[str, int] = None  # schema_version -> count
    schema_version_issues: int = 0  # Files with missing or inconsistent schema versions
    
    def __post_init__(self):
        if self.runs_stats is None:
            self.runs_stats = {}
        if self.daily_trends is None:
            self.daily_trends = {}
        if self.trend_hotspots is None:
            self.trend_hotspots = []
        if self.domain_to_ids is None:
            self.domain_to_ids = defaultdict(set)
        if self.id_to_domains is None:
            self.id_to_domains = defaultdict(set)
        if self.id_basis_collisions is None:
            self.id_basis_collisions = defaultdict(set)
        if self.top_sources is None:
            self.top_sources = []
        if self.confidence_histogram is None:
            self.confidence_histogram = {}
        if self.bad_file_paths is None:
            self.bad_file_paths = []
        if self.schema_versions is None:
            self.schema_versions = {}




def load_projects_from_file(file_path: Path) -> tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Load projects from a Step 3 output JSON file.
    
    Returns:
        tuple: (projects_list, file_info) where file_info contains metadata about loading
    """
    file_info = {
        'success': False,
        'error': None,
        'schema_version': None,
        'projects_count': 0
    }
    
    try:
        with file_path.open('r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Check schema version
        metadata = data.get('metadata', {})
        schema_version = metadata.get('schema_version', 'unknown')
        file_info['schema_version'] = schema_version
        
        # Extract run_id from metadata if available
        run_id = metadata.get('run_id', file_path.stem)
        
        # Add run_id to each project for tracking
        projects = data.get('projects', [])
        for project in projects:
            project['_run_id'] = run_id
            
        file_info['success'] = True
        file_info['projects_count'] = len(projects)
        return projects, file_info
        
    except json.JSONDecodeError as e:
        file_info['error'] = f"JSON decode error: {e}"
        logger.warning(f"Failed to parse JSON in {file_path}: {e}")
        return [], file_info
    except FileNotFoundError as e:
        file_info['error'] = f"File not found: {e}"
        logger.warning(f"File not found: {file_path}")
        return [], file_info
    except Exception as e:
        file_info['error'] = f"Unexpected error: {e}"
        logger.warning(f"Failed to load projects from {file_path}: {e}")
        return [], file_info


def find_projects_files(input_dir: Path) -> List[Path]:
    """Find all projects_*.json files in the input directory."""
    projects_files = []
    
    # Recursively find projects_*.json files
    for pattern in ['**/projects_*.json', '**/step3_*.json']:
        projects_files.extend(input_dir.glob(pattern))
    
    return sorted(projects_files)


def auto_discover_projects_files() -> List[Path]:
    """
    Auto-discover projects files from standard locations.
    
    Scans common output directories while avoiding content/, input/, logs/.
    """
    projects_files = []
    
    # Standard search paths (in order of priority)
    search_paths = [
        'data/output',
        'temp/output', 
        'temp/check_cli',
        'temp/test_out'
    ]
    
    # Patterns to search for
    patterns = ['**/projects_*.json', '**/step3_*.json']
    
    # Directories to exclude from scan
    exclude_dirs = {'content', 'input', 'logs', 'archived', '__pycache__'}
    
    for search_path in search_paths:
        base_path = Path(search_path)
        if not base_path.exists():
            continue
            
        for pattern in patterns:
            for file_path in base_path.glob(pattern):
                # Skip if any parent directory is in exclude list
                path_parts = set(file_path.parts)
                if path_parts.isdisjoint(exclude_dirs):
                    projects_files.append(file_path)
    
    # Remove duplicates and sort
    return sorted(set(projects_files))


def parse_run_id_timestamp(run_id: str) -> Optional[datetime]:
    """
    Parse timestamp from run_id format like '20250901T011645Z-b32a24'.
    
    Returns datetime in UTC or None if parsing fails.
    """
    try:
        # Extract timestamp part (before the dash)
        timestamp_part = run_id.split('-')[0]
        
        # Parse the timestamp (format: YYYYMMDDTHHMMSSZ)
        if len(timestamp_part) == 16 and timestamp_part.endswith('Z'):
            dt_str = timestamp_part[:-1]  # Remove 'Z'
            dt = datetime.strptime(dt_str, '%Y%m%dT%H%M%S')
            return dt.replace(tzinfo=timezone.utc)
    except (ValueError, IndexError):
        pass
    
    return None


def parse_filter_datetime(date_str: str) -> datetime:
    """
    Parse user-provided date string for --since/--until filters.
    
    Supports formats: YYYY-MM-DD, YYYY-MM-DDTHH:MM:SS, etc.
    Always returns datetime in UTC.
    """
    # Common date formats to try
    formats = [
        '%Y-%m-%d',                    # 2025-09-01
        '%Y-%m-%dT%H:%M:%S',          # 2025-09-01T10:00:00
        '%Y-%m-%dT%H:%M:%SZ',         # 2025-09-01T10:00:00Z
        '%Y-%m-%d %H:%M:%S',          # 2025-09-01 10:00:00
        '%Y%m%d',                     # 20250901
        '%Y%m%dT%H%M%S'               # 20250901T100000
    ]
    
    for fmt in formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    
    raise ValueError(f"Unable to parse date: {date_str}")


def get_project_timestamp(project_data: Dict[str, Any]) -> Optional[datetime]:
    """
    Extract timestamp from project data for filtering.
    
    Tries run_id timestamp first, then metadata.generated_at.
    """
    # Try to extract from run_id (most reliable)
    run_id = project_data.get('_run_id') or project_data.get('metadata', {}).get('run_id')
    if run_id:
        dt = parse_run_id_timestamp(run_id)
        if dt:
            return dt
    
    # Fallback to metadata.generated_at
    generated_at = project_data.get('metadata', {}).get('generated_at')
    if generated_at:
        try:
            # Try parsing ISO format
            if generated_at.endswith('Z'):
                dt = datetime.fromisoformat(generated_at[:-1] + '+00:00')
            else:
                dt = datetime.fromisoformat(generated_at)
            return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
        except ValueError:
            pass
    
    return None


def filter_projects_by_time(
    projects_files: List[Path],
    since: Optional[str] = None,
    until: Optional[str] = None
) -> List[Path]:
    """
    Filter projects files by time range based on run_id timestamps.
    """
    if not since and not until:
        return projects_files
    
    since_dt = parse_filter_datetime(since) if since else None
    until_dt = parse_filter_datetime(until) if until else None
    
    filtered_files = []
    
    for file_path in projects_files:
        # Try to determine file timestamp in this priority:
        # 1) Timestamp embedded in filename (projects_YYYYMMDDTHHMMSSZ_*.json)
        # 2) Run ID pattern in parent directory name (YYYYMMDDTHHMMSSZ-xxxxxx)
        # 3) Metadata.run_id or metadata.generated_at inside file
        file_dt: Optional[datetime] = None

        # 1) Timestamp in filename (allow either '-' or '_' separator before paramhash)
        m_ts = re.search(r'(\d{8}T\d{6}Z)', file_path.name)
        if m_ts:
            ts = m_ts.group(1)
            try:
                file_dt = datetime.strptime(ts[:-1], '%Y%m%dT%H%M%S').replace(tzinfo=timezone.utc)
            except ValueError:
                file_dt = None

        # 2) Run ID pattern in parent directories
        if file_dt is None:
            for parent in file_path.parents:
                m_run = re.search(r'(\d{8}T\d{6}Z-[a-f0-9]{6})', parent.name)
                if m_run:
                    dt = parse_run_id_timestamp(m_run.group(1))
                    if dt:
                        file_dt = dt
                        break

        # 3) Fallback: inspect file metadata
        if file_dt is None:
            try:
                with file_path.open('r', encoding='utf-8') as f:
                    doc = json.load(f)
                meta = doc.get('metadata', {}) if isinstance(doc, dict) else {}
                run_id = meta.get('run_id')
                if run_id:
                    file_dt = parse_run_id_timestamp(run_id)
                if file_dt is None and meta.get('generated_at'):
                    gen = meta['generated_at']
                    try:
                        if gen.endswith('Z'):
                            file_dt = datetime.fromisoformat(gen[:-1] + '+00:00')
                        else:
                            file_dt = datetime.fromisoformat(gen)
                        if file_dt.tzinfo is None:
                            file_dt = file_dt.replace(tzinfo=timezone.utc)
                        else:
                            file_dt = file_dt.astimezone(timezone.utc)
                    except Exception:
                        file_dt = None
            except Exception:
                # If file can’t be read or parsed, keep conservative behavior
                file_dt = None

        # Apply time filters if we have a timestamp, otherwise include conservatively
        if file_dt is not None:
            if since_dt and file_dt < since_dt:
                continue
            if until_dt and file_dt > until_dt:
                continue
        
        filtered_files.append(file_path)
    
    return filtered_files


def analyze_projects(all_projects: List[Dict[str, Any]], file_infos: List[Dict[str, Any]] = None) -> ProjectStats:
    """Analyze projects and compute statistics."""
    stats = ProjectStats()
    
    # Track seen IDs and domains across runs
    seen_ids = set()
    seen_domains = set()
    all_ids = []
    all_domains = []
    
    # Track by run
    run_projects = defaultdict(list)  # run_id -> projects
    
    # Source counting
    source_counter = Counter()
    
    for project in all_projects:
        run_id = project.get('_run_id', 'unknown')
        project_id = project.get('id')
        
        run_projects[run_id].append(project)
        
        if project_id:
            all_ids.append(project_id)
            seen_ids.add(project_id)
            
            # Extract domain from official_website
            official_website = project.get('official_website')
            if official_website:
                domain = extract_etld_plus1(official_website)
                if domain:
                    all_domains.append(domain)
                    seen_domains.add(domain)
                    
                    # Track ID-domain relationships for drift detection
                    stats.domain_to_ids[domain].add(project_id)
                    stats.id_to_domains[project_id].add(domain)
            
            # Track ID basis for collision detection
            id_basis = project.get('analysis', {}).get('id_basis', {})
            if id_basis and 'value' in id_basis:
                stats.id_basis_collisions[project_id].add(id_basis['value'])
        
        # Count sources
        source_refs = project.get('source_refs', [])
        for ref in source_refs:
            # Try to extract source from URL or use a default
            url = ref.get('url', '')
            if url:
                domain = extract_etld_plus1(url)
                if domain:
                    source_counter[domain] += 1
    
    # Basic counts
    stats.total_runs = len(run_projects)
    stats.total_projects = len(all_projects)
    stats.unique_projects_by_id = len(seen_ids)
    stats.unique_projects_by_domain = len(seen_domains)
    stats.projects_with_domain = len([p for p in all_projects if p.get('official_website')])
    
    # Duplication rates
    if stats.total_projects > 0:
        stats.duplicate_rate_by_id = 1.0 - (stats.unique_projects_by_id / stats.total_projects)
    # For domain-based duplication, only consider projects that actually have a domain
    total_with_domain = len(all_domains)
    if total_with_domain > 0:
        stats.duplicate_rate_by_domain = 1.0 - (stats.unique_projects_by_domain / total_with_domain)
    else:
        stats.duplicate_rate_by_domain = 0.0
    
    # New vs revisit analysis
    global_seen_ids = set()
    global_seen_domains = set()
    
    for run_id in sorted(run_projects.keys()):
        projects = run_projects[run_id]
        
        new_ids = set()
        revisit_ids = set()
        
        for project in projects:
            project_id = project.get('id')
            if not project_id:
                continue
                
            if project_id in global_seen_ids:
                revisit_ids.add(project_id)
            else:
                new_ids.add(project_id)
                global_seen_ids.add(project_id)
        
        total_for_run = len(new_ids) + len(revisit_ids)
        revisit_rate = len(revisit_ids) / total_for_run if total_for_run > 0 else 0.0
        
        stats.runs_stats[run_id] = {
            'new': len(new_ids),
            'revisit': len(revisit_ids),
            'total': total_for_run,
            'revisit_rate': revisit_rate
        }
    
    # Top sources
    stats.top_sources = source_counter.most_common(10)
    
    # Quality indicators - empty runs analysis
    runs_with_projects = set(run_id for run_id, projects in run_projects.items() if len(projects) > 0)
    stats.empty_runs = stats.total_runs - len(runs_with_projects)
    stats.empty_run_rate = stats.empty_runs / stats.total_runs if stats.total_runs > 0 else 0.0
    
    # Confidence distribution analysis
    confidence_values = []
    confidence_buckets = {
        '0.0-0.2': 0,    # Very low
        '0.2-0.4': 0,    # Low
        '0.4-0.6': 0,    # Medium
        '0.6-0.8': 0,    # High  
        '0.8-1.0': 0     # Very high
    }
    
    projects_with_confidence = 0
    for project in all_projects:
        confidence = project.get('confidence_score')
        if confidence is not None:
            projects_with_confidence += 1
            confidence_values.append(float(confidence))
            
            # Categorize into buckets
            if confidence < 0.2:
                confidence_buckets['0.0-0.2'] += 1
            elif confidence < 0.4:
                confidence_buckets['0.2-0.4'] += 1
            elif confidence < 0.6:
                confidence_buckets['0.4-0.6'] += 1
            elif confidence < 0.8:
                confidence_buckets['0.6-0.8'] += 1
            else:
                confidence_buckets['0.8-1.0'] += 1
    
    stats.confidence_histogram = confidence_buckets
    stats.avg_confidence = sum(confidence_values) / len(confidence_values) if confidence_values else 0.0
    stats.confidence_completeness = projects_with_confidence / stats.total_projects if stats.total_projects > 0 else 0.0
    
    # Process file loading errors and schema versions if provided
    if file_infos:
        schema_version_counter = Counter()
        for file_info in file_infos:
            if not file_info['success']:
                stats.bad_files += 1
                # We don't have the file path here, but we can track the count
            else:
                schema_version = file_info.get('schema_version', 'unknown')
                schema_version_counter[schema_version] += 1
        
        stats.schema_versions = dict(schema_version_counter)
        # Count schema version issues (missing or multiple different versions)
        unique_versions = set(v for v in stats.schema_versions.keys() if v != 'unknown')
        if 'unknown' in stats.schema_versions or len(unique_versions) > 1:
            stats.schema_version_issues = stats.schema_versions.get('unknown', 0) + (len(unique_versions) - 1 if len(unique_versions) > 1 else 0)
    
    # Calculate time range statistics
    if run_projects:
        # Get sorted list of run_ids for time analysis
        sorted_run_ids = sorted(run_projects.keys())
        stats.first_run = sorted_run_ids[0] if sorted_run_ids else None
        stats.last_run = sorted_run_ids[-1] if sorted_run_ids else None
        
        # Calculate time span in days
        if stats.first_run and stats.last_run and stats.first_run != stats.last_run:
            first_dt = parse_run_id_timestamp(stats.first_run)
            last_dt = parse_run_id_timestamp(stats.last_run)
            if first_dt and last_dt:
                stats.time_span_days = (last_dt - first_dt).total_seconds() / 86400.0
        
        # Calculate average projects per run
        stats.avg_projects_per_run = stats.total_projects / stats.total_runs if stats.total_runs > 0 else 0.0
    
    # Daily trend analysis - track new projects by discovered_at date
    daily_new_count = defaultdict(int)
    global_seen_for_trends = set()
    
    for project in all_projects:
        project_id = project.get('id')
        if not project_id:
            continue
            
        # Get discovered_at date - try different sources
        discovered_at = None
        
        # First try project-level discovered_at
        if project.get('discovered_at'):
            discovered_at = project['discovered_at']
        # Fall back to metadata generated_at
        elif project.get('_run_id'):
            run_id = project['_run_id']
            # Extract date from run_id format: YYYYMMDDTHHMMSSZ-hash
            match = re.match(r'^(\d{8})', run_id)
            if match:
                date_str = match.group(1)
                # Convert to YYYY-MM-DD format
                discovered_at = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
        
        if discovered_at and project_id not in global_seen_for_trends:
            # Extract date part only (YYYY-MM-DD)
            if 'T' in discovered_at:
                date_part = discovered_at.split('T')[0]
            else:
                date_part = discovered_at[:10]  # First 10 chars should be YYYY-MM-DD
                
            daily_new_count[date_part] += 1
            global_seen_for_trends.add(project_id)
    
    # Store daily trends and identify hotspots
    stats.daily_trends = dict(daily_new_count)
    stats.trend_hotspots = [(date, count) for date, count in daily_new_count.items() if count > 2]
    stats.trend_hotspots.sort(key=lambda x: x[1], reverse=True)  # Sort by count descending
    
    return stats


def build_project_list_for_csv(all_projects: List[Dict[str, Any]], stats: ProjectStats) -> List[Dict[str, Any]]:
    """Build project list data structure for CSV export."""
    # Organize projects by ID
    projects_by_id = defaultdict(list)
    for project in all_projects:
        project_id = project.get('id')
        if project_id:
            projects_by_id[project_id].append(project)
    
    # Build CSV rows
    csv_rows = []
    
    for project_id, project_instances in projects_by_id.items():
        # Get representative project data from first instance
        rep_project = project_instances[0]
        
        # Basic fields
        name = rep_project.get('name', '')
        appearances = len(project_instances)
        run_ids = {p.get('_run_id') for p in project_instances if p.get('_run_id')}
        run_count = len(run_ids)
        
        # Time range analysis
        timestamps = []
        for project in project_instances:
            # Try discovered_at first, fallback to run_id timestamp
            discovered_at = project.get('discovered_at')
            if discovered_at:
                try:
                    if 'T' in discovered_at:
                        dt = datetime.fromisoformat(discovered_at.replace('Z', '+00:00'))
                    else:
                        dt = datetime.fromisoformat(discovered_at + 'T00:00:00+00:00')
                    timestamps.append(dt)
                except ValueError:
                    pass
            elif project.get('_run_id'):
                dt = parse_run_id_timestamp(project['_run_id'])
                if dt:
                    timestamps.append(dt)
        
        # Determine first/last seen
        if timestamps:
            timestamps.sort()
            first_seen = timestamps[0].strftime('%Y-%m-%d')
            last_seen = timestamps[-1].strftime('%Y-%m-%d')
        else:
            # Fallback to run_ids as strings
            sorted_runs = sorted(run_ids) if run_ids else []
            first_seen = sorted_runs[0][:8] if sorted_runs else ''  # YYYYMMDD part
            last_seen = sorted_runs[-1][:8] if sorted_runs else ''
            # Convert to YYYY-MM-DD format
            if len(first_seen) == 8:
                first_seen = f"{first_seen[:4]}-{first_seen[4:6]}-{first_seen[6:8]}"
            if len(last_seen) == 8:
                last_seen = f"{last_seen[:4]}-{last_seen[4:6]}-{last_seen[6:8]}"
        
        # Collect domains
        domains = set()
        for project in project_instances:
            official_website = project.get('official_website')
            if official_website:
                domain = extract_etld_plus1(official_website)
                if domain:
                    domains.add(domain)
        domains_str = ','.join(sorted(domains)) if domains else ''
        
        # Check for drift
        has_drift = (
            project_id in stats.id_to_domains and len(stats.id_to_domains[project_id]) > 1
        ) or (
            any(len(stats.domain_to_ids.get(d, set())) > 1 for d in domains)
        )
        
        # Check if it's a hotspot (appears in daily trend hotspots)
        is_hotspot = False
        for date, count in stats.trend_hotspots:
            # Check if this project appears on hotspot dates
            for project in project_instances:
                discovered_at = project.get('discovered_at', '')
                if discovered_at.startswith(date):
                    is_hotspot = True
                    break
            if is_hotspot:
                break
        
        # Count sources
        sources = set()
        for project in project_instances:
            source_refs = project.get('source_refs', [])
            for ref in source_refs:
                url = ref.get('url', '')
                if url:
                    domain = extract_etld_plus1(url)
                    if domain:
                        sources.add(domain)
        sources_count = len(sources)
        
        # Build CSV row
        csv_row = {
            'id': project_id,
            'name': name,
            'first_seen': first_seen,
            'last_seen': last_seen,
            'appearances': appearances,
            'run_count': run_count,
            'domains': domains_str,
            'has_drift': 'yes' if has_drift else 'no',
            'is_hotspot': 'yes' if is_hotspot else 'no',
            'sources_count': sources_count
        }
        
        csv_rows.append(csv_row)
    
    # Sort by appearances (descending) then by ID
    csv_rows.sort(key=lambda x: (-x['appearances'], x['id']))
    
    return csv_rows


def export_projects_to_csv(csv_rows: List[Dict[str, Any]], output_path: Path) -> None:
    """Export project list to CSV file."""
    fieldnames = [
        'id', 'name', 'first_seen', 'last_seen', 'appearances', 
        'run_count', 'domains', 'has_drift', 'is_hotspot', 'sources_count'
    ]
    
    # Ensure parent directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with output_path.open('w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)


@click.group(name="stats")
def stats_cli():
    """Project statistics and analysis tools."""
    pass


@stats_cli.command("project-summary")
@click.option(
    '--input-dir',
    type=click.Path(exists=False, file_okay=False, path_type=Path),
    help='Directory containing projects_*.json files'
)
@click.option(
    '--input-glob',
    type=str,
    help='Glob pattern for input files (alternative to --input-dir)'
)
@click.option(
    '--auto-discover',
    is_flag=True,
    help='Auto-discover projects files from standard output directories'
)
@click.option(
    '--dry-run',
    is_flag=True,
    help='List files that would be processed without running analysis'
)
@click.option(
    '--summary-json',
    type=click.Path(path_type=Path),
    help='Output path for machine-readable JSON summary'
)
@click.option(
    '--by',
    type=click.Choice(['id', 'domain', 'both']),
    default='both',
    help='Analysis mode: by project ID, domain, or both'
)
@click.option(
    '--since',
    type=str,
    help='Filter runs since this date (e.g., 2025-09-01, 2025-09-01T10:00:00)'
)
@click.option(
    '--until',
    type=str,
    help='Filter runs until this date (e.g., 2025-09-02, 2025-09-02T10:00:00)'
)
@click.option(
    '--export-csv',
    type=click.Path(path_type=Path),
    help='Export project list to CSV file (id, name, first_seen, last_seen, appearances, run_count, domains, has_drift, is_hotspot, sources_count)'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Enable verbose logging'
)
def project_summary(
    input_dir: Optional[Path],
    input_glob: Optional[str], 
    auto_discover: bool,
    dry_run: bool,
    summary_json: Optional[Path],
    by: str,
    since: Optional[str],
    until: Optional[str],
    export_csv: Optional[Path],
    verbose: bool
):
    """
    Generate cross-run project statistics and duplication analysis.
    
    Analyzes Step 3 output files to provide insights into project discovery
    patterns, duplication rates, and potential ID/domain drift issues.
    
    Examples:
    \b
      # Auto-discover and analyze all runs
      python run.py stats project-summary --auto-discover
      
      # Preview files that would be processed
      python run.py stats project-summary --auto-discover --dry-run
      
      # Basic analysis of specific directory
      python run.py stats project-summary --input-dir data/output
      
      # Generate JSON report
      python run.py stats project-summary --auto-discover --summary-json report.json
      
      # Export project list to CSV
      python run.py stats project-summary --auto-discover --export-csv projects.csv
    """
    # Setup logging (avoid duplicate handlers)
    level = logging.DEBUG if verbose else logging.INFO
    if not logging.getLogger().handlers:
        logging.basicConfig(level=level, format='%(levelname)s: %(message)s')
    else:
        logging.getLogger().setLevel(level)
    
    try:
        # Validate mutually exclusive arguments
        input_sources = sum([bool(input_dir), bool(input_glob), auto_discover])
        if input_sources == 0:
            # Preserve backward-compatible error message used by tests
            raise click.ClickException("Must specify either --input-dir or --input-glob")
        if input_sources > 1:
            # Preserve backward-compatible error message used by tests
            raise click.ClickException("Cannot specify both --input-dir and --input-glob")
        
        # Find input files based on chosen method
        if auto_discover:
            projects_files = auto_discover_projects_files()
        elif input_dir:
            # Validate directory existence here (not at option-parse time)
            if not input_dir.exists():
                raise click.ClickException(f"Input directory does not exist: {input_dir}")
            projects_files = find_projects_files(input_dir)
        else:
            # Handle glob pattern
            projects_files = []
            for pattern_path in Path('.').glob(input_glob):
                if pattern_path.is_file():
                    projects_files.append(pattern_path)
            projects_files.sort()
        
        # Apply time filtering if specified
        if since or until:
            try:
                original_count = len(projects_files)
                projects_files = filter_projects_by_time(projects_files, since, until)
                filtered_count = len(projects_files)
                
                if verbose:
                    click.echo(f"🕒 Time filter applied: {original_count} → {filtered_count} files")
                    if since:
                        click.echo(f"  Since: {since}")
                    if until:
                        click.echo(f"  Until: {until}")
                    
            except ValueError as e:
                raise click.ClickException(f"Date parsing error: {e}")
        
        if not projects_files:
            click.echo("❌ No projects files found")
            return
        
        # Handle dry-run mode
        if dry_run:
            click.echo(f"📁 Found {len(projects_files)} projects files (dry-run mode):")
            for file_path in projects_files:
                click.echo(f"  📄 {file_path}")
            return
        
        click.echo(f"📁 Found {len(projects_files)} projects files")
        
        # Load all projects with progress bar
        all_projects = []
        file_infos = []
        bad_files = []
        
        if verbose:
            # Verbose mode: show detailed progress
            for file_path in projects_files:
                projects, file_info = load_projects_from_file(file_path)
                all_projects.extend(projects)
                file_infos.append(file_info)
                
                if file_info['success']:
                    click.echo(f"  ✅ {file_path.name}: {len(projects)} projects (schema: {file_info['schema_version']})")
                else:
                    click.echo(f"  ❌ {file_path.name}: {file_info['error']}")
                    bad_files.append(str(file_path))
        else:
            # Standard mode: show progress bar
            with click.progressbar(projects_files, label='Loading projects files') as files:
                for file_path in files:
                    projects, file_info = load_projects_from_file(file_path)
                    all_projects.extend(projects)
                    file_infos.append(file_info)
                    
                    if not file_info['success']:
                        bad_files.append(str(file_path))
        
        # Store bad file paths in file_infos for later use
        for i, file_info in enumerate(file_infos):
            if not file_info['success']:
                file_info['file_path'] = bad_files[len([f for f in file_infos[:i+1] if not f['success']]) - 1]
        
        # Report loading results
        good_files = len([f for f in file_infos if f['success']])
        if bad_files:
            click.echo(f"📊 Loading complete: {good_files} successful, {len(bad_files)} failed")
            if verbose:
                click.echo(f"   Failed files: {', '.join([Path(p).name for p in bad_files[:5]])}" + 
                          (f" ... and {len(bad_files)-5} more" if len(bad_files) > 5 else ""))
        else:
            click.echo(f"📊 Loading complete: all {good_files} files loaded successfully")
        
        if not all_projects:
            click.echo("❌ No projects data found in any files")
            return
        
        # Analyze projects
        stats = analyze_projects(all_projects, file_infos)
        
        # Display text summary
        click.echo(f"\n📊 Cross-Run Project Summary")
        click.echo(f"{'='*50}")
        
        # Basic overview
        click.echo(f"📈 Total runs analyzed: {stats.total_runs}")
        click.echo(f"📋 Total projects found: {stats.total_projects}")
        
        if by in ['id', 'both']:
            click.echo(f"🏷️  Unique projects (by ID): {stats.unique_projects_by_id}")
            click.echo(f"🔄 Duplication rate (by ID): {stats.duplicate_rate_by_id:.1%}")
        
        if by in ['domain', 'both']:
            click.echo(f"🌐 Unique projects (by domain): {stats.unique_projects_by_domain}")
            click.echo(f"🔄 Duplication rate (by domain): {stats.duplicate_rate_by_domain:.1%}")
            click.echo(f"🔎 Domain coverage: {stats.projects_with_domain}/{stats.total_projects} projects with official website")
        
        # Time range statistics
        if stats.first_run and stats.last_run:
            click.echo(f"\n⏰ Time Range Analysis:")
            click.echo(f"  🏁 First run: {stats.first_run}")
            click.echo(f"  🏁 Last run: {stats.last_run}")
            if stats.time_span_days is not None:
                if stats.time_span_days >= 1:
                    click.echo(f"  📅 Time span: {stats.time_span_days:.1f} days")
                else:
                    hours = stats.time_span_days * 24
                    click.echo(f"  📅 Time span: {hours:.1f} hours")
            click.echo(f"  📊 Avg projects per run: {stats.avg_projects_per_run:.1f}")
        
        # Daily trends and hotspots
        if stats.trend_hotspots:
            click.echo(f"\n📈 Daily Trend Hotspots (>2 new projects):")
            for i, (date, count) in enumerate(stats.trend_hotspots[:10]):
                if i < 5:  # Show top 5 with full details
                    click.echo(f"  🔥 {date}: {count} new projects")
                else:  # Show remaining as compact list
                    if i == 5:
                        remaining_dates = [f"{date}({count})" for date, count in stats.trend_hotspots[5:10]]
                        click.echo(f"  📋 More: {', '.join(remaining_dates)}")
                    break
        elif stats.daily_trends:
            total_days_with_data = len([count for count in stats.daily_trends.values() if count > 0])
            avg_new_per_day = sum(stats.daily_trends.values()) / len(stats.daily_trends) if stats.daily_trends else 0
            click.echo(f"\n📈 Daily Trends Summary:")
            click.echo(f"  📅 Days with new projects: {total_days_with_data}")
            click.echo(f"  📊 Avg new projects per day: {avg_new_per_day:.1f}")
        
        # New vs revisit analysis
        if stats.runs_stats:
            click.echo(f"\n📊 Run-by-Run Analysis:")
            for run_id in sorted(stats.runs_stats.keys()):
                run_stats = stats.runs_stats[run_id]
                click.echo(f"  📅 {run_id}: {run_stats['new']} new, "
                          f"{run_stats['revisit']} revisit "
                          f"({run_stats['revisit_rate']:.1%} revisit rate)")
        
        # Drift detection
        drift_domains = {d: ids for d, ids in stats.domain_to_ids.items() if len(ids) > 1}
        drift_ids = {id: domains for id, domains in stats.id_to_domains.items() if len(domains) > 1}
        
        if drift_domains or drift_ids:
            click.echo(f"\n⚠️  Drift Detection:")
            if drift_domains:
                click.echo(f"  🌐 Domain→multiple IDs: {len(drift_domains)} cases")
                for domain, ids in list(drift_domains.items())[:3]:
                    click.echo(f"    {domain}: {len(ids)} IDs ({', '.join(list(ids)[:3])}{', ...' if len(ids) > 3 else ''})")
            
            if drift_ids:
                click.echo(f"  🏷️  ID→multiple domains: {len(drift_ids)} cases")
                for project_id, domains in list(drift_ids.items())[:3]:
                    click.echo(f"    {project_id}: {len(domains)} domains ({', '.join(list(domains)[:3])}{', ...' if len(domains) > 3 else ''})")
        
        # Collision monitoring
        collisions = {id: bases for id, bases in stats.id_basis_collisions.items() if len(bases) > 1}
        if collisions:
            click.echo(f"\n🚨 Potential ID Collisions: {len(collisions)} cases")
            for project_id, bases in list(collisions.items())[:3]:
                click.echo(f"  {project_id}: {len(bases)} basis values")
        
        # Top sources
        if stats.top_sources:
            click.echo(f"\n🌟 Top Sources:")
            for source, count in stats.top_sources[:5]:
                click.echo(f"  {source}: {count} references")
        
        # Quality indicators
        click.echo(f"\n📋 Data Quality Indicators:")
        click.echo(f"  🔍 Empty runs: {stats.empty_runs}/{stats.total_runs} ({stats.empty_run_rate:.1%})")
        click.echo(f"  🎯 Confidence completeness: {stats.confidence_completeness:.1%} of projects have confidence scores")
        if stats.avg_confidence > 0:
            click.echo(f"  📊 Average confidence: {stats.avg_confidence:.2f}")
        
        # Confidence distribution
        if any(count > 0 for count in stats.confidence_histogram.values()):
            click.echo(f"\n📈 Confidence Distribution:")
            for confidence_range in ['0.0-0.2', '0.2-0.4', '0.4-0.6', '0.6-0.8', '0.8-1.0']:
                count = stats.confidence_histogram.get(confidence_range, 0)
                if count > 0:
                    bar_length = min(20, count)  # Simple text bar visualization
                    bar = '█' * bar_length
                    click.echo(f"  {confidence_range}: {count:3d} {bar}")
        
        # Schema version analysis
        if stats.schema_versions:
            click.echo(f"\n🔧 Schema Version Analysis:")
            total_files_with_schema = sum(stats.schema_versions.values())
            for version, count in sorted(stats.schema_versions.items()):
                if version == 'unknown':
                    click.echo(f"  ⚠️  Unknown/missing: {count} files")
                else:
                    click.echo(f"  📝 Version {version}: {count} files")
            
            if stats.schema_version_issues > 0:
                click.echo(f"  ⚠️  Version inconsistencies: {stats.schema_version_issues} files")
            else:
                click.echo(f"  ✅ Version consistency: all files use consistent schema versions")
        
        # File loading errors summary
        if stats.bad_files > 0:
            click.echo(f"\n⚠️  File Loading Issues:")
            click.echo(f"  💔 Corrupted/unreadable files: {stats.bad_files}")
            click.echo(f"  📊 Success rate: {((len(projects_files) - stats.bad_files) / len(projects_files)):.1%}")
        
        # Generate JSON summary if requested
        if summary_json:
            json_data = {
                "metadata": {
                    "generated_at": now_utc_iso(),
                    "analysis_mode": by,
                    "files_analyzed": len(projects_files),
                    "schema_version": "1.0.0"
                },
                "summary": {
                    "total_runs": stats.total_runs,
                    "total_projects": stats.total_projects,
                    "unique_projects_by_id": stats.unique_projects_by_id,
                    "unique_projects_by_domain": stats.unique_projects_by_domain,
                    "projects_with_domain": stats.projects_with_domain,
                    "duplicate_rate_by_id": round(stats.duplicate_rate_by_id, 3),
                    "duplicate_rate_by_domain": round(stats.duplicate_rate_by_domain, 3)
                },
                "time_range": {
                    "first_run": stats.first_run,
                    "last_run": stats.last_run,
                    "time_span_days": round(stats.time_span_days, 2) if stats.time_span_days is not None else None,
                    "avg_projects_per_run": round(stats.avg_projects_per_run, 1)
                },
                "daily_trends": {
                    "trend_hotspots": [{"date": date, "new_projects": count} for date, count in stats.trend_hotspots],
                    "daily_data": stats.daily_trends,
                    "total_active_days": len([count for count in stats.daily_trends.values() if count > 0])
                },
                "runs_analysis": stats.runs_stats,
                "drift_detection": {
                    "domain_to_multiple_ids": len(drift_domains),
                    "id_to_multiple_domains": len(drift_ids),
                    "examples": {
                        "domain_splits": [
                            {"domain": d, "id_count": len(ids), "ids": list(ids)[:5]}
                            for d, ids in list(drift_domains.items())[:5]
                        ],
                        "id_splits": [
                            {"id": id, "domain_count": len(domains), "domains": list(domains)[:5]}
                            for id, domains in list(drift_ids.items())[:5]
                        ]
                    }
                },
                "collision_monitoring": {
                    "potential_collisions": len(collisions),
                    "examples": [
                        {"id": id, "basis_count": len(bases), "bases": list(bases)}
                        for id, bases in list(collisions.items())[:5]
                    ]
                },
                "top_sources": [{"source": s, "count": c} for s, c in stats.top_sources],
                "quality_indicators": {
                    "empty_runs": stats.empty_runs,
                    "empty_run_rate": round(stats.empty_run_rate, 3),
                    "confidence_completeness": round(stats.confidence_completeness, 3),
                    "avg_confidence": round(stats.avg_confidence, 3)
                },
                "confidence_distribution": stats.confidence_histogram,
                "file_loading": {
                    "total_files": len(projects_files),
                    "successful_files": len(projects_files) - stats.bad_files,
                    "failed_files": stats.bad_files,
                    "success_rate": round((len(projects_files) - stats.bad_files) / len(projects_files), 3) if projects_files else 0.0
                },
                "schema_analysis": {
                    "versions_found": stats.schema_versions,
                    "version_issues": stats.schema_version_issues,
                    "has_consistency_issues": stats.schema_version_issues > 0
                }
            }
            
            # Write JSON summary
            summary_json.parent.mkdir(parents=True, exist_ok=True)
            summary_json.write_text(
                json.dumps(json_data, ensure_ascii=False, indent=2),
                encoding='utf-8'
            )
            click.echo(f"\n📋 Summary JSON written to: {summary_json}")
        
        # Generate CSV export if requested
        if export_csv:
            csv_rows = build_project_list_for_csv(all_projects, stats)
            export_projects_to_csv(csv_rows, export_csv)
            click.echo(f"\n📄 Project list CSV exported to: {export_csv}")
            click.echo(f"   Contains {len(csv_rows)} unique projects with detailed analysis")
        
        # Decision support
        click.echo(f"\n🎯 Registry Implementation Recommendation:")
        
        should_implement = False
        reasons = []
        
        if stats.duplicate_rate_by_domain > 0.10 or stats.duplicate_rate_by_id > 0.10:
            should_implement = True
            reasons.append(f"High duplication rate (domain: {stats.duplicate_rate_by_domain:.1%}, id: {stats.duplicate_rate_by_id:.1%})")
        
        if len(drift_domains) > 2 or len(drift_ids) > 2:
            should_implement = True
            reasons.append(f"Significant drift detected ({len(drift_domains)} domain splits, {len(drift_ids)} ID splits)")
        
        if len(collisions) > 0:
            should_implement = True
            reasons.append(f"Potential ID collisions detected ({len(collisions)} cases)")
        
        if should_implement:
            click.echo(f"  ✅ RECOMMENDED: Implement full Registry system")
            for reason in reasons:
                click.echo(f"    • {reason}")
        else:
            click.echo(f"  ⏸️  DEFER: Current stats don't justify full Registry overhead")
            click.echo(f"    • Duplication rates are acceptable (< 10%)")
            click.echo(f"    • No significant drift or collisions detected")
        
        click.echo(f"\n✅ Analysis complete!")
        
    except Exception as e:
        if isinstance(e, click.ClickException):
            raise
        raise click.ClickException(f"Error generating project summary: {e}")
