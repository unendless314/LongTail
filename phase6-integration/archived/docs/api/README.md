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
- Enumerations use lowercase values.
- Include metadata: `schema_version`, `producer`, `generated_at`, `run_id`, `input_file`, `params`.

Notes
- Large web content is NOT embedded in Step 2 output. Store it on disk and reference it with `content_path`, plus `text_length` and `checksum_sha256` (optional `content_preview`). See Storage Strategy doc.
- CSV remains a human-friendly boundary format; do not use it between steps.
- [TBD] If Phase 1 ships a stable SQLite view, a Phase 6 reader MAY source Step 1 input from that view, but must emit the Step 1 contract for downstream steps.
