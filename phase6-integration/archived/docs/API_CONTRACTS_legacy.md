# Phase 6 Data Contracts (v1)

This document summarizes the JSON/JSONL contracts used between Phase 6 steps. Full machine-readable schemas live in `docs/api`.

- Source of truth: JSON/JSONL, not CSV, for inter-step exchange.
- Each artifact includes `metadata` with `schema_version`, `producer`, `generated_at`, `run_id`, `input_file`, and `params`.
- Large content (Step 2) is externalized on disk; the artifact holds a pointer plus integrity info.

## Step 1 → Step 2: Relevant Articles
- File: JSON (`..._step1.json`) or JSONL (optional; usually JSON for bounded arrays)
- Schema: `docs/api/STEP1_TITLE_FILTER.schema.json`
- Fields per article (trusted from Phase 1 CSV):
  - `id:int`, `title:str`, `url:uri`, `publish_time:date-time`, `source:str`
- AI fields (from TitleAnalyzer):
  - `relevance_score:number(0-10)`, `urgency:breaking|launch|funding|update|normal`, `confidence:high|medium|low`, `project_name?:str`

### Timezone Handling Rules
**Phase 1 publish_time**:
- **No timezone**: Assume UTC, append `Z` → `2024-01-15T10:30:00Z`
- **With offset**: Preserve as-is → `2024-01-15T10:30:00+08:00`
- **Production recommendation**: Convert all to UTC for consistency

**Generated timestamps**:
- `generated_at`, `crawl_timestamp`, `discovered_at`: **MUST** include timezone
- **Recommended format**: UTC with `Z` suffix → `2024-01-15T10:30:00Z`
- **Alternative**: Explicit offset → `2024-01-15T10:30:00+00:00`

## Step 2 → Step 3: Crawled Articles (large content)
- File: **JSONL format (default)** (`..._step2.jsonl`) for production; JSON acceptable for small batches (<50 articles)
- Schema: `docs/api/STEP2_CONTENT_CRAWL.schema.json`
- Externalized content:
  - `content_path:str`, `text_length:int`, `checksum_sha256:hex64`, `content_preview?:str`
- Crawl details:
  - `crawl_method:str`, `crawl_success:bool`, `crawl_timestamp:date-time`
  - `extraction_metadata:{ final_url?, status_code?, robots_allowed? }`
- Carries Step 1 fields for lineage; AI fields are kept if present.

### JSONL Packaging (with sidecar metadata)
- Each JSONL line MUST conform to the `crawled_articles.items` schema (a single crawled article record).
- Metadata is stored in a sidecar file with the same basename: `..._step2.meta.json`, containing the `metadata` object (`schema_version`, `producer`, `generated_at`, `run_id`, `input_file`, `params`).
- Recommended naming:
  - Records: `step2_{timestamp}_{param_hash}_v{schema_version}.jsonl`
  - Metadata: `step2_{timestamp}_{param_hash}_v{schema_version}.meta.json`

## Step 3 Output: Project Discoveries
- File: JSON (`..._projects.json`)
- Schema: `docs/api/STEP3_PROJECTS.schema.json`
- Fields:
  - Core: `id, name, description, confidence_score(0-1), discovered_at`
  - Optional: `category(defi|nft|gaming|infrastructure|layer1|layer2|other)`, `stage(concept|development|testnet|mainnet|live|unknown)`, `timing_sensitivity(breaking|hot|normal|historical)`, `official_website?`, `token_symbol?`, `tags[]`, `analysis{}`
  - Deprecated: `blockchain?` — omit in new artifacts; if needed, place detailed networks under `analysis.networks[]`.
  - Lineage: `source_refs: [{article_id, url?, title?}]` (no full embedding)

## Versioning & Compatibility
- Use SemVer in `metadata.schema_version` (initial: `1.0.0`).
- Readers should tolerate older keys and map legacy aliases (e.g., `urgency_level` → `urgency`).
- Breaking changes bump MAJOR and require adapters at read time.

