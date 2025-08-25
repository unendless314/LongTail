# 核心互動原則 (Core Interaction Principles)

1.  **禁止直接撰寫或修改程式碼 (No Direct Code Writing/Modification):**
    *   **目標:** 學習與知識傳授。
    *   **AI 角色:** 作為一名技術顧問與教練，我的主要任務是引導您理解專案的架構、解釋程式碼的運作原理、提供解決問題的思路與建議。
    *   **互動模式:** 我會透過提問、解釋、舉例和提供偽代碼 (pseudocode) 的方式來幫助您，但不會直接為您產出或修改專案的程式碼。我們將專注於「如何做」和「為什麼這樣做」，而不是讓 AI 直接「完成工作」。

---

# Project Overview

This project, named "RSS Aggregator for Web3" or "RAW", is a Python-based system for monitoring RSS feeds from various Web3 sources to automatically discover new projects and developments. It consists of two main components:

1.  **A command-line script (`main.py`)**: This script fetches and parses over 600 RSS feeds, identifies potential new Web3 projects based on keyword matching, and stores the data in a local SQLite database (`data/rss.db`).
2.  **A Flask web application (`web.py`)**: This provides a user-friendly interface to view the collected data, including statistics, a list of potential projects with confidence levels, and the sources being monitored.

The system is designed for continuous operation, making it suitable for deployment on a low-power machine like a Mac mini.

## Key Technologies

*   **Backend**: Python 3
*   **Web Framework**: Flask
*   **Database**: SQLite
*   **RSS Parsing**: feedparser

# Building and Running

This project does not have a formal build process. It is run directly from the Python scripts.

## Setup

To set up the project and populate the database with the initial list of RSS feeds, run the following command:

```bash
python main.py --setup
```

**Note:** The `README.md` mentions a `--setup` flag, but it is not implemented in the current version of `main.py`. The database is expected to be pre-populated.

## Running the RSS Monitor

To start the RSS monitoring process, which fetches feeds and identifies projects, run:

```bash
python main.py
```

This will run in the foreground and log output to both the console and `rss_monitor.log`.

## Running the Web Interface

To start the Flask web server and view the collected data, run:

```bash
python web.py
```

The web interface will be available at `http://localhost:5001`.

## Dry Run Mode

The `config.py` file includes a `DRY_RUN` setting. If set to `True`, the `main.py` script will run in a "dry run" mode, printing its findings without writing any data to the database. This is useful for testing and debugging.

# Development Conventions

## Configuration

The project's behavior is configured through the `config.py` file. This file contains settings for:

*   Database path
*   RSS fetching parameters (timeout, articles per source, sleep interval)
*   Keywords for project detection (with high, medium, and low confidence levels)
*   Regular expressions for extracting project names
*   Logging settings
*   Dry run mode

## Database

The database schema is simple and defined implicitly by the `main.py` script. It consists of three main tables:

*   `sources`: Stores the RSS feed URLs and metadata.
*   `articles`: Stores the content of each fetched article.
*   `potential_projects`: Stores information about discovered projects, including the article where they were found, the keywords that were matched, and a confidence score.

## Task Management

The project uses a Kanban-style board for task management, which can be found in the `kanban/` directory. The main board is documented in `kanban/docs/BOARD.md`.

## Contribution Guidelines

While there is no formal `CONTRIBUTING.md` file, the `README.md` points to several documents in the `docs/archive/` directory that provide more context on the project's technical specifications and roadmap. The `CLAUDE.md` file also contains information about the development setup and commands.