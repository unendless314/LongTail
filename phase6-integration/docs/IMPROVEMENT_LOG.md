# Phase 6 Improvement Log & References

Purpose: a living, lightweight backlog to track non‑blocking improvements for the POC/MVP, plus a quick map to important technical docs so nothing is missed.

## Prioritized Backlog (Non‑Blocking)
- Event logging unification: migrate legacy `write_events()` call sites to EventLogger for consistency (low priority, only affects legacy_runner.py).
- Concurrency: current ThreadPoolExecutor works. Next: per‑worker session reuse (live mode), optional writer queue for huge batches, tune `CONCURRENT_REQUESTS`.
- Crawl4AI mode: status = planned. `CRAWL_MODE=crawl4ai` logs and falls back to stub. Implement when live extraction quality/perf require it; uncomment deps in `requirements.txt` when ready.
- Observability: enrich Step 2 events (durations, retries, content bytes), optionally add structured logs; document event fields in `docs/LOGGING.md`.
- Idempotency: skip re‑crawl if `content_path` exists and checksum matches unless `FORCE_RECRAWL=1`.
- Live E2E tests: add fixture HTTP server; gate with `@pytest.mark.live` to keep CI offline and fast.
- Step 3 bootstrap: define `ProjectRecord`, `AnalysisResult`; env `ENABLE_STEP3_AI`, `STEP3_AI_MODE`; start with deterministic heuristics, mock AI path.

### Luigi Workflow Architecture Improvements
- **Step2 Target Source-of-Truth**: `PatternTarget.exists()` should validate `.done` files first, then fallback to "latest" pair matching to prevent drift when files added manually.
- **Constants Centralization**: Create `src/phase6/luigi/constants.py` for step names, regex patterns, filename formats currently hardcoded across `path_resolver.py`, `tasks.py`, `validation.py`.
- **Strictness Consistency**: Simplify `FileValidator._validate_jsonl_file()` to pass `strict` parameter directly to schema validator instead of applying at file layer.
- **Path Scanning Optimization**: Consider per-paramhash index for `find_across_runs()` when project scales beyond hundreds of runs.
- **Luigi Testing**: Add focused unit tests for timestamp parsing, corrupted Step2 meta detection, environment variable isolation on failure.

## Mode Status (Step 2)
- `stub`: default, offline; used in CI/integration.
- `live`: needs `requests`/`bs4`; respects `RESPECT_ROBOTS_TXT`, size caps, MIME allowlist.
- `crawl4ai`: planned feature; explicit warning + stub fallback.

## Config Quick‑Ref
`CRAWL_MODE`, `CONCURRENT_REQUESTS`, `RESPECT_ROBOTS_TXT`, `USER_AGENT`, `MAX_HTML_BYTES`, `CRAWL_TIMEOUT_S`, `RETRY_MAX`, `RETRY_BACKOFF_MS`, `MAX_CONTENT_LENGTH`, `OUTPUT_ROOT`, `CONTENT_ROOT`, `LOGS_ROOT`.

## Recent Completions (2025-09-01)
✅ **Luigi Workflow Priority 1 Fixes**: Timestamp regex pattern updated to `YYYYMMDDTHHMMSSZ`, Step2 dry-run routing fixed, schema version standardized to semver `1.0.0`, environment variable isolation with `patched_env()`.

## References Map (Read These First)
- Core contracts: `src/phase6/core/contracts.py` (CrawlMode, FetchStatus, FetchResult, ExtractResult, Step2Record, `EMPTY_SHA256`).
- Crawling: `src/phase6/core/crawler.py` (stub/live, robots, retries).
- Extraction: `src/phase6/core/extract.py` (HTML→text, checksum, storage).
- Writers: `src/phase6/writers/step_writers.py` (dry‑run/real Step 2, concurrency, meta stats).
- Run ID & params: `src/phase6/core/hash_basis.py`.
- Entry point: `run.py` (args, steps, outputs).
- Tests/markers: `pytest.ini` (`integration`, `e2e`, `live`).
- Prompts/pricing: `config/prompts/*.j2`, `config/pricing/openai.json`.
- Process & formats: `docs/PROCESSING_FLOW.md`, `docs/FILE_FORMATS.md`, `docs/CRAWLER_POLICY.md`, `docs/CRAWLER_RECIPES.md`, `docs/LOGGING.md`, `docs/DRY_RUN.md`, `docs/RUN_ID_AND_PARAMHASH.md`, `docs/API_CONTRACTS.md`.

