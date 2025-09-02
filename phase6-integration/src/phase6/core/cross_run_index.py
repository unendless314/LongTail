"""
Cross-run deduplication index for Step 2 content crawl.

Provides persistent URL+checksum index to avoid re-crawling content across runs.
Supports monthly rotation, staleness checks, and concurrent access safety.
"""

from __future__ import annotations

import os
import json
import logging
import time
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple, NamedTuple
from dataclasses import dataclass
import fcntl
from contextlib import contextmanager

from ..utils.timezone import now_utc_iso, parse_datetime_or_default
from ..core.url_utils import canonicalize_url


logger = logging.getLogger(__name__)


class IndexEntry(NamedTuple):
    """Index entry for cross-run deduplication."""
    canonical_url: str
    checksum_sha256: str
    content_relpath: str
    run_id: str
    fetched_at: str
    crawl_method: str
    source_jsonl_relpath: Optional[str] = None
    text_length: Optional[int] = None
    status: str = "success"
    schema_version: str = "v1"
    canonicalizer_version: Optional[str] = None


@dataclass
class IndexStats:
    """Statistics about index loading and usage."""
    index_loaded_entries: int = 0
    index_files_loaded: int = 0
    cache_state: str = "cold"  # "cold" or "warm"
    index_hits: int = 0
    file_scan_hits: int = 0  # Fallback to existing logic
    fetches: int = 0  # New fetches performed
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for metadata output."""
        return {
            "index_loaded_entries": self.index_loaded_entries,
            "index_files_loaded": self.index_files_loaded,
            "cache_state": self.cache_state,
            "index_hits": self.index_hits,
            "file_scan_hits": self.file_scan_hits,
            "fetches": self.fetches
        }


class CrossRunIndex:
    """Cross-run deduplication index manager."""
    
    def __init__(self, output_root: str):
        self.output_root = Path(output_root)
        self.index_dir = self.output_root / "index"
        self.index_dir.mkdir(parents=True, exist_ok=True)
        
        # Configuration from environment
        self.enabled = os.getenv("ENABLE_CROSS_RUN_INDEX", "1").lower() in {"1", "true", "yes"}
        self.index_file_path = Path(os.getenv("INDEX_FILE_PATH", 
                                           str(self.index_dir / "step2_url_index.jsonl")))
        self.max_age_days = int(os.getenv("INDEX_MAX_AGE_DAYS", "14"))
        self.retention_months = int(os.getenv("INDEX_RETENTION_MONTHS", "6"))
        self.rotate_monthly = os.getenv("INDEX_ROTATE_MONTHLY", "1").lower() in {"1", "true", "yes"}
        
        # In-memory index maps
        self.url_index: Dict[str, IndexEntry] = {}  # canonical_url -> entry
        self.checksum_index: Dict[str, IndexEntry] = {}  # checksum -> entry
        
        # Statistics
        self.stats = IndexStats()
        
        # Delta entries for this run (will be appended at the end)
        self.delta_entries: List[IndexEntry] = []
        
        logger.debug(f"CrossRunIndex initialized: enabled={self.enabled}, "
                    f"max_age_days={self.max_age_days}, rotate_monthly={self.rotate_monthly}")
    
    def _get_index_files(self) -> List[Path]:
        """Get all index files (current + rotated) for loading."""
        files = []
        
        # Current index file
        if self.index_file_path.exists():
            files.append(self.index_file_path)
        
        if self.rotate_monthly:
            # Find rotated monthly files: step2_url_index-YYYYMM.jsonl
            for index_file in self.index_dir.glob("step2_url_index-*.jsonl"):
                if index_file != self.index_file_path:  # Avoid duplicating current file
                    files.append(index_file)
        
        return sorted(files)  # Process in consistent order
    
    def _is_entry_stale(self, entry: IndexEntry) -> bool:
        """Check if index entry is too old to reuse."""
        try:
            fetched_dt = parse_datetime_or_default(entry.fetched_at, 
                                                 datetime.now(timezone.utc) - timedelta(days=999))
            now_dt = datetime.now(timezone.utc)
            age_days = (now_dt - fetched_dt).days
            
            is_stale = age_days > self.max_age_days
            if is_stale:
                logger.debug(f"Entry stale (age {age_days}d > {self.max_age_days}d): {entry.canonical_url}")
            return is_stale
            
        except Exception as e:
            logger.warning(f"Error checking staleness for {entry.canonical_url}: {e}")
            return True  # Treat parsing errors as stale
    
    def _content_file_exists(self, entry: IndexEntry) -> bool:
        """Check if content file exists on disk."""
        if not entry.content_relpath:
            return False
        
        # Validate that stored path is indeed relative
        if Path(entry.content_relpath).is_absolute():
            logger.warning(f"Index contains absolute path (portability issue): {entry.content_relpath}")
            return False
        
        content_root = Path(os.getenv("CONTENT_ROOT", "data/content")).resolve()
        content_path = content_root / entry.content_relpath
        exists = content_path.exists()
        
        if not exists:
            logger.debug(f"Content file missing: {content_path}")
        return exists
    
    def load_index(self) -> None:
        """Load index files into memory."""
        if not self.enabled:
            logger.debug("Cross-run index disabled, skipping load")
            return
        
        index_files = self._get_index_files()
        
        if not index_files:
            logger.info("No index files found - cold cache")
            self.stats.cache_state = "cold"
            return
        
        logger.info(f"Loading cross-run index from {len(index_files)} files")
        
        total_entries = 0
        valid_entries = 0
        
        for index_file in index_files:
            logger.debug(f"Loading index file: {index_file}")
            
            try:
                with index_file.open('r', encoding='utf-8') as f:
                    for line_num, line in enumerate(f, 1):
                        line = line.strip()
                        
                        # Skip comments and empty lines
                        if not line or line.startswith('#'):
                            continue
                        
                        try:
                            data = json.loads(line)
                            entry = IndexEntry(**data)
                            total_entries += 1
                            
                            # Skip stale entries
                            if self._is_entry_stale(entry):
                                continue
                            
                            # Skip entries with missing content files
                            if not self._content_file_exists(entry):
                                continue
                            
                            # Skip entries with empty checksums (failed crawls)
                            empty_sha = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
                            if entry.checksum_sha256 == empty_sha:
                                continue
                            
                            # Add to indexes (latest entry wins for duplicates)
                            self.url_index[entry.canonical_url] = entry
                            self.checksum_index[entry.checksum_sha256] = entry
                            valid_entries += 1
                            
                        except Exception as e:
                            logger.warning(f"Invalid entry at {index_file}:{line_num}: {e}")
                            continue  # Skip invalid entries, continue loading
                            
            except Exception as e:
                logger.error(f"Error loading index file {index_file}: {e}")
                continue  # Continue with other files
        
        # Update statistics
        self.stats.index_files_loaded = len(index_files)
        self.stats.index_loaded_entries = valid_entries
        self.stats.cache_state = "warm" if valid_entries > 0 else "cold"
        
        logger.info(f"Index loaded: {valid_entries}/{total_entries} valid entries, "
                   f"cache_state={self.stats.cache_state}")
    
    def lookup_by_url(self, url: str) -> Optional[IndexEntry]:
        """Lookup content by canonical URL."""
        if not self.enabled:
            return None
        
        if self.should_force_recrawl():
            return None
        
        canonical_url = canonicalize_url(url)
        entry = self.url_index.get(canonical_url)
        
        if entry:
            self.stats.index_hits += 1
            logger.debug(f"Index hit for URL: {url} -> {canonical_url}")
        
        return entry
    
    def lookup_by_checksum(self, checksum: str) -> Optional[IndexEntry]:
        """Lookup content by checksum."""
        if not self.enabled:
            return None
        
        if self.should_force_recrawl():
            return None
        
        entry = self.checksum_index.get(checksum)
        
        if entry:
            self.stats.index_hits += 1
            logger.debug(f"Index hit for checksum: {checksum[:8]}...")
        
        return entry
    
    def add_entry(self, url: str, checksum_sha256: str, content_relpath: str, 
                  run_id: str, crawl_method: str, **kwargs) -> None:
        """Add new entry to delta (will be persisted at the end)."""
        if not self.enabled:
            return
        
        canonical_url = canonicalize_url(url)
        fetched_at = kwargs.get('fetched_at', now_utc_iso())
        
        entry = IndexEntry(
            canonical_url=canonical_url,
            checksum_sha256=checksum_sha256,
            content_relpath=content_relpath,
            run_id=run_id,
            fetched_at=fetched_at,
            crawl_method=crawl_method,
            source_jsonl_relpath=kwargs.get('source_jsonl_relpath'),
            text_length=kwargs.get('text_length'),
            status=kwargs.get('status', 'success'),
            schema_version=kwargs.get('schema_version', 'v1'),
            canonicalizer_version=kwargs.get('canonicalizer_version')
        )
        
        self.delta_entries.append(entry)
        logger.debug(f"Added entry to delta: {canonical_url}")
    
    @contextmanager
    def _file_lock(self, lock_path: Path, timeout: int = 10):
        """File-based lock for safe concurrent access."""
        lock_acquired = False
        lock_file = None
        
        try:
            # Create lock file
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            lock_file = lock_path.open('w')
            
            # Try to acquire lock with timeout
            start_time = time.time()
            while time.time() - start_time < timeout:
                try:
                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    lock_acquired = True
                    break
                except OSError:
                    time.sleep(0.1)  # Wait 100ms between attempts
            
            if not lock_acquired:
                raise TimeoutError(f"Could not acquire lock {lock_path} within {timeout}s")
            
            yield
            
        finally:
            if lock_file:
                if lock_acquired:
                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
                lock_file.close()
                
                # Clean up lock file
                try:
                    lock_path.unlink(missing_ok=True)
                except OSError:
                    pass  # Ignore cleanup errors
    
    def flush_delta(self, run_dir: Path) -> bool:
        """Flush delta entries to persistent index."""
        if not self.enabled or not self.delta_entries:
            logger.debug("No delta entries to flush or index disabled")
            return True
        
        logger.info(f"Flushing {len(self.delta_entries)} delta entries to index")
        
        # Write per-run delta file first
        delta_file = run_dir / "index.delta.jsonl"
        try:
            with delta_file.open('w', encoding='utf-8') as f:
                for entry in self.delta_entries:
                    f.write(json.dumps(entry._asdict(), ensure_ascii=False) + "\n")
            logger.debug(f"Delta file written: {delta_file}")
        except Exception as e:
            logger.error(f"Error writing delta file {delta_file}: {e}")
            return False
        
        # Append to global index under lock
        lock_path = self.index_dir / ".lock"
        
        try:
            with self._file_lock(lock_path):
                # Handle monthly rotation
                target_file = self.index_file_path
                if self.rotate_monthly:
                    now = datetime.now(timezone.utc)
                    month_suffix = now.strftime("%Y%m")
                    rotated_file = self.index_dir / f"step2_url_index-{month_suffix}.jsonl"
                    
                    # Use rotated file if current month file would be huge
                    # For simplicity, always use the rotated file in rotation mode
                    target_file = rotated_file
                
                # Append delta entries
                with target_file.open('a', encoding='utf-8') as f:
                    for entry in self.delta_entries:
                        f.write(json.dumps(entry._asdict(), ensure_ascii=False) + "\n")
                    f.flush()
                    os.fsync(f.fileno())  # Force write to disk
                
                logger.info(f"Successfully flushed {len(self.delta_entries)} entries to {target_file}")
                return True
                
        except TimeoutError:
            logger.error(f"Could not acquire index lock within timeout - skipping flush")
            return False
        except Exception as e:
            logger.error(f"Error flushing delta to index: {e}")
            return False
    
    def record_file_scan_hit(self):
        """Record a hit from file scan fallback."""
        self.stats.file_scan_hits += 1
    
    def record_fetch(self):
        """Record a new fetch operation."""
        self.stats.fetches += 1
    
    def get_stats(self) -> Dict:
        """Get index statistics for metadata."""
        return self.stats.to_dict()
    
    def should_force_recrawl(self) -> bool:
        """Check if FORCE_RECRAWL is enabled."""
        return os.getenv("FORCE_RECRAWL", "0") == "1"