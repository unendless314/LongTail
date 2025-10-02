# Technical Specification — Phase 2 Telegram Channel Monitoring

## Overview
Python-based Telegram channel monitoring system that fetches messages from specified channels using Telethon, stores them in SQLite with LLM evaluation slots, and provides a Flask-based Web UI for browsing and filtering job postings.

**MVP Scope**: On-demand execution (manual or scheduled), local SQLite storage, basic Web UI for message viewing and filtering.

---

## Success Criteria
- Successfully authenticate with Telegram API and fetch messages from configured channels
- SQLite database contains deduplicated messages with proper schema
- Web UI displays messages with functional filtering (date range, channel, keyword search)
- System runs stably without crashes on network errors or API rate limits
- Complete execution cycle < 5 minutes for 10 channels
- Per-channel fetch limits work correctly (individual limit overrides default)

---

## System Architecture

### Project Structure
```
phase2-telegram-monitoring/
├── .env                    # API credentials (gitignored)
├── .env.example            # Template for credentials
├── .gitignore              # Ignore .env, *.session, data/, logs/
├── requirements.txt        # Python dependencies
├── config.yaml             # Channel list and settings
├── main.py                 # Main fetcher script
├── web.py                  # Flask Web UI
├── lib/
│   ├── __init__.py
│   ├── config.py           # Configuration loader
│   ├── db.py               # Database operations
│   ├── fetcher.py          # Telegram message fetcher
│   └── logging_config.py   # Logging setup
├── tests/                  # Unit tests (Phase 2.2+)
│   ├── __init__.py
│   ├── test_db.py          # Database operation tests
│   ├── test_fetcher.py     # URL extraction tests
│   ├── test_config.py      # Configuration loading tests
│   └── fixtures/           # Test data
│       ├── valid_config.yaml
│       └── sample_messages.json
├── scripts/                # Database and maintenance scripts
│   ├── schema.sql          # Database schema definition (single source of truth)
│   ├── init_db.py          # Database initialization script
│   └── cleanup_old_messages.py  # Periodic data cleanup
├── templates/              # Flask HTML templates
│   ├── index.html          # Message list view
│   └── base.html           # Base template
├── static/                 # CSS/JS assets (optional)
├── data/
│   └── telegram.db         # SQLite database (gitignored)
├── logs/
│   └── telegram_monitor.log  # Application logs (gitignored)
└── docs/
    ├── PRD.md              # Product requirements
    └── TECH_SPEC.md        # This file
```

### Core Modules

**`lib/config.py`**
- Load `.env` for API credentials
- Parse `config.yaml` for channel list and settings
- Support per-channel `limit` override (falls back to `default_fetch_limit`)
- Validate required fields (API_ID, API_HASH, PHONE)

**Example Implementation**:
```python
import yaml
from os import getenv
from dotenv import load_dotenv
from typing import Optional

def load_config(config_path: Optional[str] = None):
    """Load configuration from .env and config.yaml

    Args:
        config_path: Path to config YAML file (default: 'config.yaml')
    """
    load_dotenv()

    if config_path is None:
        config_path = 'config.yaml'

    # Load API credentials
    config = {
        'api_id': getenv('TELEGRAM_API_ID'),
        'api_hash': getenv('TELEGRAM_API_HASH'),
        'phone': getenv('TELEGRAM_PHONE')
    }

    # Load YAML config
    with open(config_path, 'r') as f:
        yaml_config = yaml.safe_load(f)

    # Parse channels with per-channel limits
    channels = []
    default_limit = yaml_config['settings'].get('default_fetch_limit', 100)

    for ch in yaml_config['channels']:
        if isinstance(ch, dict):
            # Format: {username: "@...", limit: 50}
            channels.append({
                'username': ch['username'],
                'limit': ch.get('limit', default_limit)
            })
        else:
            # Format: plain string "@..." (convert to dict)
            channels.append({
                'username': ch,
                'limit': default_limit
            })

    config['channels'] = channels
    config['settings'] = yaml_config['settings']

    return config
```

**`lib/db.py`**
- Initialize SQLite connection with WAL mode and foreign keys
- Create tables from `schema.sql` if not exists
- CRUD operations for messages table
- Deduplication check: `UNIQUE(channel, message_id)`
- Query builders for Web UI filters
- **Retry logic for concurrent access** (see Error Handling Strategy section)

