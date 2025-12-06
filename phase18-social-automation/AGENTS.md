# Repository Guidelines

## Project Structure & Module Organization
- Active phase: `phase18-social-automation/` (you are here) — Gemini API with web search automation. Keep phase self‑contained; avoid cross‑phase imports.
- Key dirs: `src/` (core pipeline), `config/` (YAML settings), `data/` (datasets, never commit), `logs/` (runtime output, gitignored), `tests/` (pytest suite), `docs/` (plans/decisions), `legacy/` (deprecated phases).
- Assets and prompts live in `prompts/`; helper scripts at repo root (e.g., `extract_json.py`).

## Build, Test, and Development Commands
- Install deps: `pip install -r requirements.txt`
- Run pipeline: `python main.py --config config/settings.yaml`
- Debug logging: `LOG_LEVEL=DEBUG python main.py --config config/settings.yaml`
- Run tests: `python -m pytest`
- Format check (if added locally): `python -m black src tests` and `python -m isort src tests`

## Coding Style & Naming Conventions
- Python, PEP 8, 4-space indent. Use `snake_case` for files/functions; `PascalCase` for classes.
- Prefer async/await for I/O; use `aiohttp`/`asyncio` patterns already present.
- Logging default `INFO`; structure messages for pipeline tracing. Avoid print.
- Configuration via `.env` + `python-dotenv`; never hardcode API keys.

## Testing Guidelines
- Framework: pytest; tests in `tests/` or alongside modules.
- Naming: test files `test_*.py`; use fixtures for sample data.
- Mock external HTTP/Gemini calls; integration tests should read from fixtures in `data/` but not modify them.
- Run `python -m pytest -q` before pushing; add targeted tests with each new feature or bug fix.

## Commit & Pull Request Guidelines
- Conventional Commits (e.g., `feat(phase18): add scheduler backoff`).
- Work on `master`; each phase is an isolated experiment. Do not touch other phases unless required.
- PR/hand-off notes should include: summary of changes, config/env requirements, test results, and any follow-up tasks. Add screenshots only if UI-related (rare here).

## Security & Configuration Tips
- Copy `config/.env.example` to `.env`; populate `GEMINI_API_KEY`, `OPENAI_API_KEY`, `LOG_LEVEL`.
- Never commit `.env`, `data/`, `logs/`, `processed/`, or `db/`.
- Implement retries with exponential backoff for external API calls; validate tokens and handle expiry.
- Keep shared secrets out of prompts and notebooks; review logs for sensitive leakage before sharing.
