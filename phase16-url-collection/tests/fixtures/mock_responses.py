"""
Mock HTTP responses for Phase 16 testing

Provides various HTTP response scenarios for comprehensive testing.
"""

from pathlib import Path

# Get fixtures directory
FIXTURES_DIR = Path(__file__).parent

# Load mock RSS content
with open(FIXTURES_DIR / "mock_rss_response.xml", "r", encoding="utf-8") as f:
    MOCK_RSS_CONTENT = f.read()

# Mock HTTP responses
MOCK_RESPONSES = {
    # Success responses
    "https://example.com/feed.xml": {
        "status": 200,
        "headers": {
            "Content-Type": "application/rss+xml",
            "ETag": '"test-etag-123"',
            "Last-Modified": "Mon, 01 Jan 2024 12:00:00 GMT"
        },
        "content": MOCK_RSS_CONTENT
    },

    # 304 Not Modified
    "https://example.com/cached-feed.xml": {
        "status": 304,
        "headers": {
            "ETag": '"test-etag-123"',
            "Last-Modified": "Mon, 01 Jan 2024 12:00:00 GMT"
        },
        "content": ""
    },

    # Server errors
    "https://example.com/server-error.xml": {
        "status": 500,
        "headers": {"Content-Type": "text/html"},
        "content": "<html><body>Internal Server Error</body></html>"
    },

    # Client errors
    "https://example.com/not-found.xml": {
        "status": 404,
        "headers": {"Content-Type": "text/html"},
        "content": "<html><body>Not Found</body></html>"
    },

    # Timeout simulation
    "https://example.com/timeout.xml": {
        "status": "timeout",
        "headers": {},
        "content": ""
    },

    # Invalid XML
    "https://example.com/invalid-xml.xml": {
        "status": 200,
        "headers": {"Content-Type": "application/rss+xml"},
        "content": "This is not valid XML content"
    },

    # Empty content
    "https://example.com/empty.xml": {
        "status": 200,
        "headers": {"Content-Type": "application/rss+xml"},
        "content": ""
    },

    # Valid XML but not RSS
    "https://example.com/not-rss.xml": {
        "status": 200,
        "headers": {"Content-Type": "application/xml"},
        "content": '<?xml version="1.0"?><root><element>Not RSS</element></root>'
    },

    # Large content (simulated)
    "https://example.com/large-feed.xml": {
        "status": 200,
        "headers": {"Content-Type": "application/rss+xml"},
        "content": MOCK_RSS_CONTENT * 100  # Simulate large feed
    }
}

# Test scenarios for different error types
ERROR_SCENARIOS = [
    {
        "name": "timeout",
        "url": "https://example.com/timeout.xml",
        "expected_error": "timeout"
    },
    {
        "name": "server_error",
        "url": "https://example.com/server-error.xml",
        "expected_status": 500
    },
    {
        "name": "not_found",
        "url": "https://example.com/not-found.xml",
        "expected_status": 404
    },
    {
        "name": "invalid_xml",
        "url": "https://example.com/invalid-xml.xml",
        "expected_error": "parse_error"
    }
]

# Test data for various scenarios
TEST_SCENARIOS = {
    "valid_rss": {
        "url": "https://example.com/feed.xml",
        "expected_entries": 5,
        "expected_status": 200
    },
    "cached_response": {
        "url": "https://example.com/cached-feed.xml",
        "expected_status": 304,
        "expected_entries": 0
    },
    "empty_feed": {
        "url": "https://example.com/empty.xml",
        "expected_entries": 0,
        "expected_status": 200
    }
}