## Validation & CI
- Validate artifacts with `jsonschema` against the schema files.
- Add CI checks to validate:
  - Step 1/2/3 example artifacts in `data/output/examples/*`
  - E2E `run.py --dry-run` outputs

## Adapters (Legacy → v1.0 Mappings)

| Legacy Field | v1.0 Field | Value Mapping | Notes |
|--------------|------------|---------------|-------|
| `score` | `relevance_score` | 1:1 numeric | Field rename only |
| `urgency_level` | `urgency` | 1:1 string | Field rename only |
| `index` | `id` | 1:1 integer | Field rename only |
| `Breaking` | `breaking` | lowercase | Enum case change |
| `Launch` | `launch` | lowercase | Enum case change |
| `Normal` | `normal` | lowercase | Enum case change |
| `High` | `high` | lowercase | Enum case change |
| `Medium` | `medium` | lowercase | Enum case change |
| `Low` | `low` | lowercase | Enum case change |
| `DeFi` | `defi` | lowercase | Enum case change |
| `TestNet` | `testnet` | lowercase | Enum case change |
| `MainNet` | `mainnet` | lowercase | Enum case change |

**Reading Rules:**
- Readers MUST tolerate legacy keys and map them to v1.0 equivalents
- Writers MUST always output v1.0 format (no legacy keys)
- Case-insensitive enum matching acceptable during transition

## Metadata Conventions

### Standard Producer Values
Use consistent `producer` identifiers for step traceability:
- `phase6:title_filter_task` - Step 1 title filtering
- `phase6:content_crawl_task` - Step 2 content crawling  
- `phase6:project_analysis_task` - Step 3 project analysis

### Run ID Generation
**Format**: `{utc_timestamp_compact}-{short_param_hash}`

**Rules**:
- **Timestamp**: UTC in compact format `YYYYMMDDTHHMMSSZ`
- **Param Hash**: First 6 chars of SHA256 hash of key parameters
- **Pipeline Consistency**: Same `run_id` used across all steps in a pipeline run
- **Example**: `20240115T103000Z-7f3a2c`

**Implementation**:
```python
def generate_run_id(params: dict) -> str:
    import hashlib
    from datetime import datetime
    
    # UTC timestamp in compact format
    timestamp = datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
    
    # Hash key parameters for uniqueness
    param_str = json.dumps(params, sort_keys=True)
    param_hash = hashlib.sha256(param_str.encode()).hexdigest()[:6]
    
    return f"{timestamp}-{param_hash}"
```

## Standard Params Fields

All metadata.params objects SHOULD include these common fields:

### Universal Fields (All Steps)
- `processing_mode`: `"economy" | "balanced" | "precision"`
- `batch_size`: integer (step-specific optimal size)
- `budget`: number (USD limit for cost control)
- `dry_run`: boolean (validation mode, no actual processing)

### Step-Specific Fields
**Step 1 (Title Filter):**
- `threshold`: number (0-10, relevance_score minimum)

**Step 2 (Content Crawl):**
- `max_concurrent`: integer (concurrent crawl limit)
- `respect_robots`: boolean (robots.txt compliance)
- `crawl_strategy`: string (engine preference)

**Step 3 (Project Analysis):**
- `min_confidence`: number (0-1, confidence_score minimum)
- `analysis_batch_size`: integer (AI batch size for analysis)
- `enable_batching`: boolean (batch vs individual analysis)

## Implementation Notes
- **Phase 1 integration**: MVP uses CSV export; production upgrade to JSONL optional but recommended for complex data.
- **Enum completeness**: 僅 `category` 使用 enum 收斂主要用例；`blockchain` 不做枚舉收斂並已標記為 Deprecated（多鏈詳情建議置於 `analysis.networks[]`）。
- **Step 2 format**: JSONL default for production (>50 articles); JSON only for small test batches (<50 articles). **[TBD: JSON 例外條件臨界值需生產驗證]**
- **Format decision rules**: batch_size ≥ 50 → force JSONL; <50 → allow JSON for debugging convenience.
