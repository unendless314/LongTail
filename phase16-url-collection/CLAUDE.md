# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Phase 16 is a URL Collection and Storage Module designed to replace Phase 8's data layer functionality. This module processes 600+ Web3/cryptocurrency RSS sources from ChainFeeds RAW.opml into structured YAML configuration files, fetches RSS content, and stores URLs in SQLite for downstream AI processing.

**Core Mission**: Provide a lightweight, stable data source for early-stage cryptocurrency project discovery systems.

## Key Documents

- `PRD.md` - Product Requirements Document with success criteria and feature specifications
- `TECH_SPEC.md` - Technical architecture, database schema, and implementation details
- `DESIGN_NOTES.md` - Design decisions, architecture trade-offs, and complexity reduction strategies
- `sample-rss-sources.yaml` - Example YAML configuration structure
- `sample-categories.yaml` - Example category configuration

## Development Commands

### Setup and Initialization
```bash
# Convert OPML to YAML configuration
python scripts/opml_to_yaml.py --input raw-base/RAW.opml --outdir .

# Initialize database schema and load configuration
python scripts/init_db.py --db db/rss.db --config-dir .

# Run main URL collection pipeline
python main.py
```

### Testing and Development
```bash
# Install dependencies
pip install -r requirements.txt

# Run unit tests (when implemented)
python -m pytest

# Test pipeline with mock data (when implemented)
python tests/test_pipeline.py
```

## Architecture Overview

### Data Flow Pipeline
1. **OPML Parsing**: `raw-base/RAW.opml` → YAML configs (`categories.yaml`, `rss-sources.yaml`)
2. **Database Initialization**: YAML configs → SQLite tables (`categories`, `sources`, `urls`)
3. **RSS Fetching**: Enabled sources → RSS content → SQLite storage with deduplication
4. **LLM Preparation**: URLs stored with evaluation placeholders (`result`, `confidence`)

### Core Components
- **Scripts Layer**: `scripts/opml_to_yaml.py`, `scripts/init_db.py`
- **Main Pipeline**: `main.py` - orchestrates configuration loading, fetching, and persistence
- **Support Libraries**: `lib/config.py`, `lib/db.py`, `lib/fetcher.py`, `lib/models.py`
- **Database**: SQLite with foreign key constraints and optimized indexes

### Concurrency Strategy
- **Category-based Parallelism**: 7 parallel workers (one per category)
- **Sequential Within Category**: Sources within each category processed serially
- **AsyncIO Implementation**: Uses `aiohttp` + `asyncio.TaskGroup` with semaphore control

## Database Schema

### Key Tables
- `categories(id, name, enabled)` - RSS source categories
- `sources(id, title, xml_url UNIQUE, html_url, category_id FK, enabled, etag, last_modified, ...)` - RSS source metadata
- `urls(id, source_id FK, title, url UNIQUE, summary, author, published, collected_at, result, confidence, evaluated_at)` - Collected URLs with LLM evaluation slots

### Important Constraints
- `UNIQUE(url)` in urls table for deduplication
- Foreign key constraints enabled
- Indexes on `(source_id, published DESC)` for efficient queries

## Configuration Management

### YAML Structure
```yaml
# categories.yaml
categories:
  1:
    name: "Project Updates"
    enabled: true

# rss-sources.yaml
sources:
  - id: 1
    title: "0x Blog - Medium"
    xml_url: "https://blog.0xproject.com/feed"
    html_url: "https://blog.0xproject.com"
    category_id: 1
    enabled: true
```

### Design Principles
- **Integer IDs**: More efficient than string IDs for database operations
- **Enabled/Disabled Control**: Use `enabled: false` instead of deletion
- **Incremental-only**: Add new sources, disable old ones, preserve history

## Error Handling and Monitoring

### Logging Strategy
- **Log Location**: `logs/url_collection.log` with rotation
- **Debug Mode**: Raw responses saved to `logs/raw/` for debugging
- **Metrics**: Success/failure/skip (304) counts per execution

### RSS Fetching
- **Conditional Requests**: Uses ETags and Last-Modified headers for efficiency
- **Error Isolation**: Failed sources don't block other categories
- **Graceful Degradation**: Network timeouts and parsing errors logged but not fatal

## Development Guidelines

### Project Constraints
- **Python 3.11+** required
- **Memory limit**: <200MB for processing 600+ sources
- **Processing time**: <10 minutes for full collection cycle
- **Dependencies**: Minimal - `aiohttp`, `asyncio`, `feedparser`, `pyyaml`

### Code Organization
- **No git operations**: This is a submodule - notify parent directory when ready to commit
- **Incremental development**: MVP first, then optimize based on real usage
- **Simplicity over complexity**: Avoid over-engineering, focus on core functionality

### Integration Points
- **Input**: ChainFeeds `RAW.opml` (600+ RSS sources)
- **Output**: SQLite database ready for Phase 17 LLM screening
- **Future Integration**: Database structure prepared for LLM evaluation results

## Testing Strategy

### Unit Tests
- OPML parsing and YAML generation
- Database schema validation and insertion logic
- RSS fetcher header handling with mocked HTTP responses

### Integration Tests
- End-to-end pipeline with small YAML fixtures
- Mock RSS feeds for consistent testing
- Database deduplication verification

## Operational Notes

### File Structure
```
phase16-url-collection/
├── scripts/           # Setup and initialization scripts
├── lib/              # Core library modules
├── db/               # SQLite database storage (gitignored)
├── logs/             # Application logs (gitignored)
├── raw-base/         # ChainFeeds OPML source data
├── main.py           # Main pipeline orchestrator
└── requirements.txt  # Python dependencies
```

### Environment Variables
- `LOG_LEVEL` - Logging verbosity (DEBUG, INFO, WARNING, ERROR)
- `CONCURRENCY` - Number of concurrent workers per category
- `DB_PATH` - SQLite database file location
- `YAML_DIR` - Configuration files directory

### Maintenance
- **Re-running**: Update YAML configs, then execute `main.py` for fresh collection
- **Database backup**: Copy `db/rss.db` before schema changes
- **Source management**: Disable problematic sources in YAML rather than deleting

## Success Criteria
- Successfully process 600+ sources in under 10 minutes
- SQLite database contains deduplicated URLs with proper foreign key relationships
- LLM evaluation fields (`result`, `confidence`) ready for Phase 17 integration
- Comprehensive logging for operational monitoring and debugging