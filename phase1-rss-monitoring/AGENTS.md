# Repository Guidelines

## Project Structure & Module Organization
- Root docs: `README.md` (usage), `CLAUDE.md` (dev setup), `MVP_SPEC.md` (current design), `kanban/docs/BOARD.md` (tasks). Archive: `docs/archive/` (TECHNICAL_SPEC, INTEGRATION, etc.).
- Assets: `img/`, `RAW.opml` (600+ feeds), `Full_List`.
- Scripts: `scripts/opml2Text.py` (extract feed titles/URLs from OPML).
- Planned modules (see `MVP_SPEC.md`): `setup.py`, `main.py`, `web.py`, plus `data/rss.db`, `templates/`, logs under `logs/`.

## Build, Test, and Development Commands
- Environment: macOS, Python 3.10+ (recommend virtualenv).
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install feedparser flask

# OPML utility
python scripts/opml2Text.py > feeds.txt

# Pipeline (when implemented)
python main.py --setup
python main.py
python web/dashboard.py
launchctl load services/com.rss.monitor.plist
```

## Coding Style & Naming Conventions
- Python: PEP 8, 4-space indents; `snake_case` for functions/vars, `PascalCase` classes, `UPPER_SNAKE_CASE` constants; modules `lowercase_with_underscores`.
- Formatting/linting (recommended):
```bash
black .
ruff .
```
- Data outputs (JSON/CSV): use `snake_case` keys; timestamps in ISO 8601 UTC.

## Testing Guidelines
- Framework: `pytest`; place tests in `tests/` mirroring modules; files named `test_*.py`.
- Coverage goal: 80%+ for core modules (`rss_processor`, `project_detector`).
```bash
pytest -q
pytest --cov=.
```

## Commit & Pull Request Guidelines
- Commits: follow Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`). Keep messages imperative and scoped.
- PRs: clear description, linked issues, before/after samples of outputs (JSON/CSV) or dashboard screenshots, and updated tests. Ensure formatting/lint passes.

## Security & Configuration Tips
- Do not commit local databases under `data/` or secrets; add to `.gitignore` if created.
- Store settings in `config.py` (see `MVP_SPEC.md`). Simple configuration for MVP version.
