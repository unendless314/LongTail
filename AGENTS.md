# Repository Guidelines

## Project Structure & Modules
- Each `phaseXX-*` directory is a self-contained stage of the LongTail pipeline (e.g., `phase13-news-overview`, `phase16-url-collection`, `phase21-threads-scheduler`). Work inside the target phase; do not mix code across phases.
- Language split: Node.js phases (19/20/21) and several legacy ones; Python phases (15/16 and older). Check each phase README for feature notes.
- Shared assets: `data/` holds datasets and exports; `docs/` for specifications; `archived/` and `legacy/` keep historical experiments—read-only unless refactoring.

## Build, Run, and Dev Commands
- Node phases: from the phase root run `npm install`, then:
  - `npm start` — production entry (`main.js` for schedulers, `server.js` where present).
  - `npm run dev` — hot reload via `nodemon` when available.
  - `npm run format` / `npm run format:check` — Prettier formatting.
- Python phases: create a venv (`python3.11 -m venv .venv && source .venv/bin/activate`), then `pip install -r requirements.txt` (or `requirements-dev.txt` when present). Run the app-specific entry script per README.
- Web dashboard (phase23): follow its README; it orchestrates earlier phases and shells out to phase21 after timestamping.

## Coding Style & Naming
- JavaScript: Prettier defaults (2-space indent). Use kebab-case for directories, camelCase for functions, PascalCase for classes/components.
- Python: PEP8/Black defaults (4-space indent, 88-char lines). snake_case for modules/functions, PascalCase for classes.
- Keep environment variables in `.env`; copy the nearest `.env.example` and never commit secrets.

## Testing Guidelines
- Locations: all tests live in `tests/` within each phase.
- Node: `npm test` (Jest). Add `test:watch` when iterating. Prefer `__mocks__` for API stubs instead of hitting live endpoints.
- Python: `python -m pytest` with `-v --tb=short` already configured in `pyproject.toml` for phase16; mirror that pattern elsewhere. Add fixtures under `tests/fixtures` when needed.

## Commit & Pull Request Practices
- Commit messages follow Conventional Commits with scoped phases, e.g., `feat(phase22): add pipeline utilities` or `chore: tidy logging`. Keep scope to the phase you touched.
- Before opening a PR: summarize intent, list runnable commands and results (`npm test`, `python -m pytest`, format checks), link any issue/task ID, and add screenshots or terminal captures for UI/CLI changes.
- Small, reviewable PRs are preferred; keep changes phase-scoped to avoid cross-phase regressions.

## Security & Configuration Tips
- Treat `.env` values as sensitive; prefer `process.env`/`os.getenv` lookups, and validate required keys at startup.
- Logs live under `logs/` in some phases; scrub PII before sharing. Rotate or prune large logs before committing.
