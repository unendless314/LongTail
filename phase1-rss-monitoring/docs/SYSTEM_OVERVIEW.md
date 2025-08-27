# System Architecture Overview

## Tech Stack

- **Environment**: Mac mini (24/7 operation)
- **Language**: Python 3 + feedparser, sqlite3, flask, beautifulsoup4
- **Database**: SQLite (local, zero-config)
- **Services**: launchd (Mac native scheduling)
- **Management**: brew services
- **Testing**: unittest framework
- **Logging**: Advanced DEBUG mode

## Core Components

```
RSS Monitor Architecture (Modular Design)
├── main.py           # Pipeline coordinator (orchestration only)
├── fetcher.py        # RSS fetching with ETag & retry mechanisms
├── storage.py        # Article persistence & deduplication
├── analysis.py       # Keyword detection + project name extraction
├── html_utils.py     # HTML content cleaning
├── etag_utils.py     # ETag conditional fetching utilities
├── retry_utils.py    # Retry mechanisms with backoff
├── dedup_utils.py    # Content deduplication logic
├── db.py             # Unified database connections
├── config.py         # Configuration + strategy loading
├── setup.py          # Database initialization
├── web.py            # Flask web interface
├── scripts/          # Tool scripts and utilities
│   ├── tests/        # Complete test suite directory
│   │   ├── test_fetcher.py   # Fetcher module tests (13 cases)
│   │   ├── test_storage.py   # Storage module tests (15 cases)
│   │   └── test_analysis.py  # Analysis module tests
│   ├── cli/          # Statistics and utilities
│   ├── switch_strategy.py # Strategy management tool
│   └── backup.sh     # Code backup utility
├── data/rss.db       # SQLite database
├── strategies/       # External rule files (CSV/JSON/TXT)
├── evaluation/       # Evaluation and metrics system
│   ├── evaluation_system.py # Evaluation framework
│   └── baseline_export.py   # Dataset export tool
├── templates/        # HTML templates
└── logs/             # System logs
```

## Data Flow (Modular Architecture)

```
OPML (600+ feeds) → main.py (pipeline coordinator)
                      ↓
               fetcher.py (RSSFetcher class)
                 ├── ETag conditional requests (etag_utils.py)
                 ├── Retry mechanisms (retry_utils.py)
                 └── HTML cleaning (html_utils.py)
                      ↓
               storage.py (ArticleStorage class)
                 ├── Content deduplication (deduplicator.py)
                 ├── Keyword detection (analysis.py)
                 └── Project extraction
                      ↓
               SQLite (via db.py unified connections)
                      ↓
               Health logging + web.py → localhost:5001
                      ↓
               Testing validation (scripts/tests/) + Statistics (scripts/cli/)
```

## External Rule System

```
strategies/
├── conservative.csv     # Low-noise keyword strategy
├── balanced.csv         # Medium coverage strategy  
├── aggressive.csv       # High-recall strategy
├── project_patterns.json   # Project name extraction patterns
├── excluded_words.txt   # Generic terms to filter out
└── negative_keywords.txt    # Content exclusion filters
```

## Recent Upgrades (v3.0) - Modular Architecture Refactoring

### Core Module Separation
- **Fetcher Module (fetcher.py)**: RSSFetcher class integrating ETag conditional fetching and retry mechanisms
  - Unified interface: `fetch_feed()`, `fetch_feed_with_error_info()`, `is_feed_not_modified()`
  - Automatic fallback from ETag → Retry → Basic parsing
  - Comprehensive error details collection for debugging

- **Storage Module (storage.py)**: ArticleStorage class handling all persistence operations
  - Content deduplication integration with hash-based detection
  - Project detection and potential_projects table management
  - Source management: `get_sources()`, `update_source_check_time()`
  - Statistics aggregation: `get_statistics()`

- **Analysis Module**: analysis.py handles keyword detection, negative word filtering, project name extraction  
- **HTML Processing**: html_utils.clean_html_content with main.py wrapper functions
- **Database Layer**: db.py provides unified connection management (get_db_connection/get_direct_connection)
- **External Rules**: All detection rules moved to strategies/ external files

### Comprehensive Testing Framework
- **Fetcher Tests (test_fetcher.py)**: 13 test cases covering ETag integration, 304 responses, error handling, retry fallback
- **Storage Tests (test_storage.py)**: 15 test cases covering DRY_RUN mode, deduplication, project detection, statistics
- **Analysis Tests (test_analysis.py)**: Keyword detection and project extraction validation

### Content Processing Pipeline
- **ETag Support**: Conditional fetching to reduce bandwidth and processing
- **Deduplication**: Content-based duplicate detection before analysis
- **Clean Storage**: articles.content stores cleaned plain text for consistent search/analysis
- **Pipeline Coordinator**: main.py transformed from monolithic to pure orchestration layer

### Environment-Based Configuration
- **Debug Control**: `LOG_LEVEL=DEBUG python3 main.py` (no config.py editing required)
- **Strategy Selection**: `RSS_STRATEGY=balanced python3 main.py`
- **Production Tuning**: `HEALTH_SCHEMA_BOOTSTRAP=0` disables run-time DDL

### Unit Testing Framework
- **Location**: scripts/tests/
- **Coverage**: Fetcher module (13 cases), Storage module (15 cases), Analysis logic, HTML cleaning
- **Execution**: 28+ comprehensive test cases with temporary databases and mocking
- **Value**: Confident refactoring and configuration changes
- **DRY_RUN Support**: Test storage operations without side effects

### Port Configuration
- **Change**: Web interface moved from port 5000 → 5001
- **Reason**: macOS AirPlay service conflicts
- **Access**: http://localhost:5001

## Development Principles

1. **Mac Native** - Use launchd, brew, Console.app
2. **SQLite First** - Upgrade to PostgreSQL only when necessary
3. **Simple Deploy** - 30min setup vs Docker complexity  
4. **Resource Light** - <200MB RAM target