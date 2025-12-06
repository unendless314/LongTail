# Repository Guidelines

## Project Structure & Module Organization
- Phase 15 ChatGPT content extraction; all code lives here, no cross-phase imports.
- Key dirs: `src/` (core modules), `config/` (YAML + prompt templates), `tests/` (pytest), `data/output/` (markdown + logs), `docs/` (tech/PRD), `config/settings.yaml` (defaults).
- Entry point: `main.py`. Outputs Markdown with YAML frontmatter into `data/output/markdown/`.

## Build, Test, and Development Commands
- Install deps: `pip install -r requirements.txt`.
- Run pipeline (defaults from config/settings.yaml): `python3 main.py`.
- Useful flags: `--limit 10`, `--url <single_url>`, `--sample 5`, `--dry-run`, `--stats-only`, `--config config/custom.yaml`, `--log-level DEBUG`.
- Tests: `python -m pytest` (runs `tests/`); target a file with `python -m pytest tests/test_content_processor.py`.

## Coding Style & Naming Conventions
- Python, PEP 8, 4-space indent; `snake_case` for modules/functions/vars; `PascalCase` for classes.
- Prefer async/await for I/O; keep logging via `logging_utils` at INFO by default.
- No secrets in code; configure via `.env` loaded by `python-dotenv`.

## Testing Guidelines
- Framework: pytest with mocking for network/API calls; avoid hitting real OpenAI/Gemini.
- Place new tests in `tests/`; mirror module names (`test_chatgpt_client.py`, etc.).
- Validate: markdown output exists, YAML frontmatter present, retry logic covered.

## Commit & Pull Request Guidelines
- Conventional commits, scoped to phase: e.g., `feat(phase15): add retry backoff`.
- Work on `master`; root maintainer handles git add/commit/push—announce “ready to commit”.
- PR/changes should note scope, flags used, and any config or data paths touched; attach sample command/output if possible.

## Security & Configuration Tips
- Copy `env.example` → `.env`; set `OPENAI_API_KEY`, `DB_PATH`, optional `LOG_LEVEL`.
- Never commit `.env`, `data/`, `logs/`, or database files. Ensure prompts with sensitive text stay in `config/prompts/` and avoid plaintext keys.
- When modifying API calls, keep rate limits/backoff intact; classify errors as retryable/non-retryable to protect quotas.

## Phase Context
- Phase 15 is legacy (superseded by phases 16–21) but remains self-contained; do not import from other phases.
- Outputs feed downstream phases via shared markdown/log directories; preserve file naming `{id}_{sanitized_title}.md`.
