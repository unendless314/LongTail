# Repository Guidelines

## Project Structure & Module Organization
- Root docs: `docs/` (plans, decisions), `archived/` (reference). Shared assets in `shared/`; datasets in `data/`.
- Active code: `phase1-rss-monitoring/` (Python RSS monitor)
  - `data/` (SQLite `rss.db`), `templates/` (Flask UI), `strategies/` (CSV keyword sets), `scripts/`, `img/`, `logs/` (runtime).
  - Tests live with phase code (e.g., `test_analysis.py`).
- Upcoming modules: `phase2-…` to `phase6-…` are placeholders. Keep each phase self‑contained; avoid cross‑phase imports.

## Build, Test, and Development Commands
- Install deps: `cd phase1-rss-monitoring && pip3 install -r requirements.txt`
- Init DB + import feeds: `python3 setup.py`
- Run processor: `RSS_STRATEGY=conservative python3 main.py` (set `LOG_LEVEL=DEBUG` for verbose logs; tail with `tail -f logs/rss_monitor.log`)
- Start UI: `python3 web.py` → http://localhost:5001
- Run tests: `python3 test_analysis.py`
- Compare strategies: `python3 switch_strategy.py compare balanced aggressive`
- Optional: `npm --prefix kanban run board:list` (task board helpers)

## Coding Style & Naming Conventions
- Python PEP 8; 4‑space indent.
- Names: `snake_case` for files/functions; `PascalCase` for classes.
- Place strategy logic in `strategies/`; keep `templates/` minimal (no heavy logic).
- Default logging `INFO`; prefer env vars (e.g., `RSS_STRATEGY`, `LOG_LEVEL`) over hardcoding.

## Testing Guidelines
- Tests use simple Python runners; keep fast and deterministic.
- Naming: `test_*.py` beside the code under test.
- Run from phase dir: `python3 test_analysis.py`. Add cases for new strategies and parsing rules.

## Commit & Pull Request Guidelines
- Commits: Conventional Commits (e.g., `feat(rss): add CSV strategies`).
- PRs: clear description, linked issues, verification steps (commands + expected output), and screenshots for UI changes.
- Git flow: run all git operations from repo root; do not commit/push inside phase subdirectories.

## Security & Configuration Tips
- Copy `phase1-rss-monitoring/.env.example` to `.env`; set `SECRET_KEY` and `FLASK_ENV`.
- Never commit `.env`, `data/`, or `logs/`.
- Validate external feed changes on a branch; include test evidence before merging.

