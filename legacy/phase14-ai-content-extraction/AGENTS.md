# Repository Guidelines

## Project Structure & Module Organization
- `src/` — Python source. Current: `url_loader.py`, `config_manager.py`, `gemini_client.py`, `content_processor.py`, `error_logger.py`, `logging_utils.py`, `utils.py`. Entry: `main.py` at repo root (see `docs/MODULE_ARCHITECTURE.md`).
- `docs/` — Product/design docs (`PRD.md`, `DATA_FLOW_DESIGN.md`, `MODULE_ARCHITECTURE.md`). Keep these updated with code changes.
- `config/` — Prompts and settings. Current: `settings.yaml`, `prompts/default.txt`（可在 `prompts/*` 擴展）。
- `data/` — Runtime I/O: `input/`, `output/`, `logs/`. Not for source; avoid committing generated artifacts.

## Build, Test, and Development Commands
- `pip3 install -r requirements.txt` — Install Python dependencies.
- `cp .env.example .env` — Create local env; set `GEMINI_API_KEY` and `DB_PATH`.
- `python3 main.py` — Run end‑to‑end with defaults. Examples:
  - `python3 main.py --config config/custom_settings.yaml`
  - `python3 main.py --limit 50 --result relevant,uncertain`
- Quick DB smoke check (REPL): `from src.url_loader import URLLoader;\nwith URLLoader(db_path="…") as l: print(len(l.query_sample("relevant", 5)))`

## Coding Style & Naming Conventions
- Python PEP 8; 4‑space indent.
- Naming: `snake_case` for files/functions, `PascalCase` for classes.
- Structure: keep modules small and focused; API calls in `gemini_client`, I/O paths via config; avoid circular imports.
- Logging: default `INFO`; allow `LOG_LEVEL` env override.

## Testing Guidelines
- Add unit tests under `tests/` named `test_*.py`. Keep fast and deterministic.
- Prefer `pytest`; if used, add to `requirements.txt`. Run with `pytest -q`.
- Use an in‑memory or fixture SQLite DB for tests; do not hit real APIs.

## Commit & Pull Request Guidelines
- Conventional Commits (examples): `feat(processor): add YAML frontmatter writer`, `fix(sqlite): handle NULL published dates`.
- PRs include: clear description, linked issues, verification steps (commands + expected output snippet), and samples of generated Markdown (if applicable). Note any config changes.

## Security & Configuration Tips
- Never commit `.env`, `data/`, or generated outputs. Use env vars (`GEMINI_API_KEY`, `DB_PATH`).
- Respect API limits; implement timeouts/retries per `docs/DATA_FLOW_DESIGN.md`.
- Validate schema assumptions before queries; fail fast with clear errors.
