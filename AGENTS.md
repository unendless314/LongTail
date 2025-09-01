# Repository Guidelines

## Project Structure & Module Organization
- Root docs: `docs/` (plans, decisions) and `archived/` (reference). Shared assets in `shared/`; datasets in `data/`.
- Active code: `phase1-rss-monitoring/` (Python RSS monitor)
  - `data/` (SQLite `rss.db`), `templates/` (Flask UI), `strategies/` (CSV keyword sets), `scripts/`, `img/`, `logs/` (runtime).
  - Tests: `test_analysis.py`.
- Upcoming modules: `phase2-…` to `phase6-…` are placeholders. Keep each phase self‑contained; avoid cross‑phase imports.

## Build, Test, and Development Commands
From Phase 1:
- `cd phase1-rss-monitoring`
- `pip3 install -r requirements.txt` — install Python dependencies.
- `python3 setup.py` — initialize SQLite and import feeds.
- `python3 main.py` — process feeds and write to DB. Use a strategy: `RSS_STRATEGY=conservative python3 main.py`.
- `python3 web.py` — start UI at http://localhost:5001.
- `python3 test_analysis.py` — run detection logic tests.
- `python3 switch_strategy.py compare balanced aggressive` — compare keyword sets.
- Optional: `npm --prefix kanban run board:list` — task board helpers.

## Coding Style & Naming Conventions
- Python PEP 8; 4‑space indent. `snake_case` for files/functions; `PascalCase` for classes.
- Place strategy logic in `strategies/`; keep `templates/` minimal (no heavy logic).
- Logging default: `INFO`. For troubleshooting: `LOG_LEVEL=DEBUG python3 main.py` and `tail -f logs/rss_monitor.log`.

## Testing Guidelines
- Tests live with phase code and follow `test_*.py` naming (e.g., `test_analysis.py`).
- Keep tests fast and deterministic; cover new strategies and parsing rules.
- Run: `python3 test_analysis.py` from `phase1-rss-monitoring/`.

## Commit & Pull Request Guidelines
- Commits use Conventional Commits (e.g., `feat(rss): add CSV strategies`).
- PRs include: clear description, linked issues, verification steps (commands + expected output), and screenshots for UI changes.
- Git flow: run all git operations from repo root. Do not commit/push inside phase subdirectories.

## Security & Configuration Tips
- Copy `phase1-rss-monitoring/.env.example` to `.env`; set `SECRET_KEY` and `FLASK_ENV`.
- Never commit `.env`, `data/`, or `logs/`. Prefer env vars (e.g., `RSS_STRATEGY`) over hardcoding.
- Validate external feed changes on a branch and include test evidence before merging.

