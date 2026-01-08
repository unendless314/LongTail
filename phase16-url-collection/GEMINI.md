# Phase 16 URL Collection Module - Context & Instructions

## 1. Project Overview

**Phase 16** is a lightweight, high-performance URL collection module designed to replace Phase 8's data layer. It aggregates content from over 600 Web3 and cryptocurrency RSS feeds, providing a clean, structured dataset for downstream AI screening (Phase 17).

*   **Core Mission:** Reliable, efficient URL collection and storage.
*   **Key Tech:** Python 3.11+, SQLite, `aiohttp` (asyncio), `feedparser`.
*   **Performance Goals:** Process 600+ sources in <10 minutes, <200MB memory usage, >85% success rate.

## 2. Key Commands

### Setup & Initialization
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Convert OPML to YAML configuration (Initial setup or update)
python scripts/opml_to_yaml.py --input raw-base/RAW.opml --outdir .

# 3. Initialize Database (Create tables and load initial data)
python scripts/init_db.py --db db/rss.db --config-dir .

# 4. Sync Configuration (Apply YAML changes to DB without resetting)
python scripts/sync_config.py
```

### Execution
```bash
# Run the main collection pipeline
python main.py

# Dry run (simulate without DB writes)
python main.py --dry-run

# Run with specific concurrency
python main.py --concurrency-per-category 2
```

### Testing
```bash
# Run all tests
python -m pytest

# Run integration tests
python -m pytest tests/test_integration.py

# Run specific test file
python -m pytest tests/test_fetcher.py
```

## 3. Architecture & Data Flow

### Pipeline Steps
1.  **Config Generation:** `raw-base/RAW.opml` is parsed to generate `categories.yaml` and `rss-sources.yaml`.
2.  **DB Sync:** YAML configurations are loaded into the SQLite database (`categories` and `sources` tables).
3.  **Fetching:** `main.py` orchestrates fetching using `aiohttp`.
    *   **Parallelism:** Fetching is parallelized **by category** (7 concurrent workers by default).
    *   **Sequential:** Sources *within* a category are processed sequentially to be polite to servers.
4.  **Storage:**
    *   Parsed entries are stored in the `urls` table.
    *   **Deduplication:** Enforced via `UNIQUE(url)` constraint.
    *   **Optimization:** Uses `ETag` and `Last-Modified` headers to minimize bandwidth (304 Not Modified).

### Directory Structure
*   `main.py`: Entry point for the collection pipeline.
*   `scripts/`: Utility scripts (`opml_to_yaml.py`, `init_db.py`, `sync_config.py`).
*   `lib/`: Core logic (`fetcher.py`, `db.py`, `config.py`, `models.py`).
*   `config/`: YAML configuration files (source of truth for categories/feeds).
*   `db/`: SQLite database storage (`rss.db`).
*   `logs/`: Application logs (`url_collection.log`, `errors.log`).

## 4. Configuration Management

*   **Source of Truth:** YAML files (`categories.yaml`, `rss-sources.yaml`) are the primary interface for managing sources.
*   **Modifying Sources:**
    *   To **disable** a source: Set `enabled: false` in the YAML file. Do not delete the entry.
    *   To **add** a source: Add a new entry to the YAML file.
    *   **Apply Changes:** Run `python scripts/sync_config.py` to update the database.

## 5. Database Schema (SQLite)

*   **`categories`**: `id`, `name`, `enabled`
*   **`sources`**: `id`, `title`, `xml_url` (Unique), `html_url`, `category_id`, `enabled`, `etag`, `last_modified`
*   **`urls`**: `id`, `source_id`, `title`, `url` (Unique), `summary`, `published`, `collected_at`, `result`, `confidence`
    *   *Note:* `result` and `confidence` are placeholders for Phase 17 LLM evaluation.

## 6. Development Guidelines

*   **Python Version:** 3.11+
*   **AsyncIO:** Use `async`/`await` for all I/O operations.
*   **Error Handling:** Fail gracefully. A single failed feed should not crash the pipeline. Log errors to `logs/errors.log`.
*   **Git:** This is a submodule. Notify the parent repository when ready to commit.
*   **Testing:** Write unit tests for new logic. Use `pytest`.