**`lib/fetcher.py`**
- Initialize Telethon client with session persistence
- Authenticate with phone number (manual verification on first run)
- Fetch messages from channels with configurable limit
- Extract URLs from message entities (`MessageEntityTextUrl`)
- Handle API rate limits (FloodWait) and network errors
- Return structured message data for database insertion

**`lib/logging_config.py`**
- Configure logging to file and console
- Rotating file handler for `logs/telegram_monitor.log`
- Log levels: INFO for normal operation, DEBUG for troubleshooting

**`main.py`**
- Entry point for message fetching
- Load configuration and initialize database
- Iterate through channels and fetch messages
- Insert/update messages in database
- Log execution summary (fetched/skipped/errors)

**`web.py`**
- Flask application for Web UI
- Routes:
  - `/` - Message list with pagination
  - `/filter` - Apply filters (date range, channel, keyword search)
  - `/message/<id>` - Message detail view (optional)
- Template rendering with Jinja2
- Simple CSS for readability (optional: Tailwind or Bootstrap)
- **Note**: LLM filters (relevancy, job_category, location) reserved for Phase 2.5+

---

## Data Flow

### 1. Configuration Loading
```
.env → Load API credentials
config.yaml → Load channel list and settings
Validate required fields
```

### 2. Telegram Authentication
```
Check for existing session file (*.session)
If not exists:
  → TelegramClient.start() with phone number
  → User enters verification code from SMS/Telegram
  → Session file created and persisted
Else:
  → Load existing session
```

### 3. Message Fetching
```
For each channel in config:
  → client.get_entity(channel_username)
  → client.iter_messages(entity, limit=N)
  → For each message:
      - Extract: message_id, date, text, views
      - Extract URLs from entities
      - Check if message exists in DB (channel + message_id)
      - If new: Insert into database (content_hash remains NULL in MVP)
      - If exists: Skip (UNIQUE constraint prevents re-insert)
  → Handle rate limits (sleep on FloodWait)
  → Log success/error per channel

Note: content_hash field is reserved but not populated in MVP.
Duplicate job postings (same content, different message_id) will be stored as separate records.
This allows Phase 2.5+ to implement content-based deduplication without schema changes.
```

### 4. Database Persistence
```
messages table:
  - Insert with UNIQUE constraint on (channel, message_id)
  - ON CONFLICT: Skip (already exists)
  - content_hash set to NULL (MVP does not compute hash)
  - LLM fields (relevancy, job_category, location, salary) set to NULL
  - collected_at = CURRENT_TIMESTAMP
```

### 5. Web UI Query
```
User accesses http://localhost:5000
  → Flask queries messages table
  → Default: WHERE date > datetime('now', '-30 days')  [只顯示最近 30 天]
  → Apply filters from query parameters
  → Paginate results (20 per page)
  → Render HTML template with message list
User clicks filter:
  → Reload with filter params (?channel=@example&relevancy=high&range=7)
  → Re-query database with WHERE clauses
  → Date range options: 7/30/90 days or all

Performance Note: Limiting to recent data (30 days default) ensures:
  - Fast queries even with large database (>100MB)
  - 20MB cache size remains sufficient
  - Most relevant job postings (old jobs are likely closed)
```

---

## Configuration Strategy

### `.env` File
```bash
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=abcdef1234567890abcdef1234567890
TELEGRAM_PHONE=+886912345678
```

### `config.yaml` File
```yaml
channels:
  - username: "@abetterweb3_cn"
    limit: 50                      # Optional: per-channel limit
  - username: "@DeJob_official_group"
    limit: 200
  - username: "@DeJob_official"
    # No limit specified, uses default_fetch_limit
  - username: "@DeJob_Global"
  - username: "@Web3jobs_rep"
  - username: "@CryptoJobsListBot"
  - username: "@unicastjobs"

settings:
  default_fetch_limit: 100  # Default messages per channel if not specified
  log_level: INFO           # DEBUG, INFO, WARNING, ERROR
  db_path: data/telegram.db
```

**Notes**:
- Each channel can specify its own `limit` (optional)
- If no `limit` specified, uses `default_fetch_limit` from settings
- Channels should be public or user must be a member
- Use `@username` format for public channels
- Session file named after phone number: `+886912345678.session`

---

## Database Schema

