# Repository Guidelines

## Project Structure & Module Organization
- Phase 20 is self-contained; avoid importing from other phases. Core scripts in `auth-only.js` (OAuth/token), `test-token.js` (token validation), and `post-hello-world.js` (publish example). 
- Documentation lives in `docs/` (plans, testing notes) and Chinese quickstart in `快速使用指南.md`. Shared assets or datasets are not used in this phase.
- Environment samples: copy `.env.template` to `.env`; never commit secret files (e.g., `.env`, `token.json`).
- Keep new experiments in this directory; do not alter legacy or sibling phases.

## Build, Test, and Development Commands
- `npm install` — install Node.js dependencies locally.
- `npm start` or `npm run auth` — start the OAuth callback server and run the token retrieval flow.
- `npm test` — execute `test-token.js` to validate stored access tokens against Threads API.
- Use `NODE_ENV=development` for verbose logs; run commands from repo root (`phase20-threads-api`).

## Coding Style & Naming Conventions
- Use modern ES6+ with async/await; follow existing 4-space indentation. Variables/functions in `camelCase`; classes in `PascalCase`.
- Keep modules small and single-purpose; prefer pure functions for request helpers.
- Load configuration via `dotenv`; never hardcode API keys or secrets.
- Logging: keep console output concise; align with Winston-style structured logs if added later.

## Testing Guidelines
- Current coverage relies on `test-token.js`; expand with Jest if adding new logic. Place specs under `tests/*.test.js`.
- Mock external HTTP calls when possible; avoid hitting production Threads endpoints in CI.
- Name tests after behavior (e.g., `auth-handler.test.js`); ensure repeatable runs without local state.

## Commit & Pull Request Guidelines
- Use Conventional Commits (e.g., `feat(phase20): add token refresh handler`, `chore: update docs`). 
- Subdirectory agents should not run git commands; signal “ready to commit” after changes. Root maintainer will stage/commit from repository root.
- PRs/changes should include: short summary, affected commands or env vars, and any manual test steps executed. Screenshots/log snippets are helpful for auth flows.

## Security & Configuration Tips
- Required env vars: `THREADS_APP_ID`, `THREADS_API_SECRET`, optional `CALLBACK_HOST`, `CALLBACK_PORT`, `OAUTH_SCOPES`. Validate presence on start.
- Serve OAuth callback over HTTPS as implemented; keep certificates out of version control.
- Tokens expire; refresh or re-run `npm start` as needed. Rotate secrets immediately if exposed.
