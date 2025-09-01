Testing Guide

Overview

- Unit: pure functions and small classes; no I/O or network.
- Integration: components working together (writers, CLI flows) without live network.
- E2E: full flows across steps with realistic outputs; still offline.
- Live: networked tests using the local fixture HTTP server (opt-in only).
- Schema: validates output files against JSON/JSONL schemas.

Layout

- tests/unit/core: extract, crawler, input adapter, hash basis, analyzer
- tests/unit/utils: timezone, events utilities
- tests/unit/ai: OpenAI client, prompt loader, budget tracker (mocked)
- tests/integration: step writers, step2 integration, CLI dry-run flow
- tests/e2e: step2 e2e, step3 e2e, CLI step controls, idempotency
- tests/live: live e2e with local HTTP fixture server
- tests/schema: schema validation

Running Tests

- Fast local: `pytest -q -m "not live"`
- Full (excluding live): `pytest -v -m "not live"`
- Only unit: `pytest -q tests/unit`
- Only integration: `pytest -q -m integration`
- E2E only: `pytest -q -m e2e`
- Live opt-in: `pytest -q -m live`

Marks

- integration: integration tests
- e2e: end-to-end tests (no live network)
- live: tests that use the local fixture server and live crawling
- slow: heavier scenarios; safe to skip in quick cycles

Pytest Config

- Collection roots: `tests/`
- Ignored directories: references, docs, data, config, archived, logs, tools, envs
- Default addopts: `-v --tb=short`; select marks as needed (see commands above)

Common Fixtures

- tmp_output: creates and exports `OUTPUT_ROOT`, `CONTENT_ROOT`, `LOGS_ROOT` under a temporary directory.
- env_stub_crawl: sets `CRAWL_MODE=stub` and `RESPECT_ROBOTS_TXT=0`.
- example_csv: factory for generating small CSV fixtures.
- freeze_time: freeze `time.time()` for deterministic assertions.

Helpers

- tests/helpers/factories.py: `make_step2_item()`, `make_step2_record()`.
- tests/helpers/io.py: `write_gz_text()`, `read_gz_text()`, `iter_jsonl()`.

Validator

- Validate outputs: `python tools/validate_jsonl.py --input-dir data/output/examples --strict`
- Validate a Step 2 JSONL: `python tools/validate_jsonl.py --input 'data/output/run/step2_*.jsonl'`
- Validate Step 3 JSON: `python tools/validate_jsonl.py --input projects_*.json --schema-dir docs/api`

Notes

- Live tests spin up a local HTTP fixture server; no external network is required.
- Default runs should not require `requests`; live scenarios remain opt-in via `-m live`.
- Use `LOG_LEVEL=DEBUG` to troubleshoot and `logs/` will be redirected to the temp sandbox via `tmp_output`.