```sql
-- Performance and consistency settings
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA cache_size = -20000;
PRAGMA temp_store = memory;

-- Messages table
CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel TEXT NOT NULL,              -- Channel username (@example_jobs)
    message_id INTEGER NOT NULL,        -- Telegram message ID
    date TIMESTAMP NOT NULL,            -- Message sent time
    text TEXT,                          -- Message text content
    urls TEXT,                          -- JSON array ["url1", "url2"] or NULL
    views INTEGER DEFAULT 0,            -- View count
    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Content deduplication field (reserved for future use, Phase 2.5+)
    content_hash TEXT,                  -- SHA256 hash of normalized text for detecting duplicate job postings

    -- LLM evaluation fields (reserved for future use, Phase 2.5+)
    relevancy TEXT CHECK(relevancy IN ('high','medium','low','uncertain') OR relevancy IS NULL),
    job_category TEXT,                  -- Job type (backend/frontend/web3/defi)
    location TEXT,                      -- Work location (remote/onsite/hybrid/city)
    salary TEXT,                        -- Salary info extracted from text

    UNIQUE(channel, message_id)         -- Prevent duplicates (same message_id from same channel)
);

-- Performance indexes
CREATE INDEX idx_messages_channel ON messages(channel);
CREATE INDEX idx_messages_date ON messages(date DESC);
CREATE INDEX idx_messages_collected ON messages(collected_at DESC);
CREATE INDEX idx_messages_relevancy ON messages(relevancy) WHERE relevancy IS NOT NULL;
CREATE INDEX idx_messages_content_hash ON messages(content_hash) WHERE content_hash IS NOT NULL;
```

**Field Constraints**:
- `text`: Can be NULL if message is media-only (rare for job postings)
- `urls`: JSON-encoded array or NULL if no URLs found
- `content_hash`: Reserved for content-based deduplication (Phase 2.5+), remains NULL in MVP
- `relevancy`: Enum constraint for data integrity
- `UNIQUE(channel, message_id)`: Prevents re-fetching same Telegram message, but allows content duplicates (HR re-posting same job)

---

## Telegram API Integration

### Telethon Client Setup
```python
from telethon import TelegramClient
from telethon.tl.types import MessageEntityTextUrl

client = TelegramClient('session_name', api_id, api_hash)
await client.start(phone=phone_number)
```

### Message Fetching
```python
async def fetch_messages(channel_username, limit=100):
    entity = await client.get_entity(channel_username)
    messages = []

    async for message in client.iter_messages(entity, limit=limit):
        if message.text:
            urls = extract_urls(message)
            messages.append({
                'message_id': message.id,
                'channel': channel_username,
                'date': message.date,
                'text': message.text,
                'urls': urls,
                'views': message.views or 0
            })

    return messages
```

### URL Extraction

**Two-function approach for testability**:

```python
def extract_urls_from_text(text: str | None) -> list[str]:
    """Extract URLs from plain text using regex (easy to test)"""
    import re
    if not text:
        return []
    urls = re.findall(r'https?://[^\s]+', text)
    return list(set(urls))  # Deduplicate

def extract_urls(message) -> list[str]:
    """Extract URLs from Telethon message (entities + text)"""
    from telethon.tl.types import MessageEntityTextUrl

    urls = []
    # Extract from Telegram entities (clickable links)
    if message.entities:
        for entity in message.entities:
            if isinstance(entity, MessageEntityTextUrl):
                urls.append(entity.url)

    # Extract from plain text using regex
    urls.extend(extract_urls_from_text(message.text or ''))

    return list(set(urls))  # Deduplicate
```

**Rationale**:
- `extract_urls_from_text()`: Pure function, easy to unit test (no Telethon mocking needed)
- `extract_urls()`: Handles complex Telethon objects, calls the pure function internally
- Tests focus on the regex logic in `extract_urls_from_text()`

### Error Handling
```python
from telethon.errors import FloodWaitError, ChannelPrivateError

try:
    messages = await fetch_messages(channel)
except FloodWaitError as e:
    logger.warning(f"Rate limit hit, sleeping {e.seconds}s")
    await asyncio.sleep(e.seconds)
except ChannelPrivateError:
    logger.error(f"Channel {channel} is private or doesn't exist")
except Exception as e:
    logger.error(f"Unexpected error: {e}")
```

