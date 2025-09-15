# Repository Guidelines

## Project Structure & Module Organization
- Root docs in `docs/` (plans/decisions) and `archived/` (reference). Shared assets in `shared/`; datasets in `data/`.
- Active module: `phase1-rss-monitoring/` (Python RSS monitor)
  - `data/` (SQLite `rss.db`), `templates/` (Flask UI), `strategies/` (CSV keyword sets), `scripts/`, `img/`, `logs/`.
  - Tests live alongside code (e.g., `test_analysis.py`).
- Future work lands in self-contained phase folders (e.g., `phase2-...`, `phase13-llm-enhancement/`). Avoid cross‑phase imports; keep each phase runnable in isolation.

## Build, Test, and Development Commands
- `cd phase1-rss-monitoring`
- `pip3 install -r requirements.txt` — install Python dependencies.
- `python3 setup.py` — initialize SQLite and import feeds.
- `RSS_STRATEGY=conservative python3 main.py` — process feeds and write to DB.
- `python3 web.py` — start UI at `http://localhost:5001`.
- `python3 test_analysis.py` — run detection logic tests.
- `python3 switch_strategy.py compare balanced aggressive` — compare keyword sets.
- Optional: `npm --prefix kanban run board:list` — task board helpers.

## Coding Style & Naming Conventions
- Python PEP 8; 4‑space indent. Use `snake_case` for files/functions and `PascalCase` for classes.
- Place strategy logic in `strategies/`; keep `templates/` minimal (no heavy logic).
- Logging: default `INFO`. For troubleshooting: `LOG_LEVEL=DEBUG python3 main.py` and `tail -f logs/rss_monitor.log`.

## Testing Guidelines
- Tests follow `test_*.py` naming and live with phase code.
- Keep tests fast and deterministic; cover new strategies and parsing rules.
- Run from the phase directory: `python3 test_analysis.py`.

## Commit & Pull Request Guidelines
- Commits use Conventional Commits (e.g., `feat(rss): add CSV strategies`).
- PRs include: clear description, linked issues, verification steps (commands + expected output), and screenshots for UI changes.
- Run all git operations from the repo root. Validate external feed changes on a branch and include test evidence.

## Security & Configuration Tips
- Copy `phase1-rss-monitoring/.env.example` to `.env`; set `SECRET_KEY` and `FLASK_ENV`.
- Never commit `.env`, `data/`, or `logs/`. Prefer env vars (e.g., `RSS_STRATEGY`) over hardcoding.

