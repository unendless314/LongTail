# Repository Guidelines

## Project Structure & Module Organization
- Monorepo root holds phases 16‑21; this folder is **phase22-pipeline-orchestrator** and stays self-contained.  
- Key files: `main.py` (orchestrator), `utils.py` (clean-up helpers), `README.md` (workflow), `REQUIREMENTS.md` (deps).  
- Upstream phase paths are relative (e.g., `../phase16-url-collection`, `../phase15-chatgpt-scraping`). Avoid cross-imports; interact via CLI commands and file moves only.

## Build, Test, and Development Commands
- Create venv (recommended): `python3 -m venv .venv && source .venv/bin/activate`.  
- Install deps: `pip install -r requirements.txt` (minimal set for orchestration).  
- Run pipeline: `python3 main.py` (executes Phase 16 → 17 → 15 → 13, then interactive selection → Phase 18 handoff).  
- Dry-run a single phase manually if debugging, e.g. `cd ../phase16-url-collection && python3 main.py`.  
- No makefile; keep commands simple and reproducible in docs or scripts.

## Coding Style & Naming Conventions
- Python 3.11+, PEP 8, 4-space indents; `snake_case` for functions/files, `PascalCase` for classes.  
- Prefer async/await for I/O; keep CLI entrypoints synchronous for clarity.  
- Logging default INFO; allow `LOG_LEVEL=DEBUG python3 main.py` for verbose output.  
- Paths are ASCII; avoid hardcoded secrets. Keep relative paths readable and commented when non-obvious.

## Testing Guidelines
- Pytest is the expected framework if tests are added; place under `tests/`.  
- Mock external phase commands and filesystem side effects.  
- For quick verification, run the pipeline on a tiny fixture set and confirm cleanup/move steps via logs.

## Commit & Pull Request Guidelines
- Use Conventional Commits, e.g., `feat(phase22): add selection prompt` or `fix(utils): handle empty dir`.  
- Keep changes scoped to this phase; do not modify upstream phases without explicit coordination.  
- PR/merge notes should include: what changed, how to run/verify (`python3 main.py`), and any risks to cross-phase file paths. Screenshots not required; paste log snippets when relevant.

## Security & Configuration Tips
- Never commit `.env`, `data/`, `logs/`, or any API keys. Load keys via environment variables; use `python-dotenv` only locally.  
- Validate that upstream phase outputs exist before deleting/moving; fail fast with clear errors.  
- When adding automation steps, include retries/backoff for external API calls and keep per-call costs visible in logs.

## Architecture Overview
- Orchestrator order is fixed: Phase16 (URL) → Phase17 (screen) → Phase15 (scrape) → Phase13 (overview) → user selection → Phase18 (social).  
- `utils.clean_directory` is the shared helper for deterministic cleanup; reuse instead of ad-hoc `rm`.  
- File naming assumption: `{article_id}_{title}.md`; keep this invariant to align with `overview.json` mapping.