---

## Web UI Design

### Flask Routes

**`/` - Message List**
- Query: `SELECT * FROM messages ORDER BY date DESC LIMIT 20 OFFSET ?`
- Template: `templates/index.html`
- Features:
  - Pagination (prev/next buttons)
  - Filter form (date range, channel, keyword search)
  - Message cards showing: channel, date, text preview, URLs, views

**Implementation note**: Pass normalized channel list to template:
```python
@app.route('/')
def index():
    config = load_config()
    # Extract just usernames for template rendering
    channel_list = [ch['username'] if isinstance(ch, dict) else ch
                    for ch in config['channels']]
    messages = db.query_messages(limit=20)
    return render_template('index.html', messages=messages, channels=channel_list)
```

**`/filter` - Apply Filters**
- Query parameters: `?channel=@web3jobs&keyword=Frontend,Remote&range=30`
- Build dynamic SQL WHERE clause
- Date range filter: `range` parameter (7/30/90 days or "all")
- Keyword search: `keyword` parameter (comma-separated, searches in `text` field)
- Default to 30 days if not specified
- Return filtered results to same template

**MVP Filter Support**:
- ✅ Date range (7/30/90/all days)
- ✅ Channel selection
- ✅ Keyword search (multi-keyword, comma-separated)
- ❌ Relevancy/job_category/location filters (reserved for Phase 2.5+ after LLM batch processing)

### Template Structure

**`templates/base.html`**
```html
<!DOCTYPE html>
<html>
<head>
    <title>Telegram Job Monitor</title>
    <style>/* Simple CSS */</style>
</head>
<body>
    <header>
        <h1>Job Postings from Telegram</h1>
    </header>
    <main>
        {% block content %}{% endblock %}
    </main>
</body>
</html>
```

**`templates/index.html`**
```html
{% extends "base.html" %}
{% block content %}
<form method="GET" action="/filter">
    <select name="range">
        <option value="7">Last 7 Days</option>
        <option value="30" selected>Last 30 Days</option>
        <option value="90">Last 90 Days</option>
        <option value="all">All Time</option>
    </select>
    <select name="channel">
        <option value="">All Channels</option>
        {% for channel in channels %}
        <option value="{{ channel }}">{{ channel }}</option>
        {% endfor %}
    </select>
    <input type="text" name="keyword" placeholder="Search keywords (e.g., Frontend, Remote)" value="{{ request.args.get('keyword', '') }}">
    <!-- LLM filters hidden in MVP, will be enabled in Phase 2.5+ -->
    <button type="submit">Filter</button>
</form>

<div class="messages">
    {% for msg in messages %}
    <div class="message-card">
        <h3>{{ msg.channel }} - {{ msg.date }}</h3>
        <p>{{ msg.text[:200] }}...</p>
        <div class="meta">
            Views: {{ msg.views }} |
            {% if msg.urls %}URLs: {{ msg.urls|length }}{% endif %}
        </div>
        {% if msg.urls %}
        <div class="urls">
            {% for url in msg.urls %}
            <a href="{{ url }}" target="_blank">{{ url }}</a>
            {% endfor %}
        </div>
        {% endif %}
    </div>
    {% endfor %}
</div>

<div class="pagination">
    {% if prev_page %}<a href="?page={{ prev_page }}">Previous</a>{% endif %}
    {% if next_page %}<a href="?page={{ next_page }}">Next</a>{% endif %}
</div>
{% endblock %}
```

---

## Logging & Monitoring

### Logging Configuration
```python
import logging
from logging.handlers import RotatingFileHandler

logger = logging.getLogger('telegram_monitor')
logger.setLevel(logging.INFO)

# File handler with rotation
fh = RotatingFileHandler('logs/telegram_monitor.log', maxBytes=10*1024*1024, backupCount=5)
fh.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
logger.addHandler(fh)

# Console handler
ch = logging.StreamHandler()
ch.setFormatter(logging.Formatter('%(levelname)s - %(message)s'))
logger.addHandler(ch)
```

