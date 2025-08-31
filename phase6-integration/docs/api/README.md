# Phase 6 API Contracts (v1)

This folder defines the stable, file-based data contracts between Step 1 → Step 2 → Step 3 in Phase 6.

- Motivation: replace ad-hoc, brittle conventions with explicit schemas that tooling can validate in CI.
- Format: JSON for bounded objects, JSONL for large, streaming-friendly collections.
- Versioning: semantic version in every artifact via `metadata.schema_version` (e.g., `1.0.0`).
- Backward-compatibility: readers must tolerate older keys via lightweight adapters; writers should emit the latest schema.

Contents
- STEP1_TITLE_FILTER.schema.json — Contract for Step 1 output (relevant articles).
- STEP2_CONTENT_CRAWL.schema.json — Contract for Step 2 output (crawled articles; large content externalized).
- STEP3_PROJECTS.schema.json — Contract for Step 3 output (project discoveries).

 Conventions
- snake_case for all keys.
- ISO 8601 for timestamps: **MUST include timezone**; if source lacks TZ, normalize to UTC with `Z` suffix.
- URIs use JSON Schema `format: uri`.
- Enumerations use lowercase values. Note: `urgency` (Step 1/2) and `category`/`stage` (Step 3) are NOT enforced via enums; they are free-form strings governed by external controlled lists (see docs/LISTS.md).
- Include metadata: `schema_version`, `producer`, `generated_at`, `run_id`, `input_file`, `params`.

Notes
- Large web content is NOT embedded in Step 2 output. Store it on disk and reference it with `content_path`, plus `text_length` and `checksum_sha256` (optional `content_preview`). See Storage Strategy doc.
- CSV remains a human-friendly boundary format; do not use it between steps.
- Input to Step 1 comes from Phase 1 as CSV at the phase boundary; JSON/SQLite as input is not supported.
 - Step 1 relevant_articles items MUST include: `relevance_score` (0–10), `urgency` (string, follow controlled list), `confidence` (high|medium|low), and `project_name` (string|null).

JSONL Validation (Step 2)
- Production uses JSONL for Step 2. Each line MUST validate against `STEP2_CONTENT_CRAWL.schema.json` → `properties.crawled_articles.items`.
- A sidecar file with the same basename and the `.meta.json` extension MUST contain the `metadata` object.

Strict vs Compatibility
- Schemas are strict for writers and CI (additionalProperties: false).
- Readers SHOULD normalize legacy artifacts via an adapter (map legacy keys, lowercase enums, drop unknown keys) before schema validation.
