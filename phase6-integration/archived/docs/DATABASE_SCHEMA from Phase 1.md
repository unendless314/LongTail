# Database Schema Documentation

## Overview
SQLite database design for the RSS monitoring system, supporting 600+ RSS feeds with intelligent project discovery, ETag optimization, and content deduplication.

**Database File**: `data/rss.db`  
**Engine**: SQLite 3  
**Management**: Unified through `db.py` module

## Core Tables

### 1. sources - RSS Feed Management

RSS feed sources with ETag optimization support for bandwidth efficiency.

```sql
CREATE TABLE sources (
    -- Primary key
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Basic feed info
    title TEXT NOT NULL,              -- RSS feed display name
    url TEXT UNIQUE NOT NULL,         -- RSS feed URL (unique constraint)
    last_checked TIMESTAMP,           -- Last successful fetch time
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- ETag conditional request optimization
    etag TEXT,                        -- Last ETag header from server
    last_modified TEXT,               -- Last-Modified header value
    fetch_status TEXT DEFAULT 'unknown',  -- 'ok', 'not_modified', 'error'
    last_response_bytes INTEGER DEFAULT 0,  -- Size of last response
    bytes_saved INTEGER DEFAULT 0,    -- Total bandwidth saved via ETag
    requests_saved INTEGER DEFAULT 0, -- Number of 304 responses received
    
    -- Management flags
    disabled INTEGER DEFAULT 0        -- Soft delete flag (0=active, 1=disabled)
);
```

**Key Features**:
- ETag conditional requests reduce bandwidth by 60-80%
- Soft delete via `disabled` flag preserves historical data
- Bandwidth saving metrics for monitoring efficiency

fetch_status values:
- success: last fetch returned 200 with content
- not_modified: last fetch returned 304 via ETag
- error: last fetch encountered an error (see `fetch_logs` for details)

## Stable View for Phase 6

For Phase 6 integration, a stable read-only view provides consistent data access without exposing internal schema changes.

```sql
CREATE VIEW v_phase6_articles AS
SELECT a.id                AS id,
       a.title             AS title,
       a.url               AS url,
       a.published         AS publish_time,
       s.title             AS source
FROM articles a
JOIN sources s ON s.id = a.source_id
WHERE a.url IS NOT NULL 
  AND a.title IS NOT NULL
  AND s.disabled = 0;
```

**View Contract**:
- `id`: Integer, unique article identifier  
- `title`: String, article title (never NULL)
- `url`: String, article URL (globally unique assumption)
- `publish_time`: Timestamp, publication time (follows timezone rules in [DB_INTEGRATION_GUIDE.md](DB_INTEGRATION_GUIDE.md))
- `source`: String, RSS source display name

**Stability Promise**:
- View schema will remain backward compatible
- Field names and types will not change without Phase 6 coordination
- Only filtering logic may be adjusted (e.g., quality thresholds)

### 2. articles - Content Storage

Article content with deduplication support and cleaned text storage.

```sql
CREATE TABLE articles (
    -- Primary key
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Basic article info
    source_id INTEGER NOT NULL,       -- FK to sources.id
    title TEXT NOT NULL,              -- Article title
    url TEXT UNIQUE NOT NULL,         -- Article URL (unique across all sources)
    content TEXT,                     -- Cleaned plain text content
    published TIMESTAMP,              -- Original publish date
    found_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  -- Discovery timestamp
    
    -- Deduplication fields
    guid TEXT,                        -- RSS GUID for duplicate detection
    content_hash TEXT,                -- SHA-256 hash of cleaned content
    title_length INTEGER,             -- Character count for length-based dedup
    content_length INTEGER,           -- Content length for analysis
    
    FOREIGN KEY (source_id) REFERENCES sources(id)
);
```

**Key Features**:
- Multi-layer deduplication: GUID, content hash, length-based
- Stores cleaned plain text for consistent analysis
- URL uniqueness constraint prevents cross-source duplicates