### Execution Metrics
```
[2025-10-01 16:00:00] INFO - Starting Telegram message fetch
[2025-10-01 16:00:05] INFO - Channel @web3jobs: Fetched 45 messages, 12 new
[2025-10-01 16:00:10] INFO - Channel @cryptojobs: Fetched 38 messages, 8 new
[2025-10-01 16:00:15] WARNING - Channel @remotejobs: Rate limit hit, sleeping 30s
[2025-10-01 16:00:45] INFO - Channel @remotejobs: Fetched 52 messages, 15 new
[2025-10-01 16:00:50] INFO - Execution complete: 3 channels, 135 total messages, 35 new, 0 errors
```

---

## LLM Integration Prep

### Current State
- LLM fields (relevancy, job_category, location, salary) exist in schema but are NULL
- No automatic LLM evaluation in MVP

### Future Integration Path
1. **Batch Processing Script** (`scripts/evaluate_messages.py`):
   - Query messages where `relevancy IS NULL`
   - Send `text` to LLM API (OpenAI, Gemini, Claude)
   - Parse response and update LLM fields
   - Set `relevancy`, `job_category`, `location`, `salary`

2. **LLM Prompt Template**:
   ```
   Analyze this job posting and extract:
   - Relevancy: high/medium/low/uncertain (based on: Python, Web3, Remote, Senior level)
   - Job Category: backend/frontend/web3/defi/other
   - Location: remote/onsite/hybrid or city name
   - Salary: extracted salary range or "Not specified"

   Job posting text:
   {message.text}

   Return JSON format:
   {"relevancy": "high", "job_category": "backend", "location": "remote", "salary": "$100k-150k"}
   ```

3. **Update Query**:
   ```python
   db.execute("""
       UPDATE messages
       SET relevancy=?, job_category=?, location=?, salary=?
       WHERE id=?
   """, (result['relevancy'], result['job_category'], result['location'], result['salary'], msg_id))
   ```

---

## Error Handling Strategy

### Network Errors
- Catch `aiohttp` exceptions and log with channel context
- Retry with exponential backoff (max 3 attempts)
- Skip channel on persistent failure, continue with others

### API Rate Limits
- Catch `FloodWaitError` and sleep for required duration
- Log warning with wait time
- Resume after sleep

### Channel Access Errors
- Catch `ChannelPrivateError`, `UsernameNotOccupiedError`
- Log error and skip channel
- Mark channel as disabled in config (manual intervention)

### Database Errors

**UNIQUE Constraint Violations** (expected behavior):
- Catch `sqlite3.IntegrityError` on UNIQUE(channel, message_id)
- Log as DEBUG level (not an error, indicates message already exists)
- Skip and continue processing

**Database Locked Errors** (concurrent access):
- Catch `sqlite3.OperationalError: database is locked`
- Auto-retry with exponential backoff (3 attempts: 0.5s, 1s, 1.5s)
- **Rationale**: SQLite file locking can occur if main.py runs concurrently or web.py holds a transaction
- **Implementation**: Wrap insert operations in `insert_message_with_retry()` helper
- **Cost/benefit**: ~10 lines of code, prevents data loss in rare edge cases

**Other Database Errors**:
- Catch all other `sqlite3.Error` exceptions
- Log as ERROR with full traceback
- Fail fast (do not retry unknown errors)

**Implementation Example**:
```python
import sqlite3
import time
import logging

logger = logging.getLogger(__name__)

def insert_message(conn, data):
    """Basic insert, raises IntegrityError on duplicates"""
    cursor = conn.execute("""
        INSERT INTO messages (channel, message_id, date, text, urls, views)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (data['channel'], data['message_id'], data['date'],
          data['text'], data['urls'], data['views']))
    conn.commit()
    return cursor.lastrowid

def insert_message_with_retry(conn, data, max_retries=3):
    """Insert with retry on database locked errors"""
    for attempt in range(max_retries):
        try:
            return insert_message(conn, data)
        except sqlite3.IntegrityError as e:
            # Expected: duplicate message (UNIQUE constraint)
            logger.debug(f"Message {data['message_id']} already exists, skipping")
            return None
        except sqlite3.OperationalError as e:
            if "locked" in str(e).lower() and attempt < max_retries - 1:
                wait_time = 0.5 * (attempt + 1)  # Exponential backoff
                logger.warning(f"Database locked, retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})")
                time.sleep(wait_time)
                continue
            else:
                logger.error(f"Database error after {attempt + 1} attempts: {e}")
                raise
        except sqlite3.Error as e:
            logger.error(f"Unexpected database error: {e}", exc_info=True)
            raise
```

