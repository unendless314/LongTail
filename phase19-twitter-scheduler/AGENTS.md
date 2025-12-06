# Repository Guidelines

## Project Structure & Module Organization
- Active phases live at the repo root: `phase16-url-collection/`, `phase17-llm-screening/`, `phase18-social-automation/`, `phase19-twitter-scheduler/`, `phase20-threads-api/`, `phase21-threads-scheduler/`. Legacy work is under `legacy/`; shared assets in `shared/`; datasets in `data/`.
- Each phase is self-contained. Avoid cross-phase imports or shared state. Phase 19 code and tests stay inside `phase19-twitter-scheduler/`.
- Docs live in `docs/`; deprecated artifacts in `legacy/`; keep new plans and decisions in the phase folder.

## Build, Test, and Development Commands
- Install deps: `pip install -r requirements.txt` (run inside `phase19-twitter-scheduler/`).
- Run scheduler: `python3 main.py` (uses `.env` for API keys and logging level).
- Tests: `python -m pytest` or target a file, e.g., `python -m pytest tests/test_scheduler.py`.
- Debug logging: `LOG_LEVEL=DEBUG python3 main.py` for verbose output.

## Coding Style & Naming Conventions
- Python, PEP 8, 4-space indents. `snake_case` for modules/functions, `PascalCase` for classes.
- Prefer async/await for I/O; use `asyncio`/`aiohttp` patterns already present.
- Keep functions small; add brief comments only where logic is non-obvious.
- Environment values via `.env` and `python-dotenv`; never hardcode keys.

## Testing Guidelines
- Framework: pytest. Place tests in `tests/` or alongside modules with `test_*.py` naming.
- Mock external HTTP/Twitter/Gemini calls; no live API hits in tests.
- Add fixtures for sample payloads and cover failure paths (rate limits, network errors).

## Commit & Pull Request Guidelines
- Commit messages: Conventional Commits, e.g., `feat(phase19): add posting retry logic` or `fix(phase19): handle 429 backoff`.
- Keep commits scoped to a single concern; do not mix formatting-only changes with logic.
- PRs (handled by root maintainer): include summary, linked issue/phase note, test results (`pytest` output), and screenshots/log snippets if behavior changes.

## Security & Configuration Tips
- Copy `.env.example` to `.env`; set `GEMINI_API_KEY`, `OPENAI_API_KEY`, and logging level. Do not commit `.env`, `data/`, `logs/`, `processed/`, or `db/`.
- Validate tokens and handle expiration; include retry with exponential backoff for API calls.
- Log requests and costs at `INFO`; escalate sensitive details only when needed.

## Development Workflow Notes
- Favor iterative changes per phase; avoid refactoring other phases when working here.
- If uncertain about shared decisions, check `docs/` first, then add a short decision note in this phase.
