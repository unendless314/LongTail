"""
ProgressStorage - Progress tracking with SQLite persistence.
Implementation follows architect requirements for Epic 7.
"""

import sqlite3
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Literal
from contextlib import contextmanager

from src.config import Config


# Type alias for status values
StatusType = Literal["pending", "processing", "success", "failed"]
ResumePolicyType = Literal["requeue", "keep"]


class ProgressStorage:
    """
    Progress tracking with SQLite UPSERT and state management.
    
    Schema: progress(article_id PRIMARY KEY, status, started_at, completed_at, 
                    error_message, input_tokens, output_tokens, attempts, run_id, updated_at)
    """
    
    def __init__(self, storage_path: Optional[str] = None, config: Optional[Config] = None):
        """
        Initialize progress storage with SQLite database.
        
        Args:
            storage_path: Database path (None to use config.PROGRESS_DB_PATH)
            config: Configuration instance (None to create new one)
        """
        self.config = config or Config()
        self.storage_path = Path(storage_path or self.config.PROGRESS_DB_PATH)
        self.logger = logging.getLogger('phase9.storage.progress')
        
        # Ensure database directory exists
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self._init_database()
        
        self.logger.debug(f"Progress storage initialized at: {self.storage_path}")
    
    def _init_database(self) -> None:
        """Initialize SQLite database with schema and indexes."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # Create progress table with architect-specified schema
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS progress (
                        article_id INTEGER PRIMARY KEY,
                        status TEXT NOT NULL,
                        started_at TEXT,
                        completed_at TEXT,
                        error_message TEXT,
                        input_tokens INTEGER,
                        output_tokens INTEGER,
                        attempts INTEGER DEFAULT 0,
                        run_id TEXT,
                        updated_at TEXT NOT NULL
                    )
                """)
                
                # Create indexes for performance
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_status ON progress(status)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_updated_at ON progress(updated_at)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_run_id ON progress(run_id)")
                
                conn.commit()
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to initialize progress database: {e}")
            raise
    
    @contextmanager
    def _get_connection(self):
        """Context manager for SQLite connections with proper cleanup."""
        conn = None
        try:
            conn = sqlite3.connect(str(self.storage_path))
            conn.row_factory = sqlite3.Row  # Enable column access by name
            yield conn
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            self.logger.error(f"SQLite error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def save_status(self, 
                   article_id: int,
                   status: StatusType,
                   started_at: Optional[datetime] = None,
                   completed_at: Optional[datetime] = None,
                   error_message: Optional[str] = None,
                   input_tokens: Optional[int] = None,
                   output_tokens: Optional[int] = None,
                   run_id: Optional[str] = None) -> None:
        """
        Save processing status using UPSERT with automatic timestamp management.
        
        Architect requirements:
        - Use UPSERT (INSERT OR REPLACE fallback for older SQLite)
        - Auto-set started_at when status → processing (if empty)
        - Auto-set completed_at when status → success/failed  
        - Increment attempts counter
        
        Args:
            article_id: Article ID
            status: Current processing status
            started_at: Processing start time (auto-set if None for 'processing')
            completed_at: Processing completion time (auto-set if None for 'success'/'failed')
            error_message: Error description for failed status
            input_tokens: LLM input tokens used
            output_tokens: LLM output tokens generated
            run_id: Current execution run ID
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # Get existing record to manage timestamps and attempts
                cursor.execute("SELECT * FROM progress WHERE article_id = ?", (article_id,))
                existing = cursor.fetchone()
                
                # Manage automatic timestamp setting
                if status == "processing" and started_at is None:
                    started_at = datetime.now()
                elif status in ("success", "failed") and completed_at is None:
                    completed_at = datetime.now()
                
                # Preserve existing timestamps if not explicitly provided
                if existing:
                    started_at = started_at or (datetime.fromisoformat(existing['started_at']) if existing['started_at'] else None)
                    completed_at = completed_at or (datetime.fromisoformat(existing['completed_at']) if existing['completed_at'] else None)
                    attempts = existing['attempts'] + 1
                else:
                    attempts = 1
                
                # Convert timestamps to ISO strings for storage
                started_at_str = started_at.isoformat() if started_at else None
                completed_at_str = completed_at.isoformat() if completed_at else None
                updated_at_str = datetime.now().isoformat()
                
                # Try modern UPSERT syntax first, fallback to INSERT OR REPLACE for older SQLite
                try:
                    cursor.execute("""
                        INSERT INTO progress (
                            article_id, status, started_at, completed_at, error_message,
                            input_tokens, output_tokens, attempts, run_id, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(article_id) DO UPDATE SET
                            status = excluded.status,
                            started_at = COALESCE(excluded.started_at, started_at),
                            completed_at = excluded.completed_at,
                            error_message = excluded.error_message,
                            input_tokens = excluded.input_tokens,
                            output_tokens = excluded.output_tokens,
                            attempts = excluded.attempts,
                            run_id = excluded.run_id,
                            updated_at = excluded.updated_at
                    """, (article_id, status, started_at_str, completed_at_str, error_message,
                          input_tokens, output_tokens, attempts, run_id, updated_at_str))
                          
                except sqlite3.OperationalError:
                    # Fallback for older SQLite versions
                    cursor.execute("""
                        INSERT OR REPLACE INTO progress (
                            article_id, status, started_at, completed_at, error_message,
                            input_tokens, output_tokens, attempts, run_id, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (article_id, status, started_at_str, completed_at_str, error_message,
                          input_tokens, output_tokens, attempts, run_id, updated_at_str))
                
                conn.commit()
                
                self.logger.debug(f"Updated progress for article {article_id}: {status}")
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to save progress for article {article_id}: {e}")
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive processing statistics.
        
        Returns:
            Dictionary with totals, success rates, processing times, token usage, etc.
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # Basic counts by status
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_articles,
                        COALESCE(SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END), 0) as success_count,
                        COALESCE(SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END), 0) as failed_count,
                        COALESCE(SUM(CASE WHEN status = 'processing' THEN 1 ELSE 0 END), 0) as processing_count,
                        COALESCE(SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END), 0) as pending_count
                    FROM progress
                """)
                counts = cursor.fetchone()
                
                # Processing time statistics (for completed articles)
                cursor.execute("""
                    SELECT 
                        AVG((julianday(completed_at) - julianday(started_at)) * 86400) as avg_processing_seconds,
                        COUNT(*) as completed_articles
                    FROM progress 
                    WHERE started_at IS NOT NULL AND completed_at IS NOT NULL
                """)
                timing_stats = cursor.fetchone()
                
                # Token usage statistics
                cursor.execute("""
                    SELECT 
                        COALESCE(SUM(input_tokens), 0) as total_input_tokens,
                        COALESCE(SUM(output_tokens), 0) as total_output_tokens,
                        COALESCE(AVG(input_tokens), 0) as avg_input_tokens,
                        COALESCE(AVG(output_tokens), 0) as avg_output_tokens
                    FROM progress 
                    WHERE input_tokens IS NOT NULL OR output_tokens IS NOT NULL
                """)
                token_stats = cursor.fetchone()
                
                # Calculate derived metrics
                total_articles = counts['total_articles']
                success_count = counts['success_count']
                failed_count = counts['failed_count']
                processed_count = success_count + failed_count
                
                success_rate = (success_count / processed_count * 100) if processed_count > 0 else 0.0
                processed_rate = (processed_count / total_articles * 100) if total_articles > 0 else 0.0
                
                # Token cost estimation (simple pricing - can be enhanced later)
                total_input_tokens = token_stats['total_input_tokens'] or 0
                total_output_tokens = token_stats['total_output_tokens'] or 0
                estimated_cost_usd = (total_input_tokens * 0.0001 + total_output_tokens * 0.0002) / 1000  # Rough GPT pricing
                
                return {
                    # Basic counts
                    'total_articles': total_articles,
                    'success_count': success_count,
                    'failed_count': failed_count,
                    'processing_count': counts['processing_count'],
                    'pending_count': counts['pending_count'],
                    'processed_count': processed_count,
                    
                    # Rates and percentages
                    'success_rate': round(success_rate, 2),
                    'processed_rate': round(processed_rate, 2),
                    
                    # Processing time metrics
                    'avg_processing_seconds': round(timing_stats['avg_processing_seconds'] or 0, 2),
                    'completed_articles': timing_stats['completed_articles'],
                    
                    # Token usage metrics
                    'total_input_tokens': total_input_tokens,
                    'total_output_tokens': total_output_tokens,
                    'total_tokens': total_input_tokens + total_output_tokens,
                    'avg_input_tokens': round(token_stats['avg_input_tokens'] or 0, 1),
                    'avg_output_tokens': round(token_stats['avg_output_tokens'] or 0, 1),
                    
                    # Cost estimation
                    'estimated_cost_usd': round(estimated_cost_usd, 4)
                }
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to get progress statistics: {e}")
            return {}
    
    def cleanup_stale_processing(self, resume_policy: ResumePolicyType = "requeue") -> int:
        """
        Handle leftover 'processing' records on startup.
        
        Architect requirement: Avoid stuck processing records on restart.
        
        Args:
            resume_policy: How to handle stale processing records
                - "requeue": Mark as pending for retry
                - "keep": Leave as-is
                
        Returns:
            Number of records cleaned up
        """
        if resume_policy == "keep":
            return 0
            
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # Find stale processing records
                cursor.execute("SELECT COUNT(*) FROM progress WHERE status = 'processing'")
                stale_count = cursor.fetchone()[0]
                
                if stale_count > 0:
                    # Requeue stale processing records
                    cursor.execute("""
                        UPDATE progress 
                        SET status = 'pending', 
                            updated_at = ?
                        WHERE status = 'processing'
                    """, (datetime.now().isoformat(),))
                    
                    conn.commit()
                    
                    self.logger.info(f"Cleaned up {stale_count} stale processing records (requeued as pending)")
                
                return stale_count
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to cleanup stale processing records: {e}")
            return 0
    
    def get_pending_articles(self, limit: Optional[int] = None) -> list[int]:
        """
        Get list of article IDs that are pending processing.
        
        Args:
            limit: Maximum number of IDs to return (None for all)
            
        Returns:
            List of pending article IDs ordered by updated_at
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                query = "SELECT article_id FROM progress WHERE status = 'pending' ORDER BY updated_at"
                if limit:
                    query += f" LIMIT {limit}"
                    
                cursor.execute(query)
                return [row['article_id'] for row in cursor.fetchall()]
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to get pending articles: {e}")
            return []
    
    def get_status(self, article_id: int) -> Optional[Dict[str, Any]]:
        """
        Get current status record for an article.
        
        Args:
            article_id: Article ID to query
            
        Returns:
            Status record dictionary or None if not found
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM progress WHERE article_id = ?", (article_id,))
                row = cursor.fetchone()
                
                if row:
                    return dict(row)
                return None
                
        except sqlite3.Error as e:
            self.logger.error(f"Failed to get status for article {article_id}: {e}")
            return None