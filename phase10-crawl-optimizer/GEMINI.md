# Project Overview

This project, **Phase 10 - Crawl4AI Filter Parameter Optimizer**, is a minimal web crawler testing tool designed to compare raw vs filtered crawling results using different `crawl4ai` parameters. This is part of a larger crypto project discovery system (LongTail project).

The core functionality involves:
- Sampling URLs from a database from Phase 8 of the LongTail project.
- Performing a "dual crawl" on each URL: one raw crawl without filters and one with a defined set of filters.
- Saving the results of both crawls into separate directories (`results/raw` and `results/filtered`) for manual comparison.

The project is structured to facilitate iterative testing and refinement of filter configurations. The ultimate goal is to determine the optimal filtering parameters to be used in Phase 9 of the LongTail project.

## Building and Running

**1. Installation:**

Install the necessary Python dependencies using pip:

```bash
pip install -r requirements.txt
```

**2. Environment Setup:**

The project uses a `.env` file to manage the database path.

```bash
cp .env.example .env
```

Then, edit the `.env` file to set the `DB_PATH` variable to the location of your Phase 8 SQLite database (e.g., `/path/to/phase8-smart-screening/data/index.db`).

**3. Running Tests:**

The main script for running the crawl tests is `crawl_test.py`.

- **Basic Test (10 random articles):**
  ```bash
  python3 crawl_test.py
  ```

- **Test with a specific number of articles:**
  ```bash
  python3 crawl_test.py --sample 5
  ```

- **Test a specific category of articles:**
  ```bash
  python3 crawl_test.py --result uncertain
  ```

## Development Conventions

- **Configuration:** Filter parameters are managed in `filter_config.py`. This file is designed to be edited directly to test different filter settings.
- **Modularity:** The project is organized into several modules:
    - `crawl_test.py`: The main executable script.
    - `sqlite_reader.py`: A module for reading data from the SQLite database (copied from Phase 9).
    - `models.py`: Defines the data structures used in the project.
    - `filter_config.py`: The central location for configuring filter parameters.
- **Testing:** The primary testing methodology is manual comparison of the output files. The `README.md` provides guidance on how to use `diff` and other tools to analyze the results.
- **Dependencies:** The project's dependencies are managed in `requirements.txt`. The core dependency is `crawl4ai`.

## Parameter Optimization Workflow

1.  **Run initial test:**
    ```bash
    python3 crawl_test.py --sample 10
    ```
2.  **Compare results manually:**
    ```bash
    diff results/raw/123_example.md results/filtered/123_example.md
    ls -la results/raw/ results/filtered/
    ```
3.  **Adjust filter parameters in `filter_config.py`**
4.  **Re-test (overwrites `filtered/` results):**
    ```bash
    python3 crawl_test.py --sample 10
    ```
5.  **Repeat until satisfied with filtering quality.**