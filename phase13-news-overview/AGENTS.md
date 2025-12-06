# Repository Guidelines

## Project Structure & Module Organization
- CLI entry: `main.py`; core logic in `src/` (`structure_extractor.py`, `overview_generator.py`, `api_processor.py`, helpers in `config.py`, `data_types.py`, `utils.py`).
- Config lives in `config/` with `settings.yaml` and prompt templates under `config/prompts/`.
- Data flow: place markdown inputs in `data/input/`; outputs (JSON/CSV/report) are written to date-stamped files in `data/output/`. Keep `test_data/` for fixtures only.
- Tests reside in `tests/`; product docs in `docs/`; transient logs in `logs/`.

## Build, Test, and Development Commands
- Install deps: `pip install -r requirements.txt`.
- Configure env: `cp .env.example .env` then set `OPENAI_API_KEY`.
- Run pipeline with defaults: `python3 main.py` (reads `data/input/`, writes `data/output/`).
- Common flags: `python3 main.py --extract-only --generate-csv --verbose`; override input dir: `python3 main.py custom_dir/`; custom config: `python3 main.py --config config/custom.yaml`.
- Tests: `python3 -m pytest tests/ -v`; module-specific: `python3 -m pytest tests/test_structure_extractor.py -v`.
- Debugging: `LOG_LEVEL=DEBUG python3 main.py` for verbose logs.

## Coding Style & Naming Conventions
- Python 3.9+; PEP 8 with 4-space indents; `snake_case` for functions/modules, `PascalCase` for classes.
- Prefer explicit type hints and small, single-responsibility functions. Keep CLI-facing strings in English unless user-facing copy requires zh-TW.
- Logging via standard `logging`; default INFO—avoid print. Do not hardcode API keys; read from `.env`.

## Testing Guidelines
- Framework: pytest. Mirror production paths using fixtures in `test_data/`.
- Mock external API calls (OpenAI) in unit tests; avoid hitting network.
- Add regression tests alongside new modules; name tests after target module (`test_<module>.py`) and group cases by behavior.

## Commit & Pull Request Guidelines
- Conventional commits, scoped to this phase, e.g., `feat(phase13): add csv overview toggle`.
- Ensure `python3 -m pytest` passes and note any skipped tests. Summarize behavior change and config impacts in PR description; link relevant docs in `docs/`.
- Never commit secrets or artifacts (`.env`, `data/output/`, `logs/`). Follow repo model: development changes only; root collaborator handles git operations at repo root.

## Security & Configuration Tips
- Required env vars: `OPENAI_API_KEY`; optional tuning via `config/settings.yaml` (`llm.model`, `processing.extract_only`, output filenames).
- Outputs are date-prefixed; clean old runs before large batches to avoid confusion.
- Handle YAML front matter strictly—ensure `summary` and `keywords` exist to pass validation. Inputs lacking required fields should be skipped, not fixed in code.
