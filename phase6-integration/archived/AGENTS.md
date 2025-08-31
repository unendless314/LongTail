# AGENTS Guide (Docs‑First Mode)

Operate docs‑first: docs/ is authoritative; code exists but must align to docs. Do not reintroduce legacy content from archived/.

## Current Mode
- Docs‑first: code exists (`src/`, `run.py`, Luigi tasks, tests/) but is non‑authoritative until aligned via PRs that pass CI against docs.
- Normative set: `docs/CONVENTIONS.md`, `docs/API_CONTRACTS.md`, and `docs/api/*.schema.json`.
- Non‑normative aids: other files under docs/ (navigation, PRD, storage, formats, validation, flow) and `docs/CRAWLER_RECIPES.md` (examples only).

## Source of Truth
- MUST follow the schemas and conventions in docs/ exactly when proposing any future code.
- Do NOT consult or revive archived legacy docs or code; they are intentionally decoupled.

## Repository Layout (now)
- `docs/` — specifications (normative + explanatory). Start here.
- `docs/api/` — machine‑readable schemas (authoritative contracts).
- `data/` — examples tracked:
  - `data/input/examples/` and `data/output/examples/` are golden samples.
  - Large real input `all_projects_2025-08-28.csv` at repo root is intentionally kept for later validation.
- `src/`, `config/`, `tests/` — code and tests exist; treat them as non‑authoritative until aligned with docs.
- `references/` — reference material (non‑normative). The legacy crawler recipes have been archived; see `docs/CRAWLER_RECIPES.md` for current examples.
- `archived/` — historical docs/code (do not revive).
- `.github/workflows/` — CI validation (schemas, JSONL per‑line checks, timezone checks, doc‑lint).

## Allowed vs Disallowed (for agents)
- Allowed
  - Edit docs/ content and schemas to improve clarity and remove ambiguity.
  - Adjust CI validation instructions and examples under docs/.
  - Maintain examples under `data/input/examples/` and `data/output/examples/` (retain the large root CSV).
  - Code changes when explicitly in scope and aligned to docs; MUST pass CI schema/doc checks.
- Disallowed
  - Re‑linking to archived legacy documents or code paths.
  - Introducing network‑calling code or secrets without explicit scope and docs.

## Validation
- Use `docs/CI_VALIDATION.md` for local checks. CI mirrors these validations:
  - Step 1/3: `jsonschema` validation against their schemas.
  - Step 2: JSONL per‑line validation against `STEP2_CONTENT_CRAWL.schema.json → properties.crawled_articles.items`.
  - Sidecar: `.meta.json` MUST contain `metadata` with required fields (`schema_version`, `producer`, `generated_at`, `run_id`, `input_file`, `params`).
  - Timezone: generated_at/publish_time/crawl_timestamp/discovered_at MUST end with `Z` or an explicit offset (`±HH:MM`).
  - Doc‑lint: fenced json/jsonl snippets in docs MUST NOT use legacy keys (`byte_size`, `response_time_ms`, `mime_type`, `redirects`); Step 2 examples MUST NOT embed `content`.
  - E2E dry‑run: CI runs a dry‑run to produce outputs and re‑validates them.
  - Runtime tests exist; they are secondary to schema/doc validation unless explicitly requested.

## Commit & PR Guidelines
- Conventional Commits scopes:
  - `docs(...)`: content changes in docs/ (e.g., `docs(contracts): clarify step2 jsonl variant`).
  - `ci(...)`: CI/validation updates.
  - `chore(data)`: data hygiene (examples maintenance).
- PRs should include:
  - What changed and why (link to the rule/section).
  - How to validate (exact commands from `docs/CI_VALIDATION.md`).
  - Any schema version impact (bump if breaking; follow strict‑writer/adapter‑reader policy in `docs/api/README.md`).

## Data Handling
- Keep: `data/input/examples/**`, `data/output/examples/**`, and the root `all_projects_2025-08-28.csv`.
- Remove/ignore: runtime outputs (`data/checkpoints/`, `data/logs/`, `data/luigi_output/`, etc.).
- Do not embed large content into examples; follow storage strategy (externalize content with `content_path`, `checksum_sha256`, `text_length`).

## When Implementation Starts
- Code must adhere to the normative set (schemas + conventions) and CI validation.
- Prefer CSV only for human‑friendly inputs; step boundaries MUST use JSON/JSONL contracts per docs/api schemas.
- Respect timezone and sidecar rules (Step 2 JSONL + `.meta.json`).
- Compatibility policy: writers strict; readers may adapt legacy via adapters (see `docs/API_CONTRACTS.md`).

- Step 2 specifics:
  - JSONL: each line MUST validate against `crawled_articles.items`.
  - Sidecar: `.meta.json` MUST contain `metadata` with required fields (`schema_version`, `producer`, `generated_at`, `run_id`, `input_file`, `params`).

## Safety & Compliance
- Do not commit secrets (`.env`), personal data, or logs.
- Avoid network calls or scraping until explicit scope is opened and compliance settings are defined in docs.

## Contact & Hand‑off
- If a rule is unclear, propose a docs change first (PR against docs/ with validation steps).
- Implementation work begins only after the rule is documented and validated via the docs/ pipeline.

## Recipes (Non‑Normative)
- See `docs/CRAWLER_RECIPES.md` for short, up‑to‑date examples (crawler layers, robots/rate limits, retries, Step 2 packaging). Do not treat recipes as contracts; contracts live in schemas and conventions.
