# Repository Guidelines

## Project Structure & Module Organization
- Root docs in `docs/` (plans, decisions) and `archived/` (reference). Shared assets in `shared/`; datasets in `data/`.
- Active code: `phase1-rss-monitoring/` (Python RSS monitor)
  - `data/` (SQLite `rss.db`), `templates/` (Flask UI), `strategies/` (CSV keyword sets), `scripts/`, `img/`, `logs/` (runtime).
  - Tests live alongside phase code, e.g., `phase1-rss-monitoring/test_analysis.py`.
- Upcoming modules: `phase2-…` to `phase6-…` are placeholders. Keep each phase self‑contained; avoid cross‑phase imports.

## Build, Test, and Development Commands
- `cd phase1-rss-monitoring` — work inside Phase 1.
- `pip3 install -r requirements.txt` — install Python dependencies.
- `python3 setup.py` — initialize SQLite and import feeds.
- `RSS_STRATEGY=conservative python3 main.py` — process feeds with a strategy.
- `LOG_LEVEL=DEBUG python3 main.py` — enable verbose logging.
- `python3 web.py` — start UI at http://localhost:5001.
- `python3 test_analysis.py` — run detection logic tests.
- `python3 switch_strategy.py compare balanced aggressive` — compare keyword sets.
- Optional: `npm --prefix kanban run board:list` — task board helpers.

## Coding Style & Naming Conventions
- Python PEP 8; 4‑space indentation.
- `snake_case` for files/functions; `PascalCase` for classes.
- Place strategy logic in `strategies/`; keep `templates/` minimal (no heavy logic).
- Default logging level `INFO`. For troubleshooting: `tail -f logs/rss_monitor.log`.

## Testing Guidelines
- Tests are fast and deterministic; cover new strategies and parsing rules.
- Naming: `test_*.py` (e.g., `test_analysis.py`).
- Run from Phase 1: `python3 test_analysis.py`.

## Commit & Pull Request Guidelines
- Conventional Commits (e.g., `feat(rss): add CSV strategies`).
- PRs include: clear description, linked issues, verification steps (commands + expected output), and screenshots for UI changes.
- Run all git operations from repo root; do not commit/push inside phase subdirectories.

## Security & Configuration Tips
- Copy `phase1-rss-monitoring/.env.example` to `.env`; set `SECRET_KEY` and `FLASK_ENV`.
- Never commit `.env`, `data/`, or `logs/`. Prefer env vars (e.g., `RSS_STRATEGY`) over hardcoding.
- Validate external feed changes on a branch and include test evidence before merging.
