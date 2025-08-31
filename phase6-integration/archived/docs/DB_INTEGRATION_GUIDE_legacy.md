# Phase 6 × Database Integration Guide (MVP → Growth)

This document outlines how Phase 6 integrates with SQLite today and how to evolve toward a consolidated database later.

## Principles
- File contracts first: inter-step exchange is JSON/JSONL with schemas.
- DB optional: use SQLite for metadata (lineage, indices, costs) — not for large content.
- Backward-compatible upgrades via DB views and adapters.

## Option A — No DB (MVP)
- Input: Phase 1 exports CSV/JSONL.
- Phase 6 reads via `CSVDataSource`/`JSONLDataSource`.
- Pros: fastest to ship, easy CI validation.
- Cons: cross-run dedup and analytics require scanning JSONL.

## Option B — Hybrid (Recommended)
- Keep JSON/JSONL artifacts as the contract and audit trail.
- Add a lightweight SQLite for metadata:
  - `runs(run_id, started_at, params_json, schema_version)`
  - `articles(article_id, title, url, publish_time, source, url_hash, import_run_id)`
  - `ai_title(article_id, relevance_score, urgency, confidence, project_name, analyzed_at, run_id)`
  - `crawls(crawl_id, article_id, content_path, text_length, checksum, engine, status_code, final_url, fetched_at)`
  - `projects(project_id, name, description, confidence_score, category, stage, website, token_symbol, discovered_at, run_id)`
  - `project_sources(project_id, article_id)`
  - `costs(run_id, step, input_tokens, output_tokens, cost, calls)`
- Pros: instant lineage, faster dedup/reporting; minimal migration later.
- Cons: 2–3 days to wire up.

## Option C — Direct DB Input (Phase 1 → Phase 6)
If you need to read from Phase 1’s DB now, add a stable read-only view:

```sql
CREATE VIEW v_phase6_articles AS
SELECT a.id                AS id,
       a.title             AS title,
       a.url               AS url,
       a.published         AS publish_time,
       s.title             AS source
FROM articles a
JOIN sources s ON s.id = a.source_id
WHERE a.url IS NOT NULL 
  AND a.title IS NOT NULL
  AND s.disabled = 0;
```

**View Contract Guarantees**:
- **Timezone Handling**: 
  - If `publish_time` has no timezone → treated as UTC (append `Z`)
  - If `publish_time` has offset → preserved as-is  
  - Phase 6 should normalize to UTC for consistency (see [API_CONTRACTS.md](API_CONTRACTS.md))
- **URL Uniqueness**: Assume URLs are globally unique across the database
- **Data Quality**: Only articles with non-NULL title and URL, from active sources
- **Backward Compatibility**: View schema stable; internal table changes won't affect Phase 6

**Implementation**: 
- Phase 6 should not depend on Phase 1 internals; only on this view
- A `SQLiteDataSource` can map this view into the Step 1 contract
- View ownership: Phase 1 maintains; Phase 6 consumes read-only

## Consolidation Later (Phase 2–5 + Phase 6)
- Ingest historical JSONL into a consolidated DB when schemas stabilize.
- Continue to store large content on disk; DB stores lineage and indices.
- Migration path: emit latest file contracts → batch ingest → backfill indices.

## Decision Checklist
- Daily volume for next 90 days?
- Need cross-run dedup/analytics now?
- Can Phase 1 guarantee a stable DB view?
- Do we have 2–3 days to implement the hybrid path now?

## Implementation Decisions
- **Final consolidated schema**: Define when P2–P5 requirements are clearer; current hybrid approach scales to multi-phase integration
- **Database evolution**: SQLite sufficient for MVP; consider PostgreSQL for >100k articles/day or complex analytical queries  
- **Operational requirements**: Standard SQLite maintenance (VACUUM, backup, retention policies) adequate for current volume