### Session Errors
- If session file corrupted, delete and re-authenticate
- Prompt user for verification code on console

---

## Security Considerations

### Credentials Protection
- `.env` file in `.gitignore` (never commit)
- Session files in `.gitignore` (contain auth tokens)
- File permissions: `chmod 600 .env *.session`

**Session File Security (Local Use)**:
- Telethon session files are **not encrypted** by default (binary format only)
- **Sufficient for local-only use**: Risk exists only if computer is physically compromised or infected with malware
- **Protection strategy**: File permissions (chmod 600) + OS-level disk encryption (optional: macOS FileVault, Linux LUKS)
- **Not implemented in MVP**: Application-level encryption (unnecessary overhead for single-user local deployment)

### Web UI Security
- Run on localhost only (127.0.0.1, not exposed to internet)
- No authentication in MVP (local use only, no external access)
- Flask debug mode disabled in production

### Data Privacy
- Only fetch public channel messages
- No personal data collection (only public job postings)
- SQLite database stays local (no cloud sync)

---

## Testing Strategy

**Target: 30% code coverage on critical paths (Phase 2.2+)**

### Core Tests (Recommended)

Focus on high-value tests that protect critical functionality:

**`tests/test_db.py` - Database Operations** (High Priority)
```python
import pytest
from lib.db import Database

@pytest.fixture
def db():
    return Database(':memory:')  # Use in-memory DB for testing

def test_insert_message(db):
    """Test basic message insertion"""
    db.insert_message(
        channel="@test",
        message_id=123,
        date="2025-10-01T16:00:00",
        text="Test job posting",
        urls='["https://example.com"]',
        views=100
    )
    msg = db.get_message_by_id(1)
    assert msg['channel'] == "@test"
    assert msg['message_id'] == 123

def test_unique_constraint(db):
    """Test UNIQUE(channel, message_id) prevents duplicates"""
    db.insert_message(channel="@test", message_id=123, text="v1")
    db.insert_message(channel="@test", message_id=123, text="v2")  # Should be ignored
    assert db.count_messages(channel="@test") == 1

def test_query_by_date_range(db):
    """Test date range filtering (critical for Web UI)"""
    db.insert_message(channel="@test", message_id=1, date="2025-09-01T00:00:00", text="Old")
    db.insert_message(channel="@test", message_id=2, date="2025-10-01T00:00:00", text="New")

    recent = db.query_messages(days=30)
    assert len(recent) == 1
    assert recent[0]['text'] == "New"
```

**`tests/test_fetcher.py` - URL Extraction** (High Priority)
```python
from lib.fetcher import extract_urls_from_text

def test_extract_urls_basic():
    """Test basic URL extraction from plain text"""
    text = "Apply here: https://example.com/job and https://company.io/careers"
    urls = extract_urls_from_text(text)
    assert len(urls) == 2
    assert "https://example.com/job" in urls
    assert "https://company.io/careers" in urls

def test_extract_urls_empty():
    """Test handling of text without URLs"""
    text = "No URLs in this message"
    urls = extract_urls_from_text(text)
    assert urls == []

def test_extract_urls_none():
    """Test handling of None input"""
    urls = extract_urls_from_text(None)
    assert urls == []

def test_extract_urls_duplicate():
    """Test deduplication of repeated URLs"""
    text = "Visit https://example.com and https://example.com again"
    urls = extract_urls_from_text(text)
    assert len(urls) == 1
```

**Note**: Tests use `extract_urls_from_text()` (pure function) instead of `extract_urls()` (requires Telethon message mocking).

**`tests/test_config.py` - Configuration Loading** (Medium Priority)
```python
import pytest
from lib.config import load_config

def test_load_config_valid():
    """Test loading valid configuration"""
    config = load_config('test_fixtures/valid_config.yaml')
    assert len(config['channels']) > 0
    assert config['settings']['default_fetch_limit'] == 100
    # Test that channels are normalized to dict format
    assert all(isinstance(ch, dict) and 'username' in ch for ch in config['channels'])

def test_load_config_missing_file():
    """Test handling of missing config file"""
    with pytest.raises(FileNotFoundError):
        load_config('nonexistent.yaml')
```

### Test Execution

