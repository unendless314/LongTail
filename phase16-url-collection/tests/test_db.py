"""
Unit tests for database operations in Phase 16 URL Collection Module

Tests:
- SQLite database initialization and schema
- CRUD operations for categories, sources, and URLs
- Data integrity and constraint validation
- Batch operations and deduplication
- Health tracking and source management
"""

import pytest
import tempfile
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from lib.db import DatabaseManager
from lib.models import Category, Source, URL, RSSEntry, FetchResult, LLMResult, LLMConfidence


class TestDatabaseManager:
    """Test suite for database manager functionality."""

    @pytest.fixture
    async def db_manager(self):
        """Fixture providing temporary database manager."""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name

        # Initialize with schema
        conn = sqlite3.connect(db_path)
        with open(Path(__file__).parent.parent / 'scripts' / 'schema.sql', 'r', encoding='utf-8') as f:
            conn.executescript(f.read())
        conn.close()

        db = DatabaseManager(db_path)
        yield db
        await db.close()

        # Cleanup
        Path(db_path).unlink(missing_ok=True)

    @pytest.fixture
    async def populated_db(self, db_manager):
        """Fixture providing database with test data."""
        # Insert test categories
        await db_manager._execute_write(
            "INSERT INTO categories (id, name, enabled) VALUES (?, ?, ?)",
            (1, "Test Category 1", True)
        )
        await db_manager._execute_write(
            "INSERT INTO categories (id, name, enabled) VALUES (?, ?, ?)",
            (2, "Test Category 2", False)
        )

        # Insert test sources
        await db_manager._execute_write(
            """INSERT INTO sources (id, title, xml_url, html_url, category_id, enabled)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (1, "Test Source 1", "https://example.com/feed1.xml", "https://example.com", 1, True)
        )
        await db_manager._execute_write(
            """INSERT INTO sources (id, title, xml_url, html_url, category_id, enabled)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (2, "Test Source 2", "https://example.com/feed2.xml", "https://example.com", 1, False)
        )

        return db_manager

    @pytest.mark.asyncio
    async def test_health_check(self, db_manager):
        """Test database health check."""
        health = await db_manager.health_check()
        assert health is True

    @pytest.mark.asyncio
    async def test_get_database_info(self, db_manager):
        """Test database info retrieval."""
        info = await db_manager.get_database_info()

        assert 'version' in info
        assert 'tables' in info
        assert 'total_urls' in info
        assert 'total_sources' in info

        # Check expected tables exist
        expected_tables = ['categories', 'sources', 'urls']
        for table in expected_tables:
            assert table in info['tables']

    @pytest.mark.asyncio
    async def test_category_operations(self, populated_db):
        """Test category CRUD operations."""
        db = populated_db

        # Test get enabled categories
        categories = await db.get_enabled_categories()
        assert len(categories) == 1
        assert categories[0].id == 1
        assert categories[0].name == "Test Category 1"
        assert categories[0].enabled is True

        # Test get category by ID
        category = await db.get_category_by_id(1)
        assert category is not None
        assert category.name == "Test Category 1"

        # Test non-existent category
        category = await db.get_category_by_id(999)
        assert category is None

    @pytest.mark.asyncio
    async def test_source_operations(self, populated_db):
        """Test source CRUD operations."""
        db = populated_db

        # Test get enabled sources by category
        sources = await db.get_enabled_sources_by_category(1)
        assert len(sources) == 1
        assert sources[0].id == 1
        assert sources[0].title == "Test Source 1"
        assert sources[0].enabled is True

        # Test get source by ID
        source = await db.get_source_by_id(1)
        assert source is not None
        assert source.title == "Test Source 1"
        assert source.xml_url == "https://example.com/feed1.xml"

        # Test non-existent source
        source = await db.get_source_by_id(999)
        assert source is None

    @pytest.mark.asyncio
    async def test_get_all_sources(self, populated_db):
        """Test get all sources (regardless of enabled status)."""
        db = populated_db

        sources = await db.get_all_sources()
        assert len(sources) == 2  # Should include both enabled and disabled

        source_ids = {s.id for s in sources}
        assert source_ids == {1, 2}

    @pytest.mark.asyncio
    async def test_update_source_fetch_metadata(self, populated_db):
        """Test updating source fetch metadata."""
        db = populated_db

        # Test successful update
        await db.update_source_fetch_metadata(
            source_id=1,
            etag='"test-etag"',
            last_modified="Mon, 01 Jan 2024 00:00:00 GMT",
            success=True
        )

        source = await db.get_source_by_id(1)
        assert source.etag == '"test-etag"'
        assert source.last_modified == "Mon, 01 Jan 2024 00:00:00 GMT"
        assert source.error_count == 0

        # Test failure update
        await db.update_source_fetch_metadata(
            source_id=1,
            success=False,
            error_message="Test error"
        )

        source = await db.get_source_by_id(1)
        assert source.error_count == 1

    @pytest.mark.asyncio
    async def test_update_source_health(self, populated_db):
        """Test source health tracking update."""
        db = populated_db

        now = datetime.now()
        await db.update_source_health(
            source_id=1,
            error_count=5,
            last_success_at=now,
            last_error_at=None
        )

        source = await db.get_source_by_id(1)
        assert source.error_count == 5
        assert source.last_success_at is not None

    @pytest.mark.asyncio
    async def test_disable_failing_sources(self, populated_db):
        """Test automatic disabling of failing sources."""
        db = populated_db

        # Set high error count
        await db._execute_write(
            "UPDATE sources SET error_count = ? WHERE id = ?",
            (15, 1)
        )

        # Disable failing sources
        disabled_count = await db.disable_failing_sources(error_threshold=10)
        assert disabled_count == 1

        # Verify source was disabled
        source = await db.get_source_by_id(1)
        assert source.enabled is False

    @pytest.mark.asyncio
    async def test_url_operations(self, populated_db):
        """Test URL CRUD operations."""
        db = populated_db

        # Create test URLs
        test_urls = [
            URL(
                source_id=1,
                title="Test Article 1",
                url="https://example.com/article1",
                summary="Summary 1",
                author="Author 1",
                published=datetime.now()
            ),
            URL(
                source_id=1,
                title="Test Article 2",
                url="https://example.com/article2",
                summary="Summary 2",
                author="Author 2",
                published=datetime.now()
            )
        ]

        # Test batch insert
        inserted, skipped = await db.batch_insert_urls(test_urls)
        assert inserted == 2
        assert skipped == 0

        # Test duplicate handling
        inserted2, skipped2 = await db.batch_insert_urls(test_urls)
        assert inserted2 == 0
        assert skipped2 == 2

        # Test get URLs by source
        urls = await db.get_urls_by_source(1)
        assert len(urls) == 2

    @pytest.mark.asyncio
    async def test_process_fetch_result(self, populated_db):
        """Test processing fetch results."""
        db = populated_db

        # Create test source
        source = Source(
            id=1,
            title="Test Source 1",
            xml_url="https://example.com/feed1.xml",
            category_id=1
        )

        # Create test entries
        entries = [
            RSSEntry(
                title="Article 1",
                link="https://example.com/article1",
                summary="Summary 1",
                author="Author 1",
                published=datetime.now()
            ),
            RSSEntry(
                title="Article 2",
                link="https://example.com/article2",
                summary="Summary 2",
                author="Author 2",
                published=datetime.now()
            )
        ]

        # Create fetch result
        fetch_result = FetchResult(
            source=source,
            success=True,
            status_code=200,
            entries=entries,
            etag='"new-etag"',
            last_modified="Mon, 01 Jan 2024 12:00:00 GMT"
        )

        # Process the result
        inserted, skipped = await db.process_fetch_result(fetch_result)
        assert inserted == 2
        assert skipped == 0

        # Verify source metadata was updated
        updated_source = await db.get_source_by_id(1)
        assert updated_source.etag == '"new-etag"'

    @pytest.mark.asyncio
    async def test_llm_evaluation_operations(self, populated_db):
        """Test LLM evaluation operations."""
        db = populated_db

        # Insert test URL
        test_url = URL(
            source_id=1,
            title="Test Article",
            url="https://example.com/test-article",
            summary="Test summary"
        )
        await db.batch_insert_urls([test_url])

        # Get the inserted URL ID
        urls = await db.get_urls_by_source(1)
        url_id = urls[0].id

        # Test update URL evaluation
        await db.update_url_evaluation(
            url_id=url_id,
            result=LLMResult.RELEVANT,
            confidence=LLMConfidence.HIGH
        )

        # Verify evaluation was saved
        updated_urls = await db.get_urls_by_source(1)
        assert updated_urls[0].result == LLMResult.RELEVANT
        assert updated_urls[0].confidence == LLMConfidence.HIGH

        # Test get unevaluated URLs
        unevaluated = await db.get_unevaluated_urls()
        assert len(unevaluated) == 0  # Should be empty since we evaluated it

    @pytest.mark.asyncio
    async def test_batch_url_evaluation_update(self, populated_db):
        """Test batch URL evaluation updates."""
        db = populated_db

        # Insert multiple test URLs
        test_urls = [
            URL(source_id=1, title=f"Article {i}", url=f"https://example.com/article{i}", summary=f"Summary {i}")
            for i in range(1, 4)
        ]
        await db.batch_insert_urls(test_urls)

        # Get the inserted URLs
        urls = await db.get_urls_by_source(1)
        url_ids = [url.id for url in urls]

        # Test batch evaluation update
        evaluations = [
            (url_ids[0], LLMResult.RELEVANT, LLMConfidence.HIGH),
            (url_ids[1], LLMResult.IRRELEVANT, LLMConfidence.MEDIUM),
            (url_ids[2], LLMResult.UNCERTAIN, LLMConfidence.LOW)
        ]

        updated_count = await db.batch_update_url_evaluations(evaluations)
        assert updated_count == 3

    @pytest.mark.asyncio
    async def test_collection_stats(self, populated_db):
        """Test collection statistics."""
        db = populated_db

        # Insert some test data
        test_urls = [
            URL(source_id=1, title=f"Article {i}", url=f"https://example.com/article{i}", summary=f"Summary {i}")
            for i in range(1, 6)
        ]
        await db.batch_insert_urls(test_urls)

        stats = await db.get_collection_stats()

        assert 'total_categories' in stats
        assert 'total_sources' in stats
        assert 'total_urls' in stats
        assert 'enabled_sources' in stats
        assert 'recent_urls' in stats

        assert stats['total_urls'] == 5
        assert stats['enabled_sources'] >= 1

    @pytest.mark.asyncio
    async def test_source_health_summary(self, populated_db):
        """Test source health summary."""
        db = populated_db

        # Insert some URLs for the source
        test_urls = [
            URL(source_id=1, title=f"Article {i}", url=f"https://example.com/article{i}", summary=f"Summary {i}")
            for i in range(1, 3)
        ]
        await db.batch_insert_urls(test_urls)

        health_summary = await db.get_source_health_summary()

        assert len(health_summary) >= 1
        source_health = health_summary[0]

        assert 'source_id' in source_health
        assert 'title' in source_health
        assert 'category_name' in source_health
        assert 'health_status' in source_health
        assert 'url_count' in source_health

    @pytest.mark.asyncio
    async def test_cleanup_old_urls(self, populated_db):
        """Test cleanup of old URLs."""
        db = populated_db

        # Insert URLs with old timestamps
        old_date = datetime.now() - timedelta(days=100)
        old_url = URL(
            source_id=1,
            title="Old Article",
            url="https://example.com/old-article",
            summary="Old summary",
            collected_at=old_date
        )

        # Manually insert with old timestamp
        await db._execute_write(
            """INSERT INTO urls (source_id, title, url, summary, collected_at)
               VALUES (?, ?, ?, ?, ?)""",
            (old_url.source_id, old_url.title, old_url.url, old_url.summary, old_date.isoformat())
        )

        # Test cleanup
        deleted_count = await db.cleanup_old_urls(days_old=90)
        assert deleted_count == 1

    @pytest.mark.asyncio
    async def test_foreign_key_constraints(self, db_manager):
        """Test foreign key constraint enforcement."""
        db = db_manager

        # Try to insert source with non-existent category
        with pytest.raises(Exception):  # Should raise integrity error
            await db._execute_write(
                """INSERT INTO sources (id, title, xml_url, category_id, enabled)
                   VALUES (?, ?, ?, ?, ?)""",
                (1, "Test Source", "https://example.com/feed.xml", 999, True)
            )

    @pytest.mark.asyncio
    async def test_unique_constraints(self, populated_db):
        """Test unique constraint enforcement."""
        db = populated_db

        # Try to insert duplicate URL
        test_url = URL(
            source_id=1,
            title="Test Article",
            url="https://example.com/duplicate",
            summary="Test summary"
        )

        # First insertion should succeed
        inserted1, skipped1 = await db.batch_insert_urls([test_url])
        assert inserted1 == 1
        assert skipped1 == 0

        # Second insertion should be skipped due to duplicate URL
        inserted2, skipped2 = await db.batch_insert_urls([test_url])
        assert inserted2 == 0
        assert skipped2 == 1

    @pytest.mark.asyncio
    async def test_transaction_handling(self, populated_db):
        """Test transaction handling and rollback."""
        db = populated_db

        # This test verifies that batch operations are atomic
        invalid_urls = [
            URL(source_id=1, title="Valid", url="https://example.com/valid", summary="Valid"),
            URL(source_id=999, title="Invalid", url="https://example.com/invalid", summary="Invalid")  # Invalid source_id
        ]

        # This should fail due to foreign key constraint
        try:
            await db.batch_insert_urls(invalid_urls)
        except Exception:
            pass  # Expected to fail

        # Verify no URLs were inserted (atomic operation)
        urls = await db.get_urls_by_source(1)
        assert len(urls) == 0

    @pytest.mark.asyncio
    async def test_large_batch_operations(self, populated_db):
        """Test large batch operations performance."""
        db = populated_db

        # Create large batch of URLs
        large_batch = [
            URL(
                source_id=1,
                title=f"Article {i}",
                url=f"https://example.com/article{i}",
                summary=f"Summary {i}"
            )
            for i in range(1000)
        ]

        # Test batch insert performance
        inserted, skipped = await db.batch_insert_urls(large_batch, chunk_size=100)
        assert inserted == 1000
        assert skipped == 0

        # Verify all URLs were inserted
        urls = await db.get_urls_by_source(1)
        assert len(urls) == 1000


if __name__ == "__main__":
    pytest.main([__file__, "-v"])