# Repository Guidelines

## Project Structure & Module Organization
- `src/index.js` hosts the Express server, OAuth callbacks, and Threads API orchestration.
- `views/` contains Pug templates for account onboarding, publishing flows, and diagnostic dashboards; keep templates logic-light and reuse `layout*.pug`.
- `public/` holds static assets (`css/`, `scripts/`, `img/`) that are bundled verbatim by Express; update assets here rather than embedding inline styles.
- `postman/` provides reference requests, and `test_data/` stores JSON fixtures for manual runs.
- Root docs (`README.md`, `CONTRIBUTING.md`, `notices.txt`) define environment setup and licensing.

## Build, Test, and Development Commands
- `npm install` — install server and tooling dependencies.
- `npm start` — launch the HTTPS dev server via `src/index.js`; confirm the app at `https://threads-sample.meta:8000`.
- `HOST=threads-sample.meta mkcert $HOST` — generate the required local TLS certificate pair.
- `npm run format:check` / `npm run format:write` — verify or auto-apply Prettier formatting before sending a PR.

## Coding Style & Naming Conventions
- JavaScript code follows ESLint + Prettier defaults (2-space indent, semi-colons, single quotes). Run the formatter on save.
- Use camelCase for variables/functions and PascalCase for classes or React-style components; keep Express route files in `src/`.
- Keep Pug templates tidy with 2-space indentation and minimal inline JavaScript; place shared mixins near the top of the file.

## Testing Guidelines
- The sample app currently ships without automated tests; add Jest or supertest coverage alongside new features.
- Store new test files under a co-located `__tests__/` folder and wire them to `npm test`.
- Prefer deterministic mocks over live Threads API calls; scrub any app secrets before committing fixtures.

## Commit & Pull Request Guidelines
- Branch from `main`, keep commits focused, and use descriptive messages such as `feat: add insights metrics endpoint`.
- Before opening a PR, run the formatter, exercise key user flows manually (publish, insights, search), and document the validation steps.
- PR descriptions should link related issues, summarize user-visible changes, call out config updates, and attach screenshots for UI tweaks.

## Security & Configuration Tips
- Copy `.env.template` to `.env` and populate app credentials, redirect host, and port; never commit secrets.
- Map `threads-sample.meta` (or your chosen host) in `/etc/hosts` so HTTPS callbacks resolve locally.
- Treat generated `.pem` files as local-only artifacts; add them to `.gitignore` if you create custom names.
