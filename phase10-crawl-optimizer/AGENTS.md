# Repository Guidelines

## Project Structure & Module Organization
- Phase 10 focus: Crawl4AI filtering optimizer (Python CLI).
- Key files: `crawl_test.py` (runner), `filter_config.py` (tuning params), `sqlite_reader.py` (reads Phase 8 DB), `models.py` (data types).
- Folders: `results/` (outputs: `raw/`, `filtered/`), `docs/` (guides), `selector_versions/` (design notes).
- Configuration: `.env.example` → `.env` with `DB_PATH=/path/to/phase8/data/index.db` and optional `LOG_LEVEL`/`CRAWLER_*`.

## Build, Test, and Development Commands
- `pip3 install -r requirements.txt` — install dependencies.
- `cp .env.example .env` — create local env; set `DB_PATH`.
- `python3 crawl_test.py --sample 5` — random A/B crawl (raw vs filtered).
- `python3 crawl_test.py --id 123` — deterministic single-ID test.
- `bash quick_start.sh` — quick sanity checks and usage tips.
- Compare outputs: `diff results/raw/123_x.md results/filtered/123_x.md`.

## Coding Style & Naming Conventions
- Python 3.10+; PEP 8; 4-space indent.
- Naming: `snake_case` for files/functions; `PascalCase` for classes.
- Keep modules small; avoid heavy frameworks. Prefer explicit functions over implicit globals.
- Logging defaults to `INFO`; use `LOG_LEVEL=DEBUG python3 crawl_test.py --sample 3` for troubleshooting.

## Testing Guidelines
- No formal test suite yet; validate via CLI runs.
- Prefer reproducible tests with `--id` and inspect `results/raw/` vs `results/filtered/`.
- Document observed behavior and parameter changes in PRs. If adding tests, place under `tests/` and use `pytest` (optional).

## Commit & Pull Request Guidelines
- Conventional Commits (seen in history): e.g., `feat(phase10): optimize selector priority`, `fix: handle missing DB`.
- PRs include: clear description, linked issues, verification steps (commands + expected output), and sample diffs from `results/`.
- Run `--sample` and at least one `--id` case before requesting review.

## Security & Configuration Tips
- Do not commit `.env` or large artifacts in `results/`. Share minimal samples if necessary.
- Use env vars over hardcoding (`DB_PATH`, `CRAWLER_*`, `LOG_LEVEL`).
- Validate changes on a feature branch and attach evidence (logs, diffs) in the PR.

