# Repository Guidelines

## Project Structure & Module Organization
- Phase 16 lives here; other phases sit in sibling folders (`phase17-...` etc.) and should not be imported.
- Key folders: `lib/` core modules, `scripts/` setup helpers, `tests/` pytest suite, `raw-base/` source OPML, `db/` and `logs/` are gitignored runtime artifacts.
- Reference docs: `PRD.md`, `TECH_SPEC.md`, and `DESIGN_NOTES.md` at repo root; examples in `sample-*.yaml`.

## Build, Test, and Development Commands
- Install deps: `pip install -r requirements.txt` (use `requirements-dev.txt` for lint/test extras).
- Convert OPML to YAML: `python scripts/opml_to_yaml.py --input raw-base/RAW.opml --outdir .`.
- Init database: `python scripts/init_db.py --db db/rss.db --config-dir .` (creates tables from YAML).
- Run pipeline: `python main.py` (collects RSS URLs into SQLite).
- Tests: `python -m pytest` from repo root; target a file with `python -m pytest tests/test_x.py`.

## Coding Style & Naming Conventions
- Python 3.11+, PEP 8, 4-space indent. `snake_case` for modules/functions, `PascalCase` for classes.
- Prefer async/await for I/O (`aiohttp`, `asyncio.TaskGroup`); keep CPU work minimal in coroutines.
- Logging default INFO; bump with `LOG_LEVEL=DEBUG python main.py`. Avoid print; use structured log messages.

## Testing Guidelines
- Framework: pytest. Place tests in `tests/` mirroring module names.
- Mock network calls (e.g., RSS fetch) to keep runs deterministic; fixture data lives beside tests.
- Focus on: OPML→YAML parsing, DB schema/constraints, fetcher header handling (ETag/Last-Modified), dedup of URLs.

## Commit & Pull Request Guidelines
- Use Conventional Commits from repo root (handled by parent agent), e.g., `feat(phase16): add source dedup`.
- Keep changes self-contained to this phase; no cross-phase imports. Include brief description, test command run, and risk notes in PR body.

## Security & Configuration Tips
- Copy `.env.example` to `.env`; never commit `.env`, `db/`, `logs/`, `data/`, or `processed/`.
- Store API keys (e.g., `GEMINI_API_KEY`, `OPENAI_API_KEY`) in env vars only. Validate before use and handle missing keys gracefully.
- Use retry with backoff for external calls; disable a source via YAML (`enabled: false`) instead of deletion.
