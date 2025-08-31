# Storage Strategy for Phase 6

Goal: handle large web contents safely and efficiently without inflating intermediate artifacts.

## Principles
- Do not embed full page content in inter-step JSON/JSONL.
- Use content-addressed storage with integrity metadata.
- Keep artifacts small, self-describing, and CI-validatable.

## Layout
- Root: `data/content/`
- Path template: `data/content/{sha256[:2]}/{sha256}.{ext}.gz`
  - `sha256`: lowercase hex of the raw text (or normalized HTML) bytes
  - `ext`: `txt` for plain text, `html` for original markup if preserved
  - Always gzip-compressed for space efficiency

## Artifact Fields (Step 2)
- `content_path`: relative path from repo root (e.g., `data/content/ab/ab12...ef.txt.gz`)
- `text_length`: character count in Unicode code points (not bytes)
- `checksum_sha256`: hex-64 lowercase of normalized uncompressed text (see Checksum Calculation)
- `content_preview` (optional): first 500–1000 chars, for debuggability

## Checksum Calculation (Deterministic)

**Purpose**: Ensure consistent content-addressed storage and integrity verification.

**Process**:
1. **Text Extraction**: Extract plain text from HTML/markup (save original HTML separately if needed)
2. **Encoding Normalization**: 
   - Decode original content using detected/HTTP-header encoding to Unicode
   - Re-encode as UTF-8 bytes
3. **Line Ending Normalization**: Convert `\r\n` and `\r` to `\n` (preserve semantic whitespace)
4. **BOM Removal**: Strip UTF-8 BOM (0xEF, 0xBB, 0xBF) if present
5. **No Semantic Trimming**: Preserve all content as-is (avoid non-deterministic processing)
6. **Hash Generation**: SHA-256 of normalized UTF-8 bytes → lowercase hex (64 chars)

**Example**:
```python
import hashlib

def calculate_content_checksum(raw_content: bytes, encoding: str = 'utf-8') -> str:
    # Step 1-2: Decode to Unicode, re-encode as UTF-8
    text = raw_content.decode(encoding, errors='replace')
    utf8_bytes = text.encode('utf-8')
    
    # Step 3: Normalize line endings
    normalized = utf8_bytes.replace(b'\r\n', b'\n').replace(b'\r', b'\n')
    
    # Step 4: Remove UTF-8 BOM
    if normalized.startswith(b'\xef\xbb\xbf'):
        normalized = normalized[3:]
    
    # Step 6: Generate lowercase hex checksum
    return hashlib.sha256(normalized).hexdigest().lower()
```

## Extraction Metadata
Keep minimal, actionable fields under `extraction_metadata` (others go to logs):
- `final_url?`: final URL after redirects
- `status_code?`: HTTP status code (integer)
- `robots_allowed?`: boolean, robots.txt compliance check result

**Units & Semantics**:
- `text_length`: Unicode code points, not UTF-8 bytes

## Retention & Cleanup
- **Default TTL**: 30 days for content cache files **[TBD: 根據實際使用模式調整]**
- **Size limit**: 2GB total; cleanup oldest files when exceeded **[TBD: 根據儲存成本與使用頻率優化]**
- **Cleanup frequency**: Weekly automated job based on mtime **[TBD: 可調參數，需監控實際負載]**
- **Manual override**: Environment variable `CONTENT_RETENTION_DAYS` for custom TTL

### Active Reference Protection  
**Rule**: Never delete content files that are referenced by active output artifacts. **[TBD: 活躍引用索引重建頻率需根據工作負載調整]**

**Implementation**:
1. **Active Reference Index**: Maintain a set of `(checksum_sha256, run_id)` tuples by scanning:
   - All Step 2 output files: extract `content_path` → derive `checksum_sha256` 
   - All Step 3 output files: extract `run_id` for cross-reference
   - Recent runs within retention window

2. **Protected Cleanup Logic**:
   ```python
   def cleanup_content_files():
       active_checksums = build_active_reference_index()
       
       for content_file in scan_content_directory():
           checksum = extract_checksum_from_filename(content_file)
           
           # Skip files referenced by active artifacts
           if checksum in active_checksums:
               continue
               
           # Apply TTL and size-based cleanup to unreferenced files only
           if should_cleanup(content_file, ttl_days, size_limit):
               content_file.unlink()
   ```

3. **Index Rebuilding**: Rebuild active reference index weekly or when artifacts change significantly.

## Security & Compliance

### Privacy Compliance
- **robots.txt 合規性**：參見 [`docs/api/STEP2_CONTENT_CRAWL.schema.json`](api/STEP2_CONTENT_CRAWL.schema.json) 中的 `params.respect_robots` 及 `extraction_metadata.robots_allowed` 欄位
- **PII 保護**：避免持久化個人身份資訊；內容視為暫存/僅供處理，除非業務確需存檔
- **網站條款遵循**：尊重目標網站服務條款和爬取限制
- **資料保留原則**：預設 30 天 TTL，避免不必要的長期存儲

## Why not DB BLOBs?
- BLOBs complicate backups, migrations, and scale poorly in SQLite.
- Files + checksums provide simpler, cheaper integrity and portability.
