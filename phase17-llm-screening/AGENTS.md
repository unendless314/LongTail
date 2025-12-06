# Repository Guidelines

## Project Structure & Module Organization
- Active phase: `phase17-llm-screening/` (LLM content filtering). Other active phases live alongside but stay self-contained; avoid cross-phase imports.
- Key dirs here: `src/` (core pipeline code), `config/` (YAML/ENV templates), `docs/` (plans/decisions), `logs/` (runtime output, ignore in VCS), tests in repo root as `test_*.py`.
- Shared assets live in `shared/` (if needed) and datasets in `data/`—neither should be committed.

## Build, Test, and Development Commands
- `pip install -r requirements.txt` — install Python deps.
- `python main.py` — run screening pipeline with default config.
- `LOG_LEVEL=DEBUG python main.py` — verbose diagnostics.
- `python -m pytest` — run full test suite; use `python -m pytest test_components.py` for a single file.

## Coding Style & Naming Conventions
- Python 3, PEP 8, 4-space indent. `snake_case` for files/functions, `PascalCase` for classes.
- Prefer async/await for I/O (use `asyncio`/`aiohttp` where applicable).
- Load env via `.env` using `python-dotenv`; never hardcode secrets.
- Logging defaults to INFO; structure logs where possible.

## Testing Guidelines
- Framework: pytest with mocks for external APIs.
- Place tests in root alongside code (`test_*.py`). Mirror module names.
- Add fixtures for sample payloads; keep network calls mocked to stay deterministic.
- Run `python -m pytest` before handing off; include new tests for regressions.

## Commit & Pull Request Guidelines
- Conventional Commits (e.g., `feat(phase17): add screening thresholds`).
- Subdirectory agents write code only; the root-level Claude handles git add/commit/push. Signal when “ready to commit.”
- PR/hand-off notes: describe changes, configs touched, new commands, and testing performed; include screenshots if UI-related (rare here).

## Security & Configuration Tips
- Copy `.env.example` to `.env`; store keys like `GEMINI_API_KEY`, `OPENAI_API_KEY`, `LOG_LEVEL`. Never commit `.env`, `data/`, `logs/`, `processed/`, or `db/`.
- Implement retry with backoff for API calls; validate token expiry for any external service.
- Keep architecture experiments isolated to the phase; prefer new phases over extending legacy code.
