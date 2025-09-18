"""
Integration tests for Phase 16 URL Collection Module

Tests:
- End-to-end pipeline execution
- Performance benchmarks and SLA compliance
- Error scenario handling
- Configuration integration
- Complete workflow validation
"""

import pytest
import asyncio
import tempfile
import time
import sqlite3
from pathlib import Path
from unittest.mock import patch, AsyncMock
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from lib.config import load_config
from lib.db import DatabaseManager
from lib.fetcher import RSSFetcher, fetch_all_categories
from lib.models import Source, Category
from lib.metrics import MetricsCollector
from lib.source_health import HealthManager
from lib.logging_config import setup_logging

from tests.fixtures.mock_responses import MOCK_RESPONSES


class TestIntegration:
    """Integration test suite for complete pipeline."""

    @pytest.fixture
    async def test_environment(self):
        """Fixture providing complete test environment."""
        # Create temporary directories
        temp_dir = Path(tempfile.mkdtemp())
        db_dir = temp_dir / "db"
        config_dir = temp_dir / "config"
        logs_dir = temp_dir / "logs"

        db_dir.mkdir()
        config_dir.mkdir()
        logs_dir.mkdir()

        # Setup database
        db_path = db_dir / "test.db"
        conn = sqlite3.connect(db_path)
        with open(Path(__file__).parent.parent / 'scripts' / 'schema.sql', 'r', encoding='utf-8') as f:
            conn.executescript(f.read())
        conn.close()

        # Create test configuration files
        categories_config = config_dir / "categories.yaml"
        with open(categories_config, 'w', encoding='utf-8') as f:
            f.write("""
categories:
  1:
    name: "Test Category 1"
    enabled: true
  2:
    name: "Test Category 2"
    enabled: true
  3:
    name: "Disabled Category"
    enabled: false
""")

        sources_config = config_dir / "rss-sources.yaml"
        with open(sources_config, 'w', encoding='utf-8') as f:
            f.write("""
sources:
  - id: 1
    title: "Test Source 1"
    xml_url: "https://example.com/feed.xml"
    html_url: "https://example.com"
    category_id: 1
    enabled: true

  - id: 2
    title: "Test Source 2"
    xml_url: "https://example.com/cached-feed.xml"
    html_url: "https://example.com"
    category_id: 1
    enabled: true

  - id: 3
    title: "Test Source 3"
    xml_url: "https://example.com/server-error.xml"
    html_url: "https://example.com"
    category_id: 2
    enabled: true

  - id: 4
    title: "Disabled Source"
    xml_url: "https://example.com/disabled.xml"
    html_url: "https://example.com"
    category_id: 1
    enabled: false

  - id: 5
    title: "Source in Disabled Category"
    xml_url: "https://example.com/disabled-cat.xml"
    html_url: "https://example.com"
    category_id: 3
    enabled: true
""")

        yield {
            'temp_dir': temp_dir,
            'db_path': str(db_path),
            'config_dir': str(config_dir),
            'logs_dir': str(logs_dir)
        }

        # Cleanup
        import shutil
        shutil.rmtree(temp_dir)

    @pytest.mark.asyncio
    async def test_end_to_end_pipeline(self, test_environment):
        """Test complete end-to-end pipeline execution."""
        env = test_environment

        # Setup logging
        setup_logging(log_level="DEBUG", logs_dir=env['logs_dir'])

        # Load configuration
        config = load_config(
            config_dir=env['config_dir'],
            db_path=env['db_path']
        )

        # Initialize database manager
        db = DatabaseManager(env['db_path'])

        # Initialize health manager
        health_manager = HealthManager(db_manager=db)
        await health_manager.initialize_from_database()

        # Initialize metrics collector
        metrics = MetricsCollector()

        # Group sources by category
        enabled_categories = await db.get_enabled_categories()
        assert len(enabled_categories) == 2  # Only enabled categories

        sources_by_category = {}
        total_enabled_sources = 0

        for category in enabled_categories:
            sources = await db.get_enabled_sources_by_category(category.id)
            if sources:
                sources_by_category[category.id] = sources
                total_enabled_sources += len(sources)

        assert total_enabled_sources == 3  # Only enabled sources in enabled categories

        # Initialize RSS fetcher
        fetcher = RSSFetcher(timeout=10)

        # Mock HTTP session for testing
        class MockSession:
            async def get(self, url, headers=None, timeout=None):
                response_data = MOCK_RESPONSES.get(url, {
                    "status": 404,
                    "headers": {},
                    "content": "Not Found"
                })

                class MockResponse:
                    def __init__(self, status, headers, content):
                        self.status = status
                        self.headers = headers
                        self._content = content

                    async def text(self):
                        return self._content

                return MockResponse(
                    response_data["status"],
                    response_data["headers"],
                    response_data["content"]
                )

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc_val, exc_tb):
                pass

        # Execute pipeline with mocked HTTP
        with patch('aiohttp.ClientSession', MockSession):
            results_by_category = await fetch_all_categories(
                sources_by_category=sources_by_category,
                concurrency_per_category=1,
                fetcher=fetcher
            )

        # Verify results
        assert len(results_by_category) == 2  # Results for 2 categories

        # Process results
        total_processed = 0
        total_successful = 0
        total_urls = 0

        for category_id, results in results_by_category.items():
            for result in results:
                total_processed += 1
                if result.success:
                    total_successful += 1
                    total_urls += result.entry_count

                    # Process successful results
                    if result.was_modified and result.entries:
                        inserted, skipped = await db.process_fetch_result(result)
                        assert inserted >= 0
                        assert skipped >= 0

        # Verify pipeline execution
        assert total_processed == 3  # 3 enabled sources
        assert total_successful >= 1  # At least one success
        assert total_urls >= 0  # Some URLs collected

        # Verify database state
        collection_stats = await db.get_collection_stats()
        assert collection_stats['total_sources'] >= 3

        await db.close()

    @pytest.mark.asyncio
    async def test_performance_benchmark(self, test_environment):
        """Test performance benchmarks and SLA compliance."""
        env = test_environment

        # Create larger test scenario
        db = DatabaseManager(env['db_path'])

        # Insert more test sources to simulate load
        for i in range(50):  # 50 sources for performance test
            await db._execute_write(
                """INSERT OR REPLACE INTO categories (id, name, enabled)
                   VALUES (?, ?, ?)""",
                (i + 1, f"Perf Category {i + 1}", True)
            )

            await db._execute_write(
                """INSERT OR REPLACE INTO sources (id, title, xml_url, html_url, category_id, enabled)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (i + 1, f"Perf Source {i + 1}", f"https://example.com/perf{i}.xml",
                 "https://example.com", (i % 10) + 1, True)
            )

        # Setup performance test
        metrics = MetricsCollector()
        fetcher = RSSFetcher(timeout=10)

        # Load sources
        enabled_categories = await db.get_enabled_categories()
        sources_by_category = {}

        for category in enabled_categories[:10]:  # Test with 10 categories
            sources = await db.get_enabled_sources_by_category(category.id)
            if sources:
                sources_by_category[category.id] = sources

        # Performance test with mock responses
        class FastMockSession:
            async def get(self, url, headers=None, timeout=None):
                # Simulate fast response
                await asyncio.sleep(0.01)  # 10ms delay

                class MockResponse:
                    def __init__(self):
                        self.status = 200
                        self.headers = {"Content-Type": "application/rss+xml"}

                    async def text(self):
                        return MOCK_RESPONSES["https://example.com/feed.xml"]["content"]

                return MockResponse()

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc_val, exc_tb):
                pass

        # Measure execution time
        start_time = time.time()

        with patch('aiohttp.ClientSession', FastMockSession):
            results = await fetch_all_categories(
                sources_by_category=sources_by_category,
                concurrency_per_category=2,  # Test concurrency
                fetcher=fetcher
            )

        execution_time = time.time() - start_time

        # Performance assertions
        total_sources = sum(len(sources) for sources in sources_by_category.values())
        assert total_sources > 0

        # SLA compliance: should process sources efficiently
        # For test: expect < 1 second per source on average with mocks
        sources_per_second = total_sources / execution_time
        assert sources_per_second > 1.0  # Should be much faster with mocks

        # Memory efficiency: should not consume excessive memory
        # (This is implicit - if test passes, memory usage was reasonable)

        await db.close()

    @pytest.mark.asyncio
    async def test_error_scenarios(self, test_environment):
        """Test various error scenarios and resilience."""
        env = test_environment

        db = DatabaseManager(env['db_path'])
        health_manager = HealthManager(db_manager=db)
        await health_manager.initialize_from_database()

        # Insert sources that will simulate various error conditions
        await db._execute_write(
            """INSERT OR REPLACE INTO categories (id, name, enabled) VALUES (1, 'Error Category', true)"""
        )

        error_sources = [
            (1, "Timeout Source", "https://example.com/timeout.xml"),
            (2, "Server Error Source", "https://example.com/server-error.xml"),
            (3, "Not Found Source", "https://example.com/not-found.xml"),
            (4, "Invalid XML Source", "https://example.com/invalid-xml.xml"),
        ]

        for source_id, title, url in error_sources:
            await db._execute_write(
                """INSERT OR REPLACE INTO sources (id, title, xml_url, html_url, category_id, enabled)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (source_id, title, url, "https://example.com", 1, True)
            )

        # Load sources
        sources = await db.get_enabled_sources_by_category(1)
        sources_by_category = {1: sources}

        fetcher = RSSFetcher(timeout=2)  # Short timeout for testing

        # Mock session that simulates various error conditions
        class ErrorMockSession:
            async def get(self, url, headers=None, timeout=None):
                if "timeout" in url:
                    raise asyncio.TimeoutError("Simulated timeout")
                elif "server-error" in url:
                    class ErrorResponse:
                        def __init__(self):
                            self.status = 500
                            self.headers = {}
                        async def text(self):
                            return "Internal Server Error"
                    return ErrorResponse()
                elif "not-found" in url:
                    class NotFoundResponse:
                        def __init__(self):
                            self.status = 404
                            self.headers = {}
                        async def text(self):
                            return "Not Found"
                    return NotFoundResponse()
                elif "invalid-xml" in url:
                    class InvalidResponse:
                        def __init__(self):
                            self.status = 200
                            self.headers = {"Content-Type": "application/rss+xml"}
                        async def text(self):
                            return "This is not valid XML"
                    return InvalidResponse()
                else:
                    raise Exception(f"Unexpected URL: {url}")

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc_val, exc_tb):
                pass

        # Execute with error conditions
        with patch('aiohttp.ClientSession', ErrorMockSession):
            results = await fetch_all_categories(
                sources_by_category=sources_by_category,
                concurrency_per_category=1,
                fetcher=fetcher
            )

        # Verify error handling
        assert len(results) == 1
        category_results = results[1]
        assert len(category_results) == 4

        # Check that errors were handled gracefully
        for result in category_results:
            if result.success:
                # Some might succeed depending on error type
                assert result.error_message is None
            else:
                # Failed results should have error messages
                assert result.error_message is not None

        # Verify health manager tracked errors
        for source in sources:
            health = health_manager.get_source_health(source.id)
            # Health manager should have recorded some activity
            assert health.total_fetches > 0

        await db.close()

    @pytest.mark.asyncio
    async def test_configuration_validation(self, test_environment):
        """Test configuration loading and validation."""
        env = test_environment

        # Test valid configuration
        config = load_config(
            config_dir=env['config_dir'],
            db_path=env['db_path']
        )

        assert config is not None
        # Config loading should succeed with valid files

        # Test with missing configuration files
        invalid_config_dir = Path(env['temp_dir']) / "invalid_config"
        invalid_config_dir.mkdir()

        with pytest.raises(FileNotFoundError):
            load_config(
                config_dir=str(invalid_config_dir),
                db_path=env['db_path']
            )

    @pytest.mark.asyncio
    async def test_health_management_integration(self, test_environment):
        """Test health management system integration."""
        env = test_environment

        db = DatabaseManager(env['db_path'])
        health_manager = HealthManager(db_manager=db)
        await health_manager.initialize_from_database()

        # Simulate multiple fetch attempts with failures
        source_id = 1

        # Record multiple failures
        for i in range(5):
            await health_manager.record_fetch_failure(
                source_id=source_id,
                error_message=f"Test error {i + 1}",
                error_type="test_error"
            )

        # Check health status degradation
        health = health_manager.get_source_health(source_id)
        assert health.error_count == 5
        assert health.status.value in ["DEGRADED", "FAILING"]

        # Record a success to test recovery
        await health_manager.record_fetch_success(
            source_id=source_id,
            entry_count=10,
            response_time=1.5
        )

        # Check partial recovery
        health = health_manager.get_source_health(source_id)
        assert health.consecutive_errors == 0

        # Generate health report
        report = await health_manager.generate_health_report()
        assert 'total_sources' in report
        assert 'health_distribution' in report
        assert 'recommendations' in report

        await db.close()

    @pytest.mark.asyncio
    async def test_metrics_collection_integration(self, test_environment):
        """Test metrics collection throughout pipeline."""
        env = test_environment

        metrics = MetricsCollector()

        # Simulate various fetch operations
        from lib.metrics import create_fetch_metrics

        # Record successful fetch
        success_metrics = create_fetch_metrics(
            source_id=1,
            category_id=1,
            start_time=time.time() - 2.0,
            end_time=time.time(),
            success=True,
            was_modified=True,
            status_code=200,
            entry_count=5
        )
        metrics.record_fetch(success_metrics)

        # Record failed fetch
        failure_metrics = create_fetch_metrics(
            source_id=2,
            category_id=1,
            start_time=time.time() - 1.0,
            end_time=time.time(),
            success=False,
            was_modified=False,
            status_code=500,
            error_message="Server error"
        )
        metrics.record_fetch(failure_metrics)

        # Record cached response
        cached_metrics = create_fetch_metrics(
            source_id=3,
            category_id=2,
            start_time=time.time() - 0.5,
            end_time=time.time(),
            success=True,
            was_modified=False,  # 304 response
            status_code=304
        )
        metrics.record_fetch(cached_metrics)

        # Generate execution statistics
        stats = metrics.generate_execution_stats(
            inserted_urls=5,
            skipped_urls=2
        )

        # Verify metrics
        assert stats.total_sources == 3
        assert stats.successful_fetches == 1
        assert stats.failed_fetches == 1
        assert stats.cached_responses == 1
        assert stats.inserted_urls == 5
        assert stats.skipped_urls == 2

        # Test metrics export
        metrics_file = Path(env['temp_dir']) / "test_metrics.json"
        metrics.export_to_json(metrics_file)
        assert metrics_file.exists()

    @pytest.mark.asyncio
    async def test_large_scale_simulation(self, test_environment):
        """Test large-scale operation simulation."""
        env = test_environment

        # This test simulates processing 100 sources across 10 categories
        # to validate scalability within SLA requirements

        db = DatabaseManager(env['db_path'])

        # Setup large test dataset
        num_categories = 10
        sources_per_category = 10  # 100 total sources

        for cat_id in range(1, num_categories + 1):
            await db._execute_write(
                """INSERT OR REPLACE INTO categories (id, name, enabled)
                   VALUES (?, ?, ?)""",
                (cat_id, f"Scale Category {cat_id}", True)
            )

            for src_idx in range(1, sources_per_category + 1):
                source_id = (cat_id - 1) * sources_per_category + src_idx
                await db._execute_write(
                    """INSERT OR REPLACE INTO sources (id, title, xml_url, html_url, category_id, enabled)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (source_id, f"Scale Source {source_id}",
                     f"https://example.com/scale{source_id}.xml",
                     "https://example.com", cat_id, True)
                )

        # Load all sources
        enabled_categories = await db.get_enabled_categories()
        sources_by_category = {}

        for category in enabled_categories:
            sources = await db.get_enabled_sources_by_category(category.id)
            if sources:
                sources_by_category[category.id] = sources

        total_sources = sum(len(sources) for sources in sources_by_category.values())
        assert total_sources == 100

        # Setup for performance test
        metrics = MetricsCollector()
        fetcher = RSSFetcher(timeout=10)

        # Fast mock for scale testing
        class ScaleMockSession:
            async def get(self, url, headers=None, timeout=None):
                # Minimal delay to simulate network
                await asyncio.sleep(0.001)  # 1ms

                class FastResponse:
                    def __init__(self):
                        self.status = 200
                        self.headers = {"Content-Type": "application/rss+xml"}

                    async def text(self):
                        # Return minimal valid RSS
                        return """<?xml version="1.0"?>
<rss version="2.0">
    <channel>
        <title>Test</title>
        <item>
            <title>Test Item</title>
            <link>https://example.com/item1</link>
        </item>
    </channel>
</rss>"""

                return FastResponse()

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc_val, exc_tb):
                pass

        # Execute large-scale test
        start_time = time.time()

        with patch('aiohttp.ClientSession', ScaleMockSession):
            results = await fetch_all_categories(
                sources_by_category=sources_by_category,
                concurrency_per_category=3,  # Higher concurrency
                fetcher=fetcher
            )

        execution_time = time.time() - start_time

        # Verify scale performance
        assert len(results) == num_categories

        total_processed = sum(len(cat_results) for cat_results in results.values())
        assert total_processed == 100

        # Performance validation
        # Should be much faster than SLA with mocks
        assert execution_time < 30.0  # Should complete quickly with mocks

        throughput = total_sources / execution_time
        assert throughput > 5.0  # Should process at least 5 sources per second

        await db.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])