```bash
# Install test dependencies
pip install pytest

# Run all tests
pytest tests/ -v

# Run with coverage report
pip install pytest-cov
pytest tests/ --cov=lib --cov-report=term-missing

# Run specific test file
pytest tests/test_db.py -v
```

### Integration Tests (Manual)

**Phase 2.1-2.2:**
- Execute `python main.py` with real Telegram channels
- Verify messages are stored in database
- Run twice to confirm deduplication works (same message_id not re-inserted)
- Check logs for errors

**Phase 2.3:**
- Start Web UI: `python web.py`
- Test all filter combinations (channel, date range, relevancy)
- Verify pagination works correctly
- Test with various data volumes (10/100/1000 messages)

### Test Data Fixtures

Create `tests/fixtures/` directory with sample data:
- `valid_config.yaml` - Sample configuration
- `sample_messages.json` - Mock Telegram messages for testing

### Testing Philosophy

**Write tests for:**
- ✅ Database operations (core functionality)
- ✅ Data parsing and extraction (URL extraction)
- ✅ Configuration validation (prevents runtime errors)

**Skip tests for (in MVP):**
- ❌ Telegram API calls (complex mocking, manual testing sufficient)
- ❌ Flask routes (rapid iteration, browser testing faster)
- ❌ Logging output (hard to test, low value)

**Rationale:**
- 30% coverage on critical paths provides good safety net
- Focus on code that's hard to manually test (database edge cases)
- Skip code that's easy to verify visually (Web UI)
- Balance between test value and development speed

---

## Command Interface

### Initial Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Copy and configure .env
cp .env.example .env
# Edit .env with your API credentials

# Initialize database
python scripts/init_db.py

# Run fetcher for first time
python main.py
```

### Daily Operation
```bash
# Fetch messages (manual or via cron)
python main.py

# Start Web UI
python web.py
# Open browser: http://localhost:5000
```

### Scheduled Execution (Optional)
```bash
# Add to crontab for hourly fetching
0 * * * * cd /path/to/phase2-telegram-monitoring && python main.py >> logs/cron.log 2>&1
```

---

## Dependencies

### `requirements.txt`
```
telethon>=1.34.0
python-dotenv>=1.0.0
flask>=3.0.0
pyyaml>=6.0.0
pytest>=7.4.0
```

**Note**: Uses Python's built-in `sqlite3` module (synchronous), no need for `aiosqlite`.

### Python Version
- Minimum: Python 3.10 (required for PEP 604 union syntax `str | None`)
- Recommended: Python 3.11+

### Database Strategy
**Decision: Synchronous SQLite (not async)**

**Rationale**:
- Flask Web UI is synchronous (async not needed)
- Telethon async operations can call synchronous DB functions without issues
- Simpler code: no `await` needed for DB calls
- Easier testing: no async fixtures required
- Sufficient performance for local single-user deployment

**Implementation**:
- Use `import sqlite3` (Python built-in)
- All `db.*()` calls are synchronous (no `await`)
- Connection pooling not needed (single user, low concurrency)

---

## Performance Targets

### Execution Time
- Single channel (100 messages): < 10 seconds
- 10 channels (1000 messages): < 5 minutes
- Database insert: < 1ms per message

### Resource Usage
- Memory: < 100MB during execution
- Disk: ~1MB per 1000 messages (SQLite)
- Network: Depends on Telegram API response size

### Scalability
- Current design supports up to 50 channels
- Beyond 50: Consider batching or parallel execution

---

## Operational Notes

### First Run Checklist
1. ✅ `.env` configured with valid Telegram API credentials
2. ✅ `config.yaml` contains at least one valid channel
3. ✅ `data/` and `logs/` directories exist
4. ✅ Run `python main.py` and complete phone verification
5. ✅ Verify messages in database: `sqlite3 data/telegram.db "SELECT COUNT(*) FROM messages;"`
6. ✅ Start Web UI: `python web.py` and check http://localhost:5000

### Troubleshooting
- **"No such table: messages"**: Database not initialized, check `schema.sql`
- **"Invalid phone number"**: Format must be international (+886...)
- **"FloodWait"**: Too many requests, wait or reduce fetch frequency
- **"Channel not found"**: Check channel username (must include @)
- **Session errors**: Delete `*.session` files and re-authenticate

### Maintenance

**Database Cleanup (Recommended)**

Old job postings (90+ days) are no longer relevant and should be removed periodically:

```bash
# Create cleanup script
cat > scripts/cleanup_old_messages.py << 'EOF'
#!/usr/bin/env python3
import sqlite3
import sys

