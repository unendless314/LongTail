"""
Centralized database connection management for RSS monitoring system.

This module provides consistent database connection handling with:
- Automatic foreign key constraint enforcement
- Connection context management
- Consistent error handling
- Environment-based configuration
"""

import sqlite3
import logging
from contextlib import contextmanager
from typing import Generator, Optional, List, Tuple, Any
import config

logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Centralized database connection management."""
    
    def __init__(self, db_path: Optional[str] = None) -> None:
        """
        Initialize database connection manager.
        
        Args:
            db_path: Path to SQLite database file. Defaults to config.DB_PATH
        """
        self.db_path = db_path or config.DB_PATH
        
    @contextmanager
    def get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        """
        Get database connection with foreign key enforcement enabled.
        
        Yields:
            sqlite3.Connection: Database connection with foreign keys enabled
            
        Example:
            db = DatabaseConnection()
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM sources")
                results = cursor.fetchall()
        """
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute('PRAGMA foreign_keys = ON')
            conn.row_factory = sqlite3.Row  # Enable dict-like access to rows
            logger.debug(f"Database connection established: {self.db_path}")
            yield conn
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            if conn:
                conn.rollback()
            raise
        except Exception as e:
            logger.error(f"Unexpected error in database connection: {e}")
            if conn:
                conn.rollback()
            raise
        finally:
            if conn:
                conn.close()
                logger.debug("Database connection closed")


# Global database instance for convenience
db = DatabaseConnection()


@contextmanager
def get_db_connection(db_path: Optional[str] = None) -> Generator[sqlite3.Connection, None, None]:
    """
    Convenience function to get database connection.
    
    Args:
        db_path: Optional custom database path
        
    Yields:
        sqlite3.Connection: Database connection with foreign keys enabled
        
    Example:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sources")
            results = cursor.fetchall()
    """
    db_instance = DatabaseConnection(db_path)
    with db_instance.get_connection() as conn:
        yield conn


def execute_query(query: str, params: Tuple[Any, ...] = (), db_path: Optional[str] = None) -> List[Any]:
    """
    Execute a SELECT query and return results.
    
    Args:
        query: SQL query string
        params: Query parameters tuple
        db_path: Optional custom database path
        
    Returns:
        list: Query results
        
    Example:
        results = execute_query("SELECT * FROM sources WHERE id = ?", (1,))
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchall()


def execute_update(query: str, params: Tuple[Any, ...] = (), db_path: Optional[str] = None) -> int:
    """
    Execute an INSERT/UPDATE/DELETE query.
    
    Args:
        query: SQL query string
        params: Query parameters tuple
        db_path: Optional custom database path
        
    Returns:
        int: Number of affected rows
        
    Example:
        rows_affected = execute_update("UPDATE sources SET enabled = ? WHERE id = ?", (0, 1))
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        return cursor.rowcount


def execute_many(query: str, params_list: List[Tuple[Any, ...]], db_path: Optional[str] = None) -> int:
    """
    Execute a query with multiple parameter sets.
    
    Args:
        query: SQL query string
        params_list: List of parameter tuples
        db_path: Optional custom database path
        
    Returns:
        int: Number of affected rows
        
    Example:
        params = [(name1, url1), (name2, url2)]
        execute_many("INSERT INTO sources (name, url) VALUES (?, ?)", params)
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.executemany(query, params_list)
        conn.commit()
        return cursor.rowcount


def get_direct_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """
    Get a direct database connection for cases where context manager isn't suitable.
    
    Args:
        db_path: Optional custom database path
        
    Returns:
        sqlite3.Connection: Database connection with foreign keys enabled
        
    Example:
        conn = get_direct_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sources")
            results = cursor.fetchall()
        finally:
            conn.close()
            
    Note: Remember to close the connection when done!
    """
    db_path = db_path or config.DB_PATH
    conn = sqlite3.connect(db_path)
    conn.execute('PRAGMA foreign_keys = ON')
    conn.row_factory = sqlite3.Row  # Enable dict-like access to rows
    logger.debug(f"Direct database connection established: {db_path}")
    return conn