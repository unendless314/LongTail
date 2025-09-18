# Repository Guidelines

## Project Structure & Module Organization
- Root docs live in `docs/` (active plans) and `archived/` (historical references); shared assets stay in `shared/`, while large datasets belong in `data/`.
- Phase 1 code sits in `phase1-rss-monitoring/` with `strategies/` for keyword CSVs, `templates/` for the Flask UI, `scripts/` for helpers, and `data/rss.db` generated at runtime; tests reside alongside code (e.g., `phase1-rss-monitoring/test_analysis.py`).
- Future modules (`phase2-…` through `phase6-…`) are placeholders—keep each phase self-contained and avoid cross-phase imports or shared state.

## Build, Test, and Development Commands
- `pip3 install -r requirements.txt` inside `phase1-rss-monitoring/` installs Python dependencies.
- `python3 setup.py` seeds the SQLite database and loads RSS feeds.
- `RSS_STRATEGY=conservative python3 main.py` processes feeds; swap the strategy name (`balanced`, `aggressive`, etc.) as required.
- `python3 web.py` runs the Flask dashboard at http://localhost:5001.
- `python3 switch_strategy.py compare balanced aggressive` compares keyword sets.
- Optional: `npm --prefix kanban run board:list` surfaces the task board in the terminal.

## Coding Style & Naming Conventions
- Follow PEP 8, four-space indentation, `snake_case` for modules/functions, and `PascalCase` for classes.
- Keep strategy logic within `strategies/` and minimize logic in Jinja templates.
- Default logging level is `INFO`; raise to `DEBUG` temporarily via `LOG_LEVEL=DEBUG`.

## Testing Guidelines
- Place fast, deterministic tests next to their phase code (e.g., `phase1-rss-monitoring/test_analysis.py`).
- Run tests with `python3 test_analysis.py`; add coverage for new strategies, parsing rules, and bug fixes.

## Commit & Pull Request Guidelines
- Use Conventional Commits (e.g., `feat(rss): add CSV strategies`).
- PRs must describe changes, link issues, list verification commands with expected output, and include screenshots for UI updates.
- Perform Git operations from the repository root and never commit `.env`, generated `data/`, or `logs/` artifacts.

## Security & Configuration Tips
- Copy `phase1-rss-monitoring/.env.example` to `.env`, customize `SECRET_KEY`, and prefer env vars such as `RSS_STRATEGY` over hardcoded values.
- Validate external feed or strategy changes on a branch and provide test evidence before merging.
