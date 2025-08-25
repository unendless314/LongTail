# Technical Specification

## System Architecture

### Overview
Multi-stage pipeline optimized for Mac mini deployment, processing 600+ Web3 RSS feeds for early project discovery.

### Processing Pipeline
1. **RSS Processing** - Python + feedparser directly parse feeds from RAW.opml
2. **Data Storage** - SQLite database for efficient local management
3. **Project Detection** - Identify new projects using keywords, contract addresses, GitHub links
4. **Output Generation** - Structured JSON/CSV reports for daily/weekly summaries
5. **Web Dashboard** - Simple Flask interface for monitoring and manual review

## Feed Categories

- **Project Updates** (300+ feeds) - Direct announcements from L1/L2 chains, DApps, developer tools
- **GitHub Updates** (120+ feeds) - Code releases and smart contract upgrades  
- **Media/Aggregators** (10+ feeds) - CoinDesk, Messari, etc.
- **Newsletters** (10+ feeds) - Week in Ethereum, Bitcoin Optech
- **Research/VCs** (30+ feeds) - Analysis from researchers and venture capital firms

## File Structure

```
main.py                     # Core RSS processing logic
config.json                 # Configuration file (replaces Docker env vars)
rss_processor.py            # RSS data processing script
project_detector.py         # New project identification logic
web/
  └── dashboard.py          # Simple web interface for monitoring
services/
  └── com.rss.monitor.plist # launchd service configuration
data/
  └── rss_feeds.db          # SQLite database (all RSS data)
output/
  ├── daily_findings.json   # Daily discovery results
  └── weekly_summary.csv    # Weekly aggregated reports
logs/                       # System execution logs
```

## Database Schema

### Tables
```sql
-- RSS Sources (with fetching reliability metadata)
CREATE TABLE rss_sources (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    category TEXT,
    last_fetched TIMESTAMP,
    next_fetch_at TIMESTAMP,
    etag TEXT,
    last_modified TEXT,
    error_count INTEGER DEFAULT 0,
    last_error_at TIMESTAMP,
    last_error_msg TEXT,
    status TEXT DEFAULT 'active',
    fetch_interval INTEGER DEFAULT 3600  -- seconds
);

-- Articles (with deduplication fields)
CREATE TABLE articles (
    id INTEGER PRIMARY KEY,
    source_id INTEGER,
    title TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    guid TEXT,  -- RSS guid for deduplication
    content TEXT,
    content_hash TEXT,  -- for duplicate detection
    published TIMESTAMP,
    fetched TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (source_id) REFERENCES rss_sources (id)
);

-- Project Signals (new table for multi-signal aggregation)
CREATE TABLE project_signals (
    id INTEGER PRIMARY KEY,
    article_id INTEGER,
    signal_type TEXT,  -- 'keyword', 'github', 'contract', 'funding'
    signal_value TEXT,
    confidence REAL,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (article_id) REFERENCES articles (id)
);

-- Detected Projects (aggregated from signals)
CREATE TABLE projects (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    canonical_slug TEXT UNIQUE,  -- normalized identifier
    confidence_score REAL,
    project_type TEXT,
    github_url TEXT,
    contract_address TEXT,
    website TEXT,
    first_detected TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    signal_count INTEGER DEFAULT 1
);

-- Project-Article Relationships
CREATE TABLE project_articles (
    project_id INTEGER,
    article_id INTEGER,
    PRIMARY KEY (project_id, article_id),
    FOREIGN KEY (project_id) REFERENCES projects (id),
    FOREIGN KEY (article_id) REFERENCES articles (id)
);

-- Indexes for performance
CREATE UNIQUE INDEX idx_articles_url ON articles(url);
CREATE UNIQUE INDEX idx_articles_guid ON articles(guid) WHERE guid IS NOT NULL;
CREATE INDEX idx_articles_published ON articles(published);
CREATE INDEX idx_articles_content_hash ON articles(content_hash);
CREATE INDEX idx_sources_next_fetch ON rss_sources(next_fetch_at);
CREATE INDEX idx_sources_status ON rss_sources(status);
CREATE INDEX idx_signals_article ON project_signals(article_id);
CREATE INDEX idx_signals_type ON project_signals(signal_type);
```

## Success Metrics

- **Performance**: 
  - Daily collection: 50-100 Web3 information items
  - Weekly discovery: 2-3 potential new projects
  - Deployment time: <30 minutes (vs Docker hours)
  - Resource usage: <200MB RAM (vs Docker 500MB+)

- **Reliability**:
  - System stability: 7+ days continuous operation  
  - Maintenance overhead: <30 minutes/day

