# Repository Guidelines

## Project Structure & Module Organization
- Root: `docs/` (plans/specs), `archived/` (reference), `shared/`, `data/`.
- Phases: `phase1-rss-monitoring/` (RSS monitor + Flask UI), `phase2-…` to `phase6-…` as self‑contained modules.
- Phase 1: `data/` (SQLite `rss.db`), `templates/`, `strategies/`, `scripts/`, `img/`, `logs/`.
- Phase 6: `src/` (core processing), `config/`, `data/{input,output,logs,checkpoints}`, `tests/`, `references/`, `kanban/`.
  - New: `src/luigi_tasks/` (Luigi workflow tasks) and `luigi_runner.py` (CLI wrapper)

## Build, Test, and Development Commands
```bash
# Phase 1
cd phase1-rss-monitoring
pip3 install -r requirements.txt
python3 setup.py && python3 main.py         # process feeds → SQLite
python3 web.py                               # UI http://localhost:5001
python3 test_analysis.py                     # unit tests

# Phase 6
cd phase6-integration
pip install -r requirements.txt
cp .env.example .env                         # set OPENAI_API_KEY
pytest -v                                    # run tests

# E2E smoke test (Mock AI, no API calls). Writes outputs to data/output/
python run.py --input data/input/examples/sample_articles.csv --dry-run --format json

# Luigi tasks via convenience runner (LocalScheduler)
python luigi_runner.py step1    --input data/input/examples/sample_articles.csv --dry-run
python luigi_runner.py step2    --input data/input/examples/sample_articles.csv --dry-run
python luigi_runner.py step3    --input data/input/examples/sample_articles.csv --dry-run
python luigi_runner.py pipeline --input data/input/examples/sample_articles.csv --dry-run

# Luigi scheduler UI (optional)
luigid --port 8082 --background              # Luigi scheduler (optional)
```

## Coding Style & Naming Conventions
- Python: PEP 8, 4‑space indent; `snake_case` for files/functions, `PascalCase` for classes.
- Tests: `test_*.py` near code (e.g., `tests/test_exporter.py`).
- Tools: run `black .`, `flake8 .`, and `mypy src/` before PRs.

## Testing Guidelines
- Framework: `pytest` with fast, deterministic tests; prefer fixtures under `data/input/examples/`.
- Scope: add unit tests for changed modules; keep I/O and network mocked; E2E uses `--dry-run` with Mock AI.
- Naming: `test_<module>.py`, functions `test_<behavior>()`.

Notes:
- `run.py --dry-run` runs an integrated E2E smoke test (Step 0→1→3→Export) using Mock AI. It validates the flow and emits output files under `data/output/`.
- JSONL inputs are planned but not yet implemented (JSONLDataSource pending). Use CSV inputs (e.g., `data/input/examples/sample_articles.csv`) for now.

## Commit & Pull Request Guidelines
- Commits: Conventional Commits (e.g., `feat(rss): add CSV strategies`, `fix(core): handle encoding fallback`).
- PRs: clear description, linked issues, repro steps/commands, and screenshots for UI changes; note expected outputs (paths and formats).
- Verification: ensure `pytest` passes; for Phase 6 include generated `data/output/*` and `cost_report*.json` paths in PR body.

## Security & Configuration Tips
- Never commit `.env`, `data/`, or `logs/`. Copy `*.env.example` and set `OPENAI_API_KEY`, `FLASK_ENV`, etc.
- Prefer env vars (e.g., `RSS_STRATEGY`, Phase 6 `--budget`, `--mode`) over hardcoding.
- When no API key is present, Phase 6 falls back to mock AI; use `--dry-run` during development.
