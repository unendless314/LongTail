# Project Overview

This project is a two-stage smart screening system for discovering cryptocurrency project information from Web3 RSS articles. It's written in Python and uses a SQLite database to store and manage data.

The system has the following key components:

*   **RSS Source Management:** Manages a list of over 600 Web3 RSS feeds, fetching and deduplicating articles.
*   **Content Retrieval:** Uses `WebFetch` to retrieve the full HTML content of articles, as RSS content is often truncated.
*   **Stage 1 Filtering:** A fast, title-based AI filter to identify articles that are likely to contain information about new cryptocurrency projects.
*   **Stage 2 Analysis:** A more in-depth analysis of the articles that pass Stage 1 to extract structured data about the projects.
*   **Data Storage:** A dual-storage system that uses a SQLite database for metadata and the file system for article content and analysis results.

## Building and Running

### 1. Initialize the database

```bash
python3 scripts/init_database.py
```

### 2. Fetch RSS articles

To fetch all articles:

```bash
python3 scripts/fetch_all.py
```

To fetch only new articles:

```bash
python3 scripts/fetch_update.py
```

### 3. Run Stage 1 filtering

```bash
cd src/stage1
python3 integration_test.py
```

## Development Conventions

*   The project is structured into several modules, each with its own subdirectory in the `src` directory.
*   Each module has its own integration test, which can be run to verify the module's functionality.
*   The project uses a SQLite database to store and manage data. The database schema is defined in `sql/schema.sql`.
*   The project uses a dual-storage system, with metadata stored in the SQLite database and article content and analysis results stored on the file system.

## Design Decisions

*   **SQLite Index + File Storage:** This approach was chosen for scalability, cost control, backup flexibility, and zero configuration.
*   **Batch Processing:** The system uses a batch processing design that allows for user-controlled pacing, interruption recovery, progress tracking, and error handling.
*   **Dual Storage Strategy:** A dual storage strategy is used, with a SQLite database for structured data and fast queries, and JSON files for disaster recovery and complete data preservation.
*   **Content Strategy:** The system uses `WebFetch` to retrieve the full HTML content of articles, as RSS content is often truncated. It then relies on AI parsing to extract content, and skips articles with insufficient content.