"""
Database operations module for Telegram Channel Monitoring
Handles all SQLite operations with retry logic for concurrent access
"""

import sqlite3
import time
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)


class Database:
    """SQLite database wrapper with retry logic"""

    def __init__(self, db_path: str = 'data/telegram.db'):
        """Initialize database connection

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._conn = None  # Persistent connection for in-memory databases

        # For in-memory databases, keep connection persistent
        if db_path == ':memory:':
            self._conn = sqlite3.connect(db_path, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
        else:
            self._ensure_database_exists()

    def _ensure_database_exists(self):
        """Ensure database file and directory exist"""
        if self.db_path != ':memory:':
            db_file = Path(self.db_path)
            db_file.parent.mkdir(parents=True, exist_ok=True)

    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection with proper settings"""
        if self._conn is not None:
            # Return persistent connection for in-memory databases
            return self._conn

        # Create new connection for file-based databases
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        return conn

    def init_database(self, schema_path: str = 'scripts/schema.sql'):
        """Initialize database from schema file

        Args:
            schema_path: Path to schema.sql file
        """
        schema_file = Path(schema_path)
        if not schema_file.exists():
            raise FileNotFoundError(f"Schema file not found: {schema_path}")

        schema_sql = schema_file.read_text()
        conn = self._get_connection()
        conn.executescript(schema_sql)
        conn.commit()
        # Only close if not persistent connection
        if self._conn is None:
            conn.close()
        logger.info(f"Database initialized from {schema_path}")

    def insert_message(self, data: Dict[str, Any]) -> Optional[int]:
        """Insert a message into database (basic version, raises IntegrityError on duplicates)

        Args:
            data: Message data dict with keys: channel, message_id, date, text, urls, views

        Returns:
            Inserted row ID or None if duplicate

        Raises:
            sqlite3.IntegrityError: If duplicate message (UNIQUE constraint)
            sqlite3.Error: Other database errors
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute("""
                INSERT INTO messages (channel, message_id, date, text, urls, views)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                data['channel'],
                data['message_id'],
                data['date'],
                data.get('text'),
                data.get('urls'),
                data.get('views', 0)
            ))
            conn.commit()
            return cursor.lastrowid
        finally:
            # Only close if not persistent connection
            if self._conn is None:
                conn.close()

    def insert_message_with_retry(self, data: Dict[str, Any], max_retries: int = 3) -> Optional[int]:
        """Insert message with retry logic for database locked errors

        Args:
            data: Message data dict
            max_retries: Maximum retry attempts for database lock errors

        Returns:
            Inserted row ID or None if duplicate/failed
        """
        for attempt in range(max_retries):
            try:
                return self.insert_message(data)

            except sqlite3.IntegrityError as e:
                # Expected: duplicate message (UNIQUE constraint)
                logger.debug(f"Message {data['channel']}:{data['message_id']} already exists, skipping")
                return None

            except sqlite3.OperationalError as e:
                if "locked" in str(e).lower() and attempt < max_retries - 1:
                    wait_time = 0.5 * (attempt + 1)  # Exponential backoff: 0.5s, 1s, 1.5s
                    logger.warning(f"Database locked, retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})")
                    time.sleep(wait_time)
                    continue
                else:
                    logger.error(f"Database error after {attempt + 1} attempts: {e}")
                    raise

            except sqlite3.Error as e:
                logger.error(f"Unexpected database error: {e}", exc_info=True)
                raise

        return None

    def query_messages(
        self,
        channel: Optional[str] = None,
        days: Optional[int] = 30,
        keywords: Optional[List[str]] = None,
        relevancy: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Query messages with filters

        Args:
            channel: Filter by channel username (optional)
            days: Filter by days from now (default 30, None for all)
            keywords: List of keywords to search in text (OR logic)
            relevancy: Filter by relevancy (high/medium/low/uncertain)
            limit: Maximum messages to return
            offset: Offset for pagination

        Returns:
            List of message dicts
        """
        conn = self._get_connection()
        query = "SELECT * FROM messages WHERE 1=1"
        params = []

        # Date range filter
        if days is not None:
            query += " AND date > datetime('now', ? || ' days')"
            params.append(f'-{days}')

        # Channel filter
        if channel:
            query += " AND channel = ?"
            params.append(channel)

        # Keyword search (OR logic)
        if keywords:
            keyword_conditions = ' OR '.join(['text LIKE ?' for _ in keywords])
            query += f' AND ({keyword_conditions})'
            params.extend([f'%{kw}%' for kw in keywords])

        # Relevancy filter (Phase 2.5+)
        if relevancy:
            query += " AND relevancy = ?"
            params.append(relevancy)

        # Order and pagination
        query += " ORDER BY date DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        try:
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            if self._conn is None:
                conn.close()

    def get_all_channels(self) -> List[str]:
        """Get list of all channels in database

        Returns:
            List of channel usernames
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute("SELECT DISTINCT channel FROM messages ORDER BY channel")
            return [row[0] for row in cursor.fetchall()]
        finally:
            if self._conn is None:
                conn.close()

    def count_messages(
        self,
        channel: Optional[str] = None,
        days: Optional[int] = None
    ) -> int:
        """Count messages with optional filters

        Args:
            channel: Filter by channel (optional)
            days: Filter by days from now (optional)

        Returns:
            Message count
        """
        conn = self._get_connection()
        query = "SELECT COUNT(*) FROM messages WHERE 1=1"
        params = []

        if days is not None:
            query += " AND date > datetime('now', ? || ' days')"
            params.append(f'-{days}')

        if channel:
            query += " AND channel = ?"
            params.append(channel)

        try:
            cursor = conn.execute(query, params)
            return cursor.fetchone()[0]
        finally:
            if self._conn is None:
                conn.close()

    def get_message_by_id(self, msg_id: int) -> Optional[Dict[str, Any]]:
        """Get single message by database ID

        Args:
            msg_id: Database row ID

        Returns:
            Message dict or None if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute("SELECT * FROM messages WHERE id = ?", (msg_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            if self._conn is None:
                conn.close()
