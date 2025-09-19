# Repository Guidelines

## Project Structure & Module Organization
The `docs/` directory hosts active plans and specs, while long-term references live in `archived/` and shared assets in `shared/`. Datasets belong under `data/` (avoid versioning large artifacts). `phase1-rss-monitoring/` contains the production Python RSS monitor: data lives in `phase1-rss-monitoring/data/`, UI templates in `phase1-rss-monitoring/templates/`, keyword CSVs under `phase1-rss-monitoring/strategies/`, and helper scripts/logs in `phase1-rss-monitoring/scripts/` and `phase1-rss-monitoring/logs/`. Future phases (`phase2-…` through `phase6-…`) are placeholders; implement features within their phase directory without cross-phase imports.

## Build, Test, and Development Commands
- `cd phase1-rss-monitoring && pip3 install -r requirements.txt` — install Python dependencies.
- `cd phase1-rss-monitoring && python3 setup.py` — bootstrap the SQLite `rss.db` and seed feeds.
- `cd phase1-rss-monitoring && RSS_STRATEGY=conservative python3 main.py` — run the ingestion pipeline and persist results.
- `cd phase1-rss-monitoring && python3 web.py` — launch the Flask UI at http://localhost:5001.
- `cd phase1-rss-monitoring && python3 switch_strategy.py compare balanced aggressive` — compare keyword coverage across strategies.
- `npm --prefix kanban run board:list` — view the task board helpers (optional).

## Coding Style & Naming Conventions
Follow PEP 8 with 4-space indents and `snake_case` for modules, functions, and files; use `PascalCase` for classes. Keep strategy logic confined to `strategies/` modules and leave `templates/` almost logic-free. Prefer descriptive logging at `INFO`; elevate to `LOG_LEVEL=DEBUG` when diagnosing runs. Write concise comments only where the intent is non-obvious.

## Testing Guidelines
Tests reside beside the phase code and use `test_*.py` names (e.g., `test_analysis.py`). Use deterministic fixtures and keep suites fast. Add coverage for new parsing rules or strategies before merging. Run the suite from the repository root with `cd phase1-rss-monitoring && python3 test_analysis.py`, and record results in PR descriptions.

## Commit & Pull Request Guidelines
Adopt Conventional Commits such as `feat(rss): add CSV strategies` or `fix(ui): handle empty feeds`, with each commit focused on a single concern. PRs should describe intent, link issues, list verification commands with expected outcomes, and include UI screenshots when templates change. Confirm that datasets, logs, and environment files are excluded before requesting review.

## Security & Configuration Tips
Copy `phase1-rss-monitoring/.env.example` to `.env`, then set `SECRET_KEY`, `FLASK_ENV`, and other environment-driven settings (`RSS_STRATEGY`, `LOG_LEVEL`). Never commit `.env`, `data/`, or `logs/`; rely on environment variables instead of hardcoding secrets. Validate external feed changes on feature branches and capture evidence (test runs or notes) prior to merging.
