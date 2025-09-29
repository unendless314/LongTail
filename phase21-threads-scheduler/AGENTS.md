# Repository Guidelines

## Project Structure & Module Organization
Keep `main.js` as the single entry point; route new features into `src/` modules (`config.js`, `fileParser.js`, `scheduler.js`, `threadsClient.js`) rather than expanding the root. Content inputs live under `posts/csv/` and `posts/json/`; processed copies and backups belong in `processed/`. Place media assets in `images/`, review operational history in `logs/threads-scheduler-YYYY-MM-DD.log`, and store design notes or research in `docs/` and `references/`. Jest fixtures remain alongside tests in `tests/`.

## Build, Test, and Development Commands
- `npm install` — install Node.js dependencies defined in `package.json`.
- `npm run dev` — run `main.js` with nodemon auto-reload during local iteration.
- `node main.js` or `npm start` — execute a real scheduling cycle using the active configuration.
- `npm test` — run the Jest suite; required before every PR.
- `npm run test:watch` — keep Jest running for rapid feedback while editing.
- `npm run format` / `npm run format:check` — apply or verify Prettier formatting.

## Coding Style & Naming Conventions
Follow Prettier defaults (4-space indent, single quotes) and keep modules as single-responsibility CommonJS exports. Use `camelCase` for functions, variables, and filenames, and reserve `PascalCase` for classes such as `PostExecutor`. Keep configuration keys lowercase with hyphen-separated YAML paths. Log messages should stay concise and bilingual where user-facing.

## Testing Guidelines
Author Jest specs under `tests/` using the `*.test.js` suffix and mirror the module name (`scheduler.test.js` validates `src/scheduler.js`). Use fixtures in `tests/` for schedule scenarios; add new fixtures instead of modifying shared examples. Ensure new code paths have deterministic coverage and run `npm test` locally before pushing.

## Commit & Pull Request Guidelines
Use Conventional Commits (`feat`, `fix`, `chore`, `refactor`, etc.) with scopes such as `scheduler` or `config`. Squash noisy exploratory commits locally. Every PR must include: a concise summary, linked issue or task reference, verification steps (`npm test`, `npm run format:check`), and screenshots or logs when behavior or output changes.

## Security & Configuration Tips
Never commit `.env`, `token.json`, or anything inside `logs/` and `processed/`. Generate environment files from `.env.example`, populate `THREADS_ACCESS_TOKEN`, and rotate credentials before they expire (`TOKEN_CREATED_AT` + `TOKEN_EXPIRES_IN`). Keep `config.yaml` as the source of truth for timezone, retry, and deletion policies; review changes with API quotas in mind. Validate media assets meet Threads limits (≤10MB, JPG/PNG/GIF/WebP) before scheduling.
