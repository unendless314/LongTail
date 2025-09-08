# Repository Guidelines

## Project Structure & Module Organization
- `src/` — application code
  - `crawl/` (web crawler, retry handling), `input/` (SQLite/CSV readers), `storage/` (raw/processed/event/progress/analytics stores), `llm/` (API client, prompts, parsers), `coordinator/`, `analytics/`.
  - Top-level modules: `config.py`, `models.py`, `errors.py`, `main.py`.
- `tests/` — Pytest suite mirroring `src/` (e.g., `tests/crawl/test_web_crawler.py`).
- `docs/` — architecture, roadmap, implementation refs; `reference/` — reference notes.
- `prompts/` — LLM prompts. `data/` — runtime DB and outputs (gitignored).
- Root: `requirements.txt`, `pytest.ini`, `.env.example`.

## Build, Test, and Development Commands
- Setup: `python -m venv .venv && source .venv/bin/activate`
- Install: `pip install -r requirements.txt`
- Configure env: `cp .env.example .env` (set at least one key: `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`).
- Run crawler: `python src/main.py --confidence high --limit 10` (add `--dry-run` to validate config only).
- Run tests: `pytest` (markers available: `-m unit` or `-m integration`).

## Coding Style & Naming Conventions
- Python, PEP 8, 4‑space indent.
- Naming: `snake_case` functions/files, `PascalCase` classes, `UPPER_SNAKE_CASE` constants.
- Keep modules cohesive; place I/O at edges; prefer dependency injection for testability.
- Logging via `Config.setup_logging()`; default `LOG_LEVEL=INFO` (use `DEBUG` for troubleshooting).

## Testing Guidelines
- Framework: Pytest (see `pytest.ini`).
- Location/naming: files as `tests/test_*.py`, mirroring `src/` packages.
- Style: fast, deterministic unit tests; isolate I/O with fakes; add integration tests where useful.
- Run subsets: `pytest -m unit` or `pytest -k web_crawler`.

## Commit & Pull Request Guidelines
- Use Conventional Commits: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`.
- Scopes reflect packages, e.g., `feat(crawl): add exponential backoff` or `fix(storage): handle missing directory`.
- PRs include: clear description, linked issues, verification steps (commands + expected output), and test evidence. Screenshots for output diffs when applicable.

## Security & Configuration Tips
- Do not commit `.env`, `data/`, or `logs/` (already gitignored). Prefer env vars over hardcoding.
- Key config in `src/config.py`: `DB_PATH`, `OUTPUT_*`, `CRAWL_TIMEOUT`, `CRAWL_JAVASCRIPT`, `LLM_PROVIDER`, `LLM_MODEL`.
- At least one LLM key is required; DB path must exist unless `--dry-run`.
- Prompts live in `prompts/`; select via `DEFAULT_PROMPT` or CLI as applicable.

