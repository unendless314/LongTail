"""
Unit tests for database operations
Tests Database class methods with in-memory SQLite
"""

import pytest
from datetime import datetime, timedelta
from lib.db import Database


@pytest.fixture
def db():
    """Create in-memory database for testing"""
    database = Database(':memory:')
    # Initialize schema directly using the persistent connection
    database._conn.executescript("""
        PRAGMA foreign_keys = ON;
        PRAGMA journal_mode = WAL;
        PRAGMA synchronous = NORMAL;
        PRAGMA cache_size = -20000;
        PRAGMA temp_store = memory;

        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel TEXT NOT NULL,
            message_id INTEGER NOT NULL,
            date TIMESTAMP NOT NULL,
            text TEXT,
            urls TEXT,
            views INTEGER DEFAULT 0,
            collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            content_hash TEXT,
            relevancy TEXT CHECK(relevancy IN ('high','medium','low','uncertain') OR relevancy IS NULL),
            job_category TEXT,
            location TEXT,
            salary TEXT,
            UNIQUE(channel, message_id)
        );

        CREATE INDEX IF NOT EXISTS idx_messages_channel ON messages(channel);
        CREATE INDEX IF NOT EXISTS idx_messages_date ON messages(date DESC);
        CREATE INDEX IF NOT EXISTS idx_messages_collected ON messages(collected_at DESC);
        CREATE INDEX IF NOT EXISTS idx_messages_relevancy ON messages(relevancy) WHERE relevancy IS NOT NULL;
        CREATE INDEX IF NOT EXISTS idx_messages_content_hash ON messages(content_hash) WHERE content_hash IS NOT NULL;
    """)
    database._conn.commit()
    return database


def test_insert_message(db):
    """Test basic message insertion"""
    data = {
        'channel': '@test_channel',
        'message_id': 123,
        'date': datetime.now().isoformat(),
        'text': 'Test job posting',
        'urls': '["https://example.com"]',
        'views': 100
    }

    row_id = db.insert_message(data)
    assert row_id is not None
    assert row_id > 0

    # Verify message was inserted
    msg = db.get_message_by_id(row_id)
    assert msg is not None
    assert msg['channel'] == '@test_channel'
    assert msg['message_id'] == 123
    assert msg['text'] == 'Test job posting'


def test_unique_constraint(db):
    """Test UNIQUE(channel, message_id) prevents duplicates"""
    data = {
        'channel': '@test_channel',
        'message_id': 123,
        'date': datetime.now().isoformat(),
        'text': 'First version',
        'urls': None,
        'views': 50
    }

    # Insert first time should succeed
    row_id1 = db.insert_message_with_retry(data)
    assert row_id1 is not None

    # Insert same channel + message_id should return None (duplicate)
    data['text'] = 'Second version'
    row_id2 = db.insert_message_with_retry(data)
    assert row_id2 is None

    # Verify only one message exists
    count = db.count_messages(channel='@test_channel')
    assert count == 1


def test_query_by_date_range(db):
    """Test date range filtering (critical for Web UI)"""
    now = datetime.now()

    # Insert old message (60 days ago)
    old_data = {
        'channel': '@test',
        'message_id': 1,
        'date': (now - timedelta(days=60)).isoformat(),
        'text': 'Old job posting',
        'urls': None,
        'views': 10
    }
    db.insert_message(old_data)

    # Insert recent message (10 days ago)
    recent_data = {
        'channel': '@test',
        'message_id': 2,
        'date': (now - timedelta(days=10)).isoformat(),
        'text': 'Recent job posting',
        'urls': None,
        'views': 50
    }
    db.insert_message(recent_data)

    # Query last 30 days should return only recent message
    recent_messages = db.query_messages(days=30)
    assert len(recent_messages) == 1
    assert recent_messages[0]['text'] == 'Recent job posting'

    # Query all messages should return both
    all_messages = db.query_messages(days=None)
    assert len(all_messages) == 2


def test_query_by_channel(db):
    """Test channel filtering"""
    # Insert messages from different channels
    db.insert_message({
        'channel': '@channel1',
        'message_id': 1,
        'date': datetime.now().isoformat(),
        'text': 'Message from channel 1',
        'urls': None,
        'views': 10
    })

    db.insert_message({
        'channel': '@channel2',
        'message_id': 1,
        'date': datetime.now().isoformat(),
        'text': 'Message from channel 2',
        'urls': None,
        'views': 20
    })

    # Query by channel
    ch1_messages = db.query_messages(channel='@channel1')
    assert len(ch1_messages) == 1
    assert ch1_messages[0]['channel'] == '@channel1'


def test_query_with_keywords(db):
    """Test keyword search functionality"""
    # Insert messages with different content
    db.insert_message({
        'channel': '@test',
        'message_id': 1,
        'date': datetime.now().isoformat(),
        'text': 'Looking for Frontend Developer in Taipei',
        'urls': None,
        'views': 10
    })

    db.insert_message({
        'channel': '@test',
        'message_id': 2,
        'date': datetime.now().isoformat(),
        'text': 'Backend Engineer position available',
        'urls': None,
        'views': 20
    })

    db.insert_message({
        'channel': '@test',
        'message_id': 3,
        'date': datetime.now().isoformat(),
        'text': 'Frontend and Backend Full Stack role',
        'urls': None,
        'views': 30
    })

    # Search for "Frontend"
    frontend_messages = db.query_messages(keywords=['Frontend'])
    assert len(frontend_messages) == 2

    # Search for "Backend" OR "Engineer"
    backend_messages = db.query_messages(keywords=['Backend', 'Engineer'])
    assert len(backend_messages) == 2


def test_count_messages(db):
    """Test message counting"""
    # Insert test messages
    for i in range(5):
        db.insert_message({
            'channel': '@test',
            'message_id': i,
            'date': datetime.now().isoformat(),
            'text': f'Message {i}',
            'urls': None,
            'views': 10
        })

    # Count all messages
    total = db.count_messages()
    assert total == 5

    # Count by channel
    count = db.count_messages(channel='@test')
    assert count == 5


def test_get_all_channels(db):
    """Test getting unique channel list"""
    # Insert messages from multiple channels
    for channel in ['@channel1', '@channel2', '@channel3']:
        db.insert_message({
            'channel': channel,
            'message_id': 1,
            'date': datetime.now().isoformat(),
            'text': 'Test',
            'urls': None,
            'views': 10
        })

    channels = db.get_all_channels()
    assert len(channels) == 3
    assert '@channel1' in channels
    assert '@channel2' in channels
    assert '@channel3' in channels


def test_pagination(db):
    """Test query pagination"""
    # Insert 25 messages
    for i in range(25):
        db.insert_message({
            'channel': '@test',
            'message_id': i,
            'date': datetime.now().isoformat(),
            'text': f'Message {i}',
            'urls': None,
            'views': 10
        })

    # Get first page (20 messages)
    page1 = db.query_messages(limit=20, offset=0)
    assert len(page1) == 20

    # Get second page (5 messages)
    page2 = db.query_messages(limit=20, offset=20)
    assert len(page2) == 5
