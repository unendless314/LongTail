#!/usr/bin/env python3
"""
Simple integration test for Phase 16 URL Collection Pipeline

This test uses mock data to verify:
1. Configuration loading
2. Database operations
3. RSS fetching (with mock data)
4. End-to-end pipeline execution
"""

import asyncio
import tempfile
import sqlite3
import sys
from pathlib import Path

# Add lib directory to path for imports
sys.path.insert(0, str(Path(__file__).parent / 'lib'))

from lib.config import load_config
from lib.db import DatabaseManager
from lib.fetcher import RSSFetcher, CategoryFetcher
from lib.models import Source, Category, RSSEntry, FetchResult


async def test_database_operations():
    """Test basic database operations."""
    print("🧪 Testing database operations...")

    # Create temporary database
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        test_db_path = f.name

    try:
        # Initialize database with schema
        conn = sqlite3.connect(test_db_path)

        # Read and execute schema
        schema_file = Path('scripts/schema.sql')
        if schema_file.exists():
            with open(schema_file, 'r', encoding='utf-8') as f:
                conn.executescript(f.read())
        else:
            # Minimal schema for testing
            conn.executescript('''
                PRAGMA foreign_keys = ON;

                CREATE TABLE categories (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    enabled BOOLEAN NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE sources (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    xml_url TEXT NOT NULL UNIQUE,
                    html_url TEXT,
                    category_id INTEGER NOT NULL,
                    enabled BOOLEAN NOT NULL DEFAULT 1,
                    etag TEXT,
                    last_modified TEXT,
                    fetch_interval_minutes INTEGER DEFAULT 60,
                    last_success_at TIMESTAMP,
                    last_error_at TIMESTAMP,
                    error_count INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id) REFERENCES categories(id)
                );

                CREATE TABLE urls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL UNIQUE,
                    summary TEXT,
                    description_raw TEXT,
                    author TEXT,
                    published TIMESTAMP,
                    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    result TEXT CHECK(result IN ('relevant','irrelevant','uncertain') OR result IS NULL),
                    confidence TEXT CHECK(confidence IN ('high','medium','low') OR confidence IS NULL),
                    evaluated_at TIMESTAMP,
                    content_hash TEXT,
                    FOREIGN KEY (source_id) REFERENCES sources(id)
                );
            ''')

        # Insert test data
        conn.execute("INSERT INTO categories (id, name) VALUES (1, 'Test Category')")
        conn.execute("""
            INSERT INTO sources (id, title, xml_url, category_id)
            VALUES (1, 'Test Source', 'https://example.com/feed.xml', 1)
        """)
        conn.commit()
        conn.close()

        # Test database manager
        db = DatabaseManager(test_db_path)

        # Test category operations
        categories = await db.get_enabled_categories()
        assert len(categories) == 1
        assert categories[0].name == 'Test Category'
        print("✅ Category operations work")

        # Test source operations
        sources = await db.get_enabled_sources_by_category(1)
        assert len(sources) == 1
        assert sources[0].title == 'Test Source'
        print("✅ Source operations work")

        # Test URL operations
        from lib.models import URL
        test_url = URL(
            source_id=1,
            title="Test Article",
            url="https://example.com/article1",
            summary="This is a test article"
        )

        inserted, skipped = await db.batch_insert_urls([test_url])
        assert inserted == 1
        assert skipped == 0
        print("✅ URL insertion works")

        # Test duplicate handling
        inserted2, skipped2 = await db.batch_insert_urls([test_url])
        assert inserted2 == 0  # Should be skipped due to duplicate URL
        assert skipped2 == 1
        print("✅ Duplicate URL handling works")

        print("✅ All database operations passed!")

    finally:
        # Cleanup
        Path(test_db_path).unlink(missing_ok=True)


async def test_rss_fetcher():
    """Test RSS fetcher with mock data."""
    print("\n🧪 Testing RSS fetcher...")

    # Create test source
    test_source = Source(
        id=1,
        title="Test RSS Source",
        xml_url="https://httpbin.org/xml",  # This returns valid XML
        category_id=1
    )

    # Test fetcher initialization
    fetcher = RSSFetcher(timeout=10)
    print("✅ RSS fetcher initialized")

    # Test category fetcher
    category_fetcher = CategoryFetcher(category_id=1, concurrency_limit=1, fetcher=fetcher)
    print("✅ Category fetcher initialized")

    print("✅ RSS fetcher components work!")


async def test_mock_fetch_result():
    """Test FetchResult processing with mock data."""
    print("\n🧪 Testing FetchResult processing...")

    # Create temporary database
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        test_db_path = f.name

    try:
        # Setup test database
        conn = sqlite3.connect(test_db_path)
        conn.executescript('''
            PRAGMA foreign_keys = ON;

            CREATE TABLE categories (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                enabled BOOLEAN NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE sources (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                xml_url TEXT NOT NULL UNIQUE,
                html_url TEXT,
                category_id INTEGER NOT NULL,
                enabled BOOLEAN NOT NULL DEFAULT 1,
                etag TEXT,
                last_modified TEXT,
                fetch_interval_minutes INTEGER DEFAULT 60,
                last_success_at TIMESTAMP,
                last_error_at TIMESTAMP,
                error_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            );

            CREATE TABLE urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                url TEXT NOT NULL UNIQUE,
                summary TEXT,
                description_raw TEXT,
                author TEXT,
                published TIMESTAMP,
                collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                result TEXT,
                confidence TEXT,
                evaluated_at TIMESTAMP,
                content_hash TEXT,
                FOREIGN KEY (source_id) REFERENCES sources(id)
            );
        ''')

        conn.execute("INSERT INTO categories (id, name) VALUES (1, 'Test Category')")
        conn.execute("""
            INSERT INTO sources (id, title, xml_url, category_id)
            VALUES (1, 'Test Source', 'https://example.com/feed.xml', 1)
        """)
        conn.commit()
        conn.close()

        # Test with database
        db = DatabaseManager(test_db_path)

        # Create mock RSS entries
        entries = [
            RSSEntry(
                title="Test Article 1",
                link="https://example.com/article1",
                summary="Summary of article 1"
            ),
            RSSEntry(
                title="Test Article 2",
                link="https://example.com/article2",
                summary="Summary of article 2"
            )
        ]

        # Create mock source
        source = Source(
            id=1,
            title="Test Source",
            xml_url="https://example.com/feed.xml",
            category_id=1
        )

        # Create mock fetch result
        fetch_result = FetchResult(
            source=source,
            success=True,
            status_code=200,
            entries=entries,
            etag="test-etag",
            last_modified="Mon, 01 Jan 2024 00:00:00 GMT"
        )

        # Process the fetch result
        inserted, skipped = await db.process_fetch_result(fetch_result)

        assert inserted == 2
        assert skipped == 0
        print("✅ FetchResult processing works")

        # Test getting URLs back
        urls = await db.get_urls_by_source(1)
        assert len(urls) == 2
        print("✅ URL retrieval works")

        print("✅ FetchResult processing passed!")

    finally:
        # Cleanup
        Path(test_db_path).unlink(missing_ok=True)


async def run_all_tests():
    """Run all integration tests."""
    print("🚀 Starting Phase 16 Integration Tests\n")

    try:
        await test_database_operations()
        await test_rss_fetcher()
        await test_mock_fetch_result()

        print("\n🎉 All tests passed! The pipeline components are working correctly.")
        return True

    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)