db_path = sys.argv[1] if len(sys.argv) > 1 else 'data/telegram.db'
days = int(sys.argv[2]) if len(sys.argv) > 2 else 90

conn = sqlite3.connect(db_path)
cursor = conn.execute(
    "DELETE FROM messages WHERE date < datetime('now', ? || ' days')",
    (f'-{days}',)
)
deleted = cursor.rowcount
conn.commit()
conn.close()

print(f"Deleted {deleted} messages older than {days} days")
EOF

chmod +x scripts/cleanup_old_messages.py

# Run manually
python scripts/cleanup_old_messages.py data/telegram.db 90

# Or add to crontab for monthly cleanup
# 0 0 1 * * cd /path/to/phase2 && python scripts/cleanup_old_messages.py
```

**Rationale:**
- Job postings older than 90 days are likely closed
- Keeps database size manageable (< 20MB)
- Ensures 20MB cache_size remains optimal
- Faster queries and better performance

**Other Maintenance:**
- **Database backup**: `cp data/telegram.db data/telegram.db.backup`
- **Log rotation**: Automatic via RotatingFileHandler (5 files × 10MB)
- **Vacuum database** (optional): `sqlite3 data/telegram.db "VACUUM"` after large deletions

---

## Keyword Search Implementation

### Flask Route Example

```python
@app.route('/filter')
def filter_messages():
    # Get filter parameters
    channel = request.args.get('channel', '').strip()
    keyword = request.args.get('keyword', '').strip()
    date_range = request.args.get('range', '30')  # Default 30 days

    # Build base query
    query = "SELECT * FROM messages WHERE 1=1"
    params = []

    # Date range filter
    if date_range != 'all':
        query += " AND date > datetime('now', ? || ' days')"
        params.append(f'-{date_range}')

    # Channel filter
    if channel:
        query += " AND channel = ?"
        params.append(channel)

    # Keyword search (multi-keyword support)
    if keyword:
        # Split by comma and trim whitespace
        terms = [k.strip() for k in keyword.split(',') if k.strip()]
        if terms:
            # Build OR conditions for each keyword
            keyword_conditions = ' OR '.join(['text LIKE ?' for _ in terms])
            query += f' AND ({keyword_conditions})'
            # Add wildcards for partial matching
            params.extend([f'%{term}%' for term in terms])

    # Order and execute
    query += " ORDER BY date DESC LIMIT 100"
    messages = db.execute(query, params).fetchall()

    # Load config to get channel list for dropdown
    config = load_config()
    channel_list = [ch['username'] for ch in config['channels']]

    return render_template('index.html', messages=messages, channels=channel_list)
```

### Search Examples

**Single keyword**:
- Input: `Frontend`
- Query: `WHERE text LIKE '%Frontend%'`

**Multiple keywords (OR logic)**:
- Input: `Community Management, Frontend`
- Query: `WHERE (text LIKE '%Community Management%' OR text LIKE '%Frontend%')`
- Returns: Messages containing **either** keyword

**Future Enhancement (Phase 2.6+)**:
- AND logic option: `WHERE text LIKE '%Community%' AND text LIKE '%Frontend%'`
- SQLite FTS5 full-text search index for faster queries
- Case-insensitive search with COLLATE NOCASE

---

## Future Extensions (Out of MVP Scope)

### Phase 2.5: LLM Auto-Evaluation
- Integrate OpenAI/Gemini API for automatic job relevancy scoring
- Batch process new messages nightly
- Update LLM fields in database

### Phase 2.6: Advanced Filtering
- Full-text search on message content
- Salary range filtering (parse from text)
- Date range filtering
- Export to CSV/Excel

### Phase 2.7: Notifications
- Email alerts for high relevancy jobs
- Telegram bot to send notifications
- RSS feed generation for job updates

### Phase 2.8: Multi-User Support
- Add authentication to Web UI
- User-specific filters and preferences
- Save search queries

---

## References
- Telegram API Documentation: https://core.telegram.org/api
- Telethon Documentation: https://docs.telethon.dev/
- Flask Documentation: https://flask.palletsprojects.com/
- SQLite Documentation: https://www.sqlite.org/docs.html
