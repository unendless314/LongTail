# Repository Guidelines

## Project Structure & Module Organization
- Source: `src/` organized by module: `input/`, `crawl/`, `llm/`, `storage/`, `coordinator/`, `analytics/`. Entry point: `src/main.py`.
- Data outputs: `data/` (`output/raw`, `output/processed`, `logs/`, `analytics/`). Do not commit runtime data.
- Docs: `docs/` (PRD, architecture, reference). Prompts in `prompts/`. Tests live in `tests/`.

## Build, Test, and Development Commands
- Install: `pip install -r requirements.txt`.
- Configure: `cp .env.example .env` and set `DB_PATH`, `LLM_PROVIDER`, `OPENAI_API_KEY`/`ANTHROPIC_API_KEY`.
- Run: `python src/main.py --confidence high [--dry-run] [--limit N]`.
- Tests (planned): `pytest -q` and coverage via `pytest --cov=src/`.

## Coding Style & Naming Conventions
- Python PEP 8, 4‑space indent; type hints required for public methods.
- Naming: `snake_case` for functions/files, `PascalCase` for classes, constants in `UPPER_SNAKE`.
- Structure: one module per responsibility (reader/crawler/llm/storage). Avoid cross‑layer imports upward.
- Logging: use `logging` with level from `LOG_LEVEL` (default INFO); no bare prints in library code.

## Commit & Pull Request Guidelines
- Commits: Conventional Commits (e.g., `feat(crawl): add JS rendering flag`).
- PRs: clear scope, linked issues, steps to verify (commands + expected output), and logs/screenshots for behavior.
- Git flow: run git from repo root; no committing generated data or secrets.

## Security & Configuration Tips
- Never commit `.env`, `data/`, or `logs/`. Prefer env vars and `.env.example`.
- Validate external‑service changes on a branch and attach test evidence.
