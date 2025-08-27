# Repository Guidelines

## Project Structure & Module Organization
- Active code: `phase1-rss-monitoring/` (this repo). Key folders: `scripts/`, `templates/` (Flask), `strategies/` (CSV rules), `evaluation_data/`, `docs/`, `kanban/`, `logs/` (runtime), `data/` (SQLite `rss.db`).
- Core modules: `main.py` (runner), `config.py`, `retry_utils.py`, `etag_utils.py`, `dedup_utils.py`, `analysis.py` (detection), `html_utils.py` (HTML cleaning), `db.py` (DB connections), `web.py` (UI).
- Tests: `scripts/tests/test_*.py` and root shim `test_analysis.py`.

## Build, Test, and Development Commands
- Install: `pip3 install -r requirements.txt`
- Init DB + import feeds: `python3 setup.py`
- Run monitor: `python3 main.py`
- Web UI: `python3 web.py` → http://localhost:5001
- Core tests: `python3 test_analysis.py`
- Utilities: `python3 scripts/tests/test_retry.py`, `python3 scripts/tests/test_etag.py`, `python3 scripts/tests/test_dedup.py`
- Stats: `python3 scripts/cli/etag_stats.py` | `python3 scripts/cli/dedup_stats.py`
- Strategies: `python3 switch_strategy.py list` | `RSS_STRATEGY=conservative python3 main.py` | `python3 switch_strategy.py compare balanced aggressive`
- Kanban: `npm --prefix kanban run board:list`

## Coding Style & Naming Conventions
- Python PEP 8, 4‑space indent. `snake_case` for files/functions; `PascalCase` for classes.
- Templates: keep logic minimal; push work into Python.
- Logging: use `logging` (INFO by default). Override via `LOG_LEVEL=DEBUG`.
- Output discipline: core modules expose data functions only; print-style reports live under `scripts/cli/`.
- Do not commit runtime artifacts: `.env`, `data/`, `logs/`, `*.log`.

## Testing Guidelines
- Framework: `unittest`. Name tests `test_*.py` (e.g., `scripts/tests/test_etag.py`).
- Fast, deterministic tests only (network mocked where possible).
- Run: `python3 test_analysis.py` then targeted tests in `scripts/tests/`.

## Commit & Pull Request Guidelines
- Commits: Conventional Commits (e.g., `feat(rss): add CSV strategies`, `fix(etag): compute real bandwidth from Content-Length`).
- PRs include: clear description, linked issues, verification steps (commands + expected output), and UI screenshots when applicable.
- Git flow: run all git operations from repo root. Keep changes scoped to a phase/module.

## Security & Configuration Tips
- Copy `.env.example` → `.env`. Set `SECRET_KEY`, `FLASK_ENV`. Configure via env vars: `RSS_STRATEGY`, `LOG_LEVEL`, optional `DB_PATH`; advanced toggles: `ETAG_ENABLED`, `DEDUP_ENABLED`, `NEGATIVE_FILTER_ENABLED`, `HEALTH_SCHEMA_BOOTSTRAP` (set `0` in production to disable run‑time schema DDL).
- Fetch tuning via env: `RSS_TIMEOUT`, `MAX_ARTICLES_PER_SOURCE`, `SLEEP_BETWEEN_SOURCES`, `USER_AGENT`.
  - Negative filter: set `NEGATIVE_FILTER_ENABLED=True` and optionally point `NEGATIVE_LIST_PATH` to a custom list (one term per line).
- Never commit secrets or local databases/logs.
- Debugging: `LOG_LEVEL=DEBUG python3 main.py` and `tail -f logs/rss_monitor.log`.

## Architecture Overview (Phase 1)
- Pipeline: sources (SQLite) → fetch (`retry_utils`, `etag_utils`) → clean/analyze → dedup (`dedup_utils`) → persist → UI (`web.py`).
- Performance: ETag conditional requests with real bandwidth accounting; rotating logs; indexed SQLite tables.
