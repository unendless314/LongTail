# Gemini Development Environment & Workflow

This document outlines the setup, commands, and workflow for Gemini, the AI agent assigned to this project.

## 1. Project Overview

This project, "RSS Aggregator for Web3" (RAW), is a Python-based system designed to monitor over 600 RSS feeds to automatically discover and track new Web3 projects. It features a sophisticated pipeline that fetches RSS data, cleans HTML content, detects relevant keywords, extracts potential project names, and stores the results in a local SQLite database. A Flask-based web interface provides a user-friendly way to view the discovered projects and system statistics.

The system is optimized for continuous 24/7 operation on a Mac mini, leveraging native features and maintaining a low resource footprint (<200MB RAM).

**Key Technologies:**
- **Backend:** Python 3
- **Core Libraries:** `feedparser`, `BeautifulSoup4`, `sqlite3`, `Flask`
- **Database:** SQLite
- **Testing:** `unittest`
- **Task Management:** A Node.js-based kanban board CLI.

## 2. Core Commands

### A. Development Setup

```bash
# 1. Install system dependencies (if not already installed)
# brew install python3 node

# 2. Install project dependencies
pip3 install -r requirements.txt

# 3. Initialize the database and import RSS feeds from RAW.opml
python3 setup.py
```

### B. Main Application Workflow

```bash
# Run the core RSS processing logic.
# This fetches feeds, detects projects, and saves them to the database.
python3 main.py

# Start the Flask web interface to view results.
# Access at http://localhost:5001
python3 web.py
```

### C. Testing and Debugging

```bash
# Run all unit tests for the analysis module
python3 scripts/tests/test_analysis.py

# Enable detailed debug logging for main.py (env-based)
LOG_LEVEL=DEBUG python3 main.py
tail -f logs/rss_monitor.log

# Optional: choose a specific keyword strategy
RSS_STRATEGY=balanced python3 main.py

# Optional: production-safe startup (disable run-time DB schema bootstrap)
HEALTH_SCHEMA_BOOTSTRAP=0 python3 main.py
```

### D. Strategy Management

The project uses a CSV-based system for managing keyword detection strategies. This allows for easy modification of keywords and their associated confidence levels without changing the code.

```bash
# List available strategies (e.g., conservative, balanced, aggressive)
python3 switch_strategy.py list

# Run the main script using a specific strategy via an environment variable
RSS_STRATEGY=conservative python3 main.py

# Compare the keyword differences between two or more strategies
python3 switch_strategy.py compare balanced aggressive
```

### E. Task Management (Kanban Board)

The project uses a CLI-based kanban board for task management.

```bash
# List all current tasks
npm --prefix kanban run board:list

# Create a new development task
npm --prefix kanban run board:create -- --title "New Feature" --owner ai:gemini

# Complete a task
npm --prefix kanban run board:complete -- --id <task-id>
```

## 3. Development Conventions

- **Code Style:** Adhere to PEP 8 and the existing code style.
- **Testing:** All new features or bug fixes must be accompanied by corresponding unit tests.
- **Database:** Database schema changes should be handled in `setup.py`.
- **Dependencies:** Add new dependencies to `requirements.txt`.
- **Documentation:** Keep `README.md` and documents in the `docs/` directory up-to-date.
- **AI Agent Instructions:** Follow the instructions in `AGENTS.md`.

## 4. AI Agent Workflow Protocol

1.  **Check Board**: Start every session by running `npm --prefix kanban run board:list` to understand the current priorities.
2.  **Select Task**: Pick the highest-priority task assigned to `ai:gemini`.
3.  **Backup**: Before editing, use `./backup.sh` on the relevant files.
4.  **Develop**: Implement the required code changes.
5.  **Test**: Run the unit tests to verify your changes.
6.  **Document**: Update `README.md` or other documentation in `docs/` if your changes impact usage or architecture.
7.  **Notify**: Inform the user that the task is complete and ready for their review and `git commit`.
8.  **Update Board**: Once the user provides the commit hash, run `npm --prefix kanban run board:complete`.

## 5. Prohibitions

*   **No `git` commands**: The AI agent is strictly forbidden from running `git commit`, `git push`, etc.
*   **No new major dependencies**: Do not add libraries like Django, PostgreSQL, or Docker without explicit user permission. The project prioritizes being lightweight.
*   **Respect the file structure**: Do not alter the project's directory layout.
