# Processing Flow

處理流程概覽。所有技術細節連結到 docs/CRAWLER_RECIPES.md 指定錨點。

## 流程圖

```
Phase 1 RSS → Step 1 Filter → Step 2 Crawl → Step 3 Analysis → Projects
```

## 處理步驟

1. **Title Filter** - 從 RSS 文章中篩選相關標題
   - 輸入為 CSV；先由「輸入轉接器 Input Adapter」將欄位別名對應為標準鍵（見 `INPUT_CSV.md`），再做「時間正規化」：
     - 來源含時區 → 直接格式化為 ISO 8601；
     - 來源無時區 → 以 `INPUT_TZ_FALLBACK`（預設 `+00:00`）補上時區後再格式化；
     - 無法解析 → 跳過並記錄警告。
   - AI 打分（可選）：
     - 執行端將提交標題與整數型 `id` 給模型；模型回傳 `{"results": [{id, relevance_score, urgency, confidence, project_name}]}`。
     - 合併邏輯優先以 `id` 對齊覆寫；若缺 `id` 才採用順序對齊；然後依 `relevance_threshold` 過濾，輸出契約的 `relevant_articles`。
     - 開關：`ENABLE_STEP1_AI`、模式：`STEP1_AI_MODE=stub|live`；Responses API 可透過 `USE_RESPONSES_API` 啟用。
2. **Content Crawl** - 爬取完整內容
3. **Project Analysis** - AI 分析識別項目

## 技術實作

所有爬蟲技術細節參考 [CRAWLER_RECIPES.md](CRAWLER_RECIPES.md)：
- [多層爬蟲策略](CRAWLER_RECIPES.md#crawler-layers)
- [合規與速率限制](CRAWLER_RECIPES.md#compliance-rate-limiting)
- [失敗重試機制](CRAWLER_RECIPES.md#failure-retry)

## 設計要點（摘要）

- 爬蟲層級：Crawl4AI 為主，requests/BeautifulSoup 為備援。
- 合規與速率：尊重 robots.txt；域名級速率限制與延遲；失敗重試採指數退避。
- 輸出契約：Step 2 內容外掛（content_path + checksum + text_length），JSONL + sidecar（metadata）。
 - 產出組織：所有步驟輸出寫入 `data/output/{run_id}/`；檔名遵循 CONVENTIONS 的 `{task}_{timestamp}_{param_hash}_v{schema_version}.{ext}`。
