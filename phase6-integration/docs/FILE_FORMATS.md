# File Formats

檔案格式規範，嚴格引用 API_CONTRACTS.md 錨點。

## 範例檔案

所有範例檔案位於 `data/output/examples/` 目錄；實際執行時，檔案會寫入 `data/output/{run_id}/`：

- `step1.json` - Step 1 輸出範例
- `step2.jsonl` - Step 2 JSONL 輸出範例  
- `step2.meta.json` - Step 2 metadata sidecar 範例
- `step3.json` - Step 3 輸出範例

## 格式說明

所有格式規範詳見 [API_CONTRACTS.md](API_CONTRACTS.md)。

**注意**
- Step 3 契約輸出為 JSON（projects[]），不提供 JSONL 格式。
- CSV 僅用於 Phase 1 → Phase 6 的邊界輸入；步驟之間（Step 1 → 2 → 3）禁止使用 CSV 作為契約交換格式。
- 邊界輸入的 CSV 欄位對應與時間正規化規則見 `docs/INPUT_CSV.md`。
- 以下檔名僅示意，完整命名規則見 CONVENTIONS.md。

最小範例片段（便於閱讀；實際以 examples 與 schema 為準；實際路徑位於 `data/output/{run_id}/`）：

Step 1（JSON，節錄；注意以下四鍵為必填）
```json
{
  "metadata": { "schema_version": "1.0.0", "generated_at": "2025-01-01T12:00:00Z", "run_id": "20250101T120000Z-ab12cd", "producer": "phase6:title_filter_task", "input_file": "...", "params": {"threshold": 7} },
  "relevant_articles": [ { "id": 1, "title": "...", "url": "https://example.com", "publish_time": "2025-01-01T11:00:00Z", "source": "Example",
    "relevance_score": 8.5,
    "urgency": "launch",
    "confidence": "high",
    "project_name": "ExampleProject"
  } ]
}
```

Step 2（JSONL，每行一筆，節錄一行）
```jsonl
{"id":1,"title":"...","url":"https://example.com","publish_time":"2025-01-01T11:00:00Z","source":"Example","content_path":"data/content/ab/ab...cd.txt.gz","text_length":1234,"checksum_sha256":"0123...abcd","crawl_method":"crawl4ai","crawl_success":true,"crawl_timestamp":"2025-01-01T12:05:00Z"}
```

Step 3（JSON，節錄）
```json
{ "metadata": { "schema_version": "1.0.0", "generated_at": "2025-01-01T12:10:00Z", "run_id": "20250101T120000Z-ab12cd", "producer": "phase6:project_analysis_task", "input_file": "...", "params": {} },
  "projects": [ { "id": "proj_001", "name": "Example", "description": "...", "confidence_score": 0.9, "discovered_at": "2025-01-01T12:10:00Z" } ] }
```
