"""
Tests for input.sqlite_reader - queries, filters, ordering, empty results
Uses tmp SQLite databases with real data for reliable testing.
"""

import sqlite3
import pytest
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

import sys
from pathlib import Path

# Ensure repository root is on sys.path for `import src.*`
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.input.sqlite_reader import SQLiteReader
from src.models import URLRecord
from src.config import Config


@pytest.fixture
def test_db(tmp_path):
    """Create a temporary SQLite database with test data"""
    db_path = tmp_path / "test.db"
    
    # Create connection and table
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE articles_index (
            id INTEGER PRIMARY KEY,
            title TEXT,
            url TEXT,
            published TIMESTAMP,
            stage1_result TEXT,
            stage1_confidence TEXT
        )
    """)
    
    # Insert test data
    now = datetime.now()
    test_data = [
        (1, "Bitcoin Analysis", "http://example.com/1", now - timedelta(days=1), "relevant", "high"),
        (2, "Ethereum Review", "http://example.com/2", now - timedelta(days=2), "relevant", "medium"), 
        (3, "Stock Market", "http://example.com/3", now - timedelta(days=3), "irrelevant", "low"),
        (4, "DeFi Protocol", "http://example.com/4", now - timedelta(days=4), "relevant", "high"),
        (5, "General News", "http://example.com/5", None, "uncertain", "unknown"),  # NULL published
    ]
    
    conn.executemany(
        "INSERT INTO articles_index VALUES (?, ?, ?, ?, ?, ?)", 
        test_data
    )
    conn.commit()
    conn.close()
    
    return db_path


@pytest.fixture
def test_config():
    """Create test configuration with default filters"""
    return Config(env_dict={
        'DB_PATH': 'test.db',
        'DEFAULT_RESULT_FILTER': 'relevant,uncertain',
        'DEFAULT_CONFIDENCE_FILTER': 'high,medium',
        'DEFAULT_PUBLISHED_FROM': '2020-01-01',
        'DEFAULT_PUBLISHED_TO': '',
        'LOG_LEVEL': 'DEBUG'
    })


class TestSQLiteReader:
    """Test cases for SQLiteReader"""
    
    @pytest.mark.unit
    def test_constructor_dependency_injection(self, test_db, test_config):
        """Test constructor supports db_path and config dependency injection"""
        # Test with explicit db_path
        reader1 = SQLiteReader(db_path=str(test_db))
        assert reader1.db_path == str(test_db)
        assert reader1.config is not None
        
        # Test with config injection
        reader2 = SQLiteReader(config=test_config)
        assert reader2.config == test_config
        assert reader2.db_path == test_config.DB_PATH
        
        # Test with both
        reader3 = SQLiteReader(db_path=str(test_db), config=test_config)
        assert reader3.db_path == str(test_db)
        assert reader3.config == test_config
    
    @pytest.mark.unit
    def test_context_manager(self, test_db, test_config):
        """Test context manager with proper connection setup"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        
        # Connection should be None initially
        assert reader._connection is None
        
        # Context manager should establish connection
        with reader:
            assert reader._connection is not None
            assert reader._connection.row_factory == sqlite3.Row
        
        # Connection should be closed after exit
        assert reader._connection is None
    
    @pytest.mark.unit 
    def test_schema_validation_success(self, test_db, test_config):
        """Test schema validation passes with correct table structure"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        
        # Should not raise exception
        with reader:
            pass
    
    @pytest.mark.unit
    def test_schema_validation_missing_table(self, tmp_path, test_config):
        """Test schema validation fails with missing table"""
        db_path = tmp_path / "empty.db"
        
        # Create empty database
        conn = sqlite3.connect(db_path)
        conn.close()
        
        reader = SQLiteReader(db_path=str(db_path), config=test_config)
        
        with pytest.raises(ValueError, match="Required table 'articles_index' not found"):
            with reader:
                pass
    
    @pytest.mark.unit
    def test_schema_validation_missing_columns(self, tmp_path, test_config):
        """Test schema validation fails with missing columns"""
        db_path = tmp_path / "bad_schema.db"
        
        # Create table with missing columns
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE articles_index (id INTEGER)")
        conn.close()
        
        reader = SQLiteReader(db_path=str(db_path), config=test_config)
        
        with pytest.raises(ValueError, match="Missing required columns"):
            with reader:
                pass
    
    @pytest.mark.unit
    def test_database_not_found(self, test_config):
        """Test error handling when database file doesn't exist"""
        reader = SQLiteReader(db_path="/nonexistent/path.db", config=test_config)
        
        with pytest.raises(ValueError, match="Database not found"):
            with reader:
                pass
    
    @pytest.mark.unit
    def test_query_with_result_filter(self, test_db, test_config):
        """Test query with result filter parameter"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        
        with reader:
            # Query only relevant results
            records = reader.query(result=['relevant'])
            assert len(records) == 3  # IDs 1, 2, 4
            assert all(r.result == 'relevant' for r in records)
            
            # Query irrelevant results  
            records = reader.query(result=['irrelevant'])
            assert len(records) == 1
            assert records[0].result == 'irrelevant'
            
            # Query multiple result types
            records = reader.query(result=['relevant', 'uncertain'])
            assert len(records) == 4  # IDs 1, 2, 4, 5
    
    @pytest.mark.unit
    def test_query_with_confidence_filter(self, test_db, test_config):
        """Test query with confidence filter parameter"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        
        with reader:
            # Query high confidence
            records = reader.query(confidence=['high'])
            assert len(records) == 2  # IDs 1, 4
            assert all(r.confidence == 'high' for r in records)
            
            # Query multiple confidence levels
            records = reader.query(confidence=['high', 'medium'])
            assert len(records) == 3  # IDs 1, 2, 4
    
    @pytest.mark.unit
    def test_query_with_date_range(self, test_db, test_config):
        """Test query with published_from and published_to parameters"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        now = datetime.now()
        
        with reader:
            # Query recent articles (last 2 days)
            records = reader.query(
                published_from=now - timedelta(days=2, hours=1),
                published_to=now
            )
            assert len(records) == 2  # IDs 1, 2
            
            # Query older articles
            records = reader.query(
                published_from=now - timedelta(days=10),
                published_to=now - timedelta(days=3)
            )
            assert len(records) == 2  # IDs 3, 4
    
    @pytest.mark.unit
    def test_query_ordering_by_published_desc(self, test_db, test_config):
        """Test query results are ordered by published date descending with NULL handling"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        
        with reader:
            records = reader.query(result=['relevant', 'irrelevant', 'uncertain'])
            
            # Should be ordered: NULL values last, then published DESC
            # Expected order: 1 (newest), 2, 3, 4 (oldest), 5 (NULL)
            expected_ids = [1, 2, 3, 4, 5]
            actual_ids = [r.id for r in records]
            assert actual_ids == expected_ids
            
            # Verify NULL is last
            assert records[-1].published is None
    
    @pytest.mark.unit
    def test_query_empty_results(self, test_db, test_config):
        """Test query with filters that return no results"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        
        with reader:
            # Query non-existent result type
            records = reader.query(result=['nonexistent'])
            assert records == []
            
            # Query impossible date range
            future = datetime.now() + timedelta(days=365)
            records = reader.query(
                published_from=future,
                published_to=future + timedelta(days=1)
            )
            assert records == []
    
    @pytest.mark.unit
    def test_query_no_filters_validation_error(self, test_db):
        """Test query raises ValidationError when all filter conditions are None/empty"""
        # Use empty config to ensure no default filters
        empty_config = Config(env_dict={
            'DEFAULT_RESULT_FILTER': '',
            'DEFAULT_CONFIDENCE_FILTER': '',
            'DEFAULT_PUBLISHED_FROM': '',
            'DEFAULT_PUBLISHED_TO': ''
        })
        
        reader = SQLiteReader(db_path=str(test_db), config=empty_config)
        
        with reader:
            with pytest.raises(ValueError, match="At least one filter condition must be provided"):
                reader.query()
    
    @pytest.mark.unit
    def test_query_parameter_validation(self, test_db, test_config):
        """Test parameter validation for type checking and constraints"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        
        with reader:
            # Test invalid result type
            with pytest.raises(ValueError, match="result must be a list of strings"):
                reader.query(result="not_a_list")
            
            # Test empty result list
            with pytest.raises(ValueError, match="result list cannot be empty"):
                reader.query(result=[])
            
            # Test invalid confidence type
            with pytest.raises(ValueError, match="confidence must be a list of strings"):
                reader.query(confidence=123)
            
            # Test empty confidence list
            with pytest.raises(ValueError, match="confidence list cannot be empty"):
                reader.query(confidence=[])
            
            # Test invalid date range
            now = datetime.now()
            with pytest.raises(ValueError, match="published_from must be <= published_to"):
                reader.query(
                    published_from=now,
                    published_to=now - timedelta(days=1)
                )
    
    @pytest.mark.parametrize("result_filter,confidence_filter,expected_count", [
        (['relevant'], None, 3),
        (None, ['high'], 2),
        (['relevant'], ['high'], 2),
        (['irrelevant'], ['low'], 1),
        (['relevant', 'uncertain'], ['high', 'unknown'], 3),
    ])
    @pytest.mark.unit
    def test_query_parameter_combinations(self, test_db, test_config, 
                                        result_filter, confidence_filter, expected_count):
        """Test various parameter combinations with parametrized tests"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        
        with reader:
            records = reader.query(result=result_filter, confidence=confidence_filter)
            assert len(records) == expected_count
    
    @pytest.mark.unit
    def test_query_default_config_fallback(self, test_db, test_config):
        """Test query uses config defaults when parameters are None"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        
        with reader:
            # Should use DEFAULT_RESULT_FILTER and DEFAULT_CONFIDENCE_FILTER
            records = reader.query()
            
            # Config has DEFAULT_RESULT_FILTER: 'relevant,uncertain'
            # Config has DEFAULT_CONFIDENCE_FILTER: 'high,medium'
            # Expected: relevant+high (IDs 1,4) + relevant+medium (ID 2) = 3 records
            assert len(records) == 3
            
            # All should match the default filters
            for record in records:
                assert record.result in ['relevant', 'uncertain']
                assert record.confidence in ['high', 'medium']
    
    @pytest.mark.unit
    def test_query_outside_context_manager(self, test_db, test_config):
        """Test query fails when called outside context manager"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        
        with pytest.raises(ValueError, match="Database not connected"):
            reader.query(result=['relevant'])
    
    @pytest.mark.unit
    def test_mapping_row_to_record(self, test_db, test_config):
        """Test correct mapping from DB columns to URLRecord fields"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        
        with reader:
            records = reader.query(result=['relevant'])
            
            # Check first record mapping
            record = records[0]
            assert isinstance(record, URLRecord)
            assert isinstance(record.id, int)
            assert isinstance(record.title, str)
            assert isinstance(record.url, str)
            assert isinstance(record.published, datetime) or record.published is None
            assert isinstance(record.result, str)
            assert isinstance(record.confidence, str)
            
            # Verify field mapping (result <- stage1_result, confidence <- stage1_confidence)
            assert record.result == 'relevant'
            assert record.confidence in ['high', 'medium']
    
    @pytest.mark.unit  
    def test_sql_injection_protection(self, test_db, test_config):
        """Test parameterized queries protect against SQL injection"""
        reader = SQLiteReader(db_path=str(test_db), config=test_config)
        
        with reader:
            # Try SQL injection in result filter
            malicious_input = ["'; DROP TABLE articles_index; --"]
            
            # Should not raise database error - parameters are properly escaped
            records = reader.query(result=malicious_input)
            assert records == []  # No matching records, but table still exists
            
            # Verify table still exists by running a legitimate query
            records = reader.query(result=['relevant'])
            assert len(records) > 0
