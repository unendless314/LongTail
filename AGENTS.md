# Repository Guidelines

## Project Structure & Module Organization
- Root docs: `docs/` (plans, decisions) and `archived/` (reference). Shared assets live in `shared/`; datasets in `data/`.
- Active code: `phase1-rss-monitoring/` (Python RSS monitor). Key folders: `data/` (SQLite `rss.db`), `templates/` (Flask UI), `strategies/` (CSV keyword sets), `scripts/`, `img/`, `logs/` (runtime). Tests: `test_analysis.py`.
- Upcoming phases: `phase2-…` to `phase6-…` are placeholders for later modules; keep each phase self-contained.

## Build, Test, and Development Commands
From Phase 1 directory:
```bash
cd phase1-rss-monitoring
pip3 install -r requirements.txt      # Install Python deps
python3 setup.py                      # Initialize DB + import feeds
python3 main.py                       # Process feeds; write to SQLite
python3 web.py                        # Start UI at http://localhost:5001
python3 test_analysis.py              # Run detection logic tests
RSS_STRATEGY=conservative python3 main.py   # Use specific strategy
python3 switch_strategy.py compare balanced aggressive
# Optional task board helpers:
npm --prefix kanban run board:list
```

## Coding Style & Naming Conventions
- Python: PEP 8; 4-space indent; `snake_case` for files/functions, `PascalCase` for classes.
- Tests: name as `test_*.py` (e.g., `test_analysis.py`). Keep fast, deterministic.
- Modules: place strategy logic in `strategies/`; web views in `templates/` with minimal inline logic.
- Logging: default `INFO`; use `config.LOG_LEVEL = "DEBUG"` when troubleshooting.

## Testing Guidelines
- Unit tests: `python3 test_analysis.py`.
- Add new tests alongside Phase 1 code using the `test_*.py` pattern.
- Debugging: set `LOG_LEVEL=DEBUG`, run `python3 main.py`, and `tail -f logs/rss_monitor.log` to inspect parsing/cleaning.

## Commit & Pull Request Guidelines
- Commit style: use Conventional Commits (e.g., `feat(rss): add CSV strategies`). Keep changes focused and scoped to a phase.
- PRs should include: clear description, linked issues, steps to verify (commands and expected output), and screenshots for UI changes.
- Git flow: run all git operations from repo root. Do not `git commit/push` inside phase subdirectories (root handles VCS actions).

## Security & Configuration Tips
- Copy `phase1-rss-monitoring/.env.example` to `.env`; set `SECRET_KEY` and `FLASK_ENV`. Never commit `.env`, `data/`, or `logs/`.
- Configure behavior via env vars (e.g., `RSS_STRATEGY`) rather than hardcoding.
- Validate external feed changes in a branch and include test evidence before merging.