### 3. potential_projects - AI Analysis Results

Cryptocurrency project candidates identified by keyword analysis.

```sql
CREATE TABLE potential_projects (
    -- Primary key
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Analysis results
    article_id INTEGER NOT NULL,      -- FK to articles.id
    project_name TEXT,                -- Extracted project name (nullable)
    keywords_matched TEXT NOT NULL,   -- Comma-separated matched keywords (string)
    confidence TEXT CHECK(confidence IN ('high', 'medium', 'low')) NOT NULL,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (article_id) REFERENCES articles(id)
);
```

**Key Features**:
- Three confidence levels for filtering and prioritization
- Stores matched keywords for analysis improvement
- Links back to source article for context

## Health Monitoring Tables

### 4. run_history - Execution Tracking

System-level execution statistics for monitoring RSS processing runs.

```sql
CREATE TABLE run_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,         -- Run start timestamp
    finished_at TEXT,                 -- Run completion timestamp (nullable)
    
    -- Source processing stats
    total_sources INTEGER NOT NULL,   -- Total feeds to process
    processed_sources INTEGER DEFAULT 0,  -- Successfully processed feeds
    
    -- Content discovery stats  
    new_articles INTEGER DEFAULT 0,   -- New articles found this run
    
    -- Fetch outcome stats
    ok INTEGER DEFAULT 0,             -- Successful fetches with new content
    not_modified INTEGER DEFAULT 0,   -- ETag 304 responses
    no_new INTEGER DEFAULT 0,         -- Successful but no new articles
    errors INTEGER DEFAULT 0          -- Failed fetches
);
```

### 5. fetch_logs - Detailed Fetch Logs

Per-source detailed logging for debugging and analysis.

```sql
CREATE TABLE fetch_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,          -- FK to run_history.id
    source_id INTEGER NOT NULL,       -- FK to sources.id
    outcome TEXT NOT NULL,            -- 'success', 'no_new', 'not_modified', 'error',
                                      -- 'error_temp', 'error_perm', 'error_auth'
    new_articles INTEGER DEFAULT 0,   -- Articles discovered from this source
    error_details TEXT,               -- JSON error information (if outcome='error')
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (run_id) REFERENCES run_history(id),
    FOREIGN KEY (source_id) REFERENCES sources(id)
);
```

Notes on outcomes:
- success: fetched and saved at least 1 new article
- no_new: fetched successfully, but no new articles were saved
- not_modified: HTTP 304 via ETag (skipped)
- error_temp: temporary error (timeouts, 5xx, transient DNS)
- error_perm: permanent error (404, 410, NXDOMAIN)
- error_auth: authentication/authorization error (401, 403)
- error: generic/unclassified error

run_history aggregation rules:
- ok counter increases for both success and no_new (reachable sources)
- not_modified and no_new have dedicated counters
- errors counter increases for any error_* or error

## Index Strategy

Performance optimization indexes for common query patterns:

```sql
-- Basic query optimization
CREATE INDEX idx_articles_url ON articles(url);
CREATE INDEX idx_articles_published ON articles(published DESC);
CREATE INDEX idx_articles_source_id ON articles(source_id);
CREATE INDEX idx_projects_confidence ON potential_projects(confidence);
CREATE INDEX idx_projects_detected_at ON potential_projects(detected_at DESC);

-- ETag optimization
CREATE INDEX idx_sources_etag ON sources(etag);
CREATE INDEX idx_sources_fetch_status ON sources(fetch_status);

-- Deduplication optimization  
CREATE INDEX idx_articles_guid ON articles(guid);
CREATE INDEX idx_articles_content_hash ON articles(content_hash);
CREATE INDEX idx_articles_length_check ON articles(title_length, content_length);
```

## Database Relationships

```
sources (1) ──────┐
                  │
                  ├─── articles (N) ───── potential_projects (N)
                  │           │
run_history (1) ──┤           │
                  │           │
                  └─── fetch_logs (N) ───┘
```