## Mac mini Advantages

- **24/7 Operation** - Dedicated machine for continuous monitoring
- **Low Maintenance** - Native macOS services auto-restart after reboot
- **Easy Debugging** - Direct access via SSH or screen sharing
- **Simple Backup** - Copy SQLite file to iCloud or external drive
- **Resource Efficient** - No Docker overhead, direct Python execution

## Fetching Reliability Design

### HTTP Headers & Caching
```python
# Efficient fetching with conditional requests
headers = {
    'User-Agent': 'RSS-Monitor/1.0 (+https://yoursite.com/bot)',
    'If-None-Match': stored_etag,           # ETag caching
    'If-Modified-Since': last_modified,     # Last-Modified caching
    'Accept': 'application/rss+xml, application/atom+xml, text/xml',
    'Accept-Encoding': 'gzip, deflate'
}
```

### Error Handling & Backoff Strategy
```python
# Exponential backoff for failed feeds
def calculate_next_fetch(error_count, base_interval=3600):
    if error_count == 0:
        return base_interval  # 1 hour
    elif error_count < 3:
        return base_interval * 2  # 2 hours
    elif error_count < 10:
        return base_interval * 6  # 6 hours  
    else:
        return base_interval * 24  # 24 hours (pause)

# Request timeouts and retries
timeout = (10, 30)  # (connect, read) timeouts
max_retries = 3
retry_delay = [1, 2, 5]  # seconds between retries
```

### Concurrency Control
- **Max concurrent requests**: 10 (avoid overwhelming servers)
- **Rate limiting**: Max 1 request per second per domain
- **Connection pooling**: Reuse HTTP connections
- **Request queuing**: FIFO queue with priority (active sources first)

### Feed Health Monitoring
```python
# RSS source health states
HEALTH_STATES = {
    'healthy': 0-2 consecutive errors,
    'degraded': 3-9 consecutive errors,  
    'suspended': 10+ consecutive errors (24h pause)
}

# Metrics to track
- fetch_success_rate (24h window)
- avg_response_time 
- articles_per_fetch
- last_new_content_at
```

## Deduplication Strategy

### Article Deduplication
```python
# Multi-level deduplication
1. GUID matching (RSS native)
2. URL exact match
3. Content hash (SHA-256 of normalized content)
4. Title similarity (>90% Levenshtein)

# Content normalization
normalized_content = re.sub(r'\s+', ' ', content.lower().strip())
content_hash = hashlib.sha256(normalized_content.encode()).hexdigest()[:16]
```

### Cross-source Project Matching
```python
# Project canonical slug generation
canonical_slug = re.sub(r'[^a-z0-9]', '-', project_name.lower())

# Fuzzy matching for variations
- "Ethereum Name Service" → "ethereum-name-service"
- "ENS" → check aliases table
- "ethereum-name-service.io" → domain extraction
```

## Project Detection Logic (Enhanced)

### Signal Detection (Multi-layer)
```python
# Layer 1: Signal Extraction
signals = [
    {'type': 'keyword', 'value': 'mainnet launch', 'confidence': 0.8},
    {'type': 'github', 'value': 'github.com/newproject/core', 'confidence': 0.9},
    {'type': 'contract', 'value': '0x...', 'confidence': 0.95},
    {'type': 'funding', 'value': 'series A $10M', 'confidence': 0.85}
]

# Layer 2: Project Aggregation  
project_confidence = weighted_average(signals) * source_credibility
```

### Keywords for New Projects
- **Launches**: "token launch", "mainnet launch", "testnet", "beta release"
- **Funding**: "seed round", "Series A", "raised $", "funding announcement"
- **Technical**: "smart contract", "deployed", "audit completed", "open source"

### Confidence Scoring
- **High (80-100%)**: Multiple signals + official source + recent timestamp
- **Medium (50-79%)**: 2+ signals + credible source
- **Low (20-49%)**: Single signal or low-credibility source

## Observability & Monitoring

### Structured Logging
```python
# JSON structured logs
{
  "timestamp": "2024-01-15T10:30:00Z",
  "level": "INFO", 
  "event": "rss_fetch_completed",
  "source_id": 123,
  "source_url": "https://...",
  "articles_found": 5,
  "processing_time_ms": 1250,
  "response_code": 200
}
```

### Key Metrics
- **Fetch success rate** (target: >95%)
- **Average processing time** (target: <2s per source)  
- **Articles per day** (target: 50-100)
- **Project detection rate** (target: 2-3 per week)
- **Memory usage** (target: <200MB)
- **Database size growth** (monitor for cleanup)