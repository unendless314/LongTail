# Repository Guidelines

## Project Structure & Module Organization
Core source lives in `lib/` (`config.py`, `db.py`, `fetcher.py`, `logging_config.py`) with entry points in `main.py` (ingestion) and `web.py` (Flask UI). Declarative assets are under `templates/` and `static/`. Configuration stays in `config.yaml` plus environment secrets loaded from `.env`. Re-usable scripts live in `scripts/` (e.g., `init_db.py`, `schema.sql`). Test suites are stored in `tests/`, and runtime artifacts (`data/`, `logs/`) are gitignored.

## Build, Test, and Development Commands
Install Python dependencies with `pip install -r requirements.txt`. Bootstrap the SQLite schema using `python3 scripts/init_db.py`. Run the Telegram crawler with `python3 main.py`; launch the UI with `python3 web.py` (browser at http://localhost:5000). Execute the automated test suite via `pytest tests/ -v`, and generate coverage with `pytest tests/ --cov=lib --cov-report=term-missing`.

## Coding Style & Naming Conventions
Follow PEP 8 with 4-space indentation and `snake_case` for modules, functions, and variables. Prefer type hints and docstrings for new public functions. Keep logging through the shared `logging_config` helpers and avoid direct `print`. Configuration objects should load through `lib.config.load_config()` to ensure validation.

## Testing Guidelines
Use pytest for all new code, placing unit tests alongside existing modules in `tests/`. Mock external Telegram calls (Telethon) and file I/O to keep suites deterministic. Aim to cover database access paths (`lib.db`) and fetcher edge cases, adding fixtures under `tests/fixtures/` when needed. Run `pytest` before submitting changes and ensure coverage does not regress from CI baselines.

## Commit & Pull Request Guidelines
Adopt Conventional Commits (`feat:`, `fix:`, `chore:`) scoped to the affected module, e.g., `feat(fetcher): handle flood wait retries`. Reference related issues in the commit body. Pull requests should summarize intent, list testing evidence (commands run, screenshots for UI tweaks), and call out any migration steps such as schema updates.

## Security & Configuration Tips
Never commit `.env`, `data/`, or `logs/`. Populate `.env` from `.env.example`, supplying `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, and `TELEGRAM_PHONE`. Rotate API credentials if Telethon reports auth errors, and validate channel handles in `config.yaml` before deployment. When sharing logs, redact channel names and phone numbers.