**Relationship Details**:
- One source can have many articles (1:N)
- One article can generate multiple project detections (1:N) 
- One run can process many sources (1:N via fetch_logs)
- Fetch logs link runs to specific sources for debugging

## Database Management

### Initialization
```bash
python3 setup.py              # Create tables and import OPML sources
```

### Migration System
- **Auto-migration**: `setup.py` detects missing columns and adds them safely
- **Backward compatible**: Existing databases upgraded automatically
- **Safe operations**: Uses `ALTER TABLE ADD COLUMN` with defaults

### Connection Management
```python
from db import get_db_connection, get_direct_connection

# Context manager (recommended)
with get_db_connection() as conn:
    cursor = conn.cursor()
    # operations...

# Direct connection (for utilities)
conn = get_direct_connection()
```

## Performance Characteristics

### ETag Optimization
- **Bandwidth Savings**: 60-80% reduction in data transfer
- **Processing Speed**: 3-5x faster for unchanged feeds
- **Server Load**: Reduced load on RSS providers

### Deduplication Impact
- **Storage Efficiency**: ~30% reduction in duplicate articles
- **Analysis Accuracy**: Improved by eliminating noise
- **Query Performance**: Consistent via content_hash indexing

### Query Patterns
```sql
-- Recent high-confidence projects
SELECT * FROM potential_projects 
WHERE confidence = 'high' 
ORDER BY detected_at DESC LIMIT 50;

-- Source performance analysis
SELECT s.title, COUNT(a.id) as article_count
FROM sources s 
LEFT JOIN articles a ON s.id = a.source_id
WHERE s.disabled = 0
GROUP BY s.id;

-- Bandwidth savings summary
SELECT SUM(bytes_saved) as total_saved, SUM(requests_saved) as etag_hits
FROM sources WHERE fetch_status != 'error';
```

## Configuration

### Environment Variables
- `DB_PATH`: Database file location (default: `data/rss.db`)
- `HEALTH_SCHEMA_BOOTSTRAP`: Auto-create health tables (default: 1)

### File Locations
- **Database**: `data/rss.db`
- **Initialization**: `setup.py`
- **Connection Layer**: `db.py`
- **Health Monitoring**: `health_utils.py`

## Integration Guidelines

### For Other Modules
1. **Import db layer**: `from db import get_db_connection, get_direct_connection`
   - Use `get_db_connection` for context-managed connections
2. **Follow patterns**: Use context managers for transactions
3. **Respect schema**: Don't modify core tables directly
4. **Add extensions**: Create new tables for module-specific data

Data format notes:
- potential_projects.keywords_matched: stored as a comma-separated string. If an array is needed, split on commas and trim whitespace.

### Extension Tables
When adding module-specific tables, follow naming convention:
```sql
CREATE TABLE module_name_feature (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id INTEGER,  -- Link to existing articles if relevant
    -- module-specific fields
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (article_id) REFERENCES articles(id)
);
```

## Backup and Maintenance

### Backup
```bash
# Database backup
cp data/rss.db data/backup_$(date +%Y%m%d).db

# Code backup utility
bash scripts/backup.sh
```

### Health Monitoring
- Monitor `run_history` for processing trends
- Check `fetch_logs` for recurring errors
- Analyze `sources.bytes_saved` for ETag efficiency

### Cleanup Operations
```sql
-- Archive old fetch logs (keep 30 days)
DELETE FROM fetch_logs WHERE created_at < datetime('now', '-30 days');

-- Disable broken sources
UPDATE sources SET disabled = 1 
WHERE id IN (
    SELECT source_id FROM fetch_logs 
    WHERE outcome = 'error' 
    GROUP BY source_id 
    HAVING COUNT(*) > 10
);
```

---

**Last Updated**: MVP v3.0  
**Schema Version**: Compatible with all v3.x releases (updated outcomes, connection helper name)  
**Migration Path**: Automatic via `setup.py`
