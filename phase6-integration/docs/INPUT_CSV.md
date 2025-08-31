# Phase 1 → Phase 6 Input CSV Contract (Input Adapter)

本文件為規範性（normative），定義 Phase 6 在讀取 Phase 1 輸出 CSV 時的「輸入轉接器 Input Adapter」行為：標準鍵、欄位別名對應、型別與時間正規化、錯誤處理與審計。

目的：在不要求 Phase 1 改動的前提下，Phase 6 能自動對應多語系/多命名的 CSV 欄位，轉換為 Step 1 需要的標準鍵，並確保後續產出符合嚴格契約（schemas）。

## 標準鍵（canonical keys）

Step 1 寫出 `relevant_articles[]` 前，Input Adapter 先將 CSV 讀入並轉為以下標準鍵集合。除 `project_name` 外，其餘為必備鍵。

- id: integer（必填；>0）
- title: string（必填；非空）
- url: string uri（必填；有效 URL）
- publish_time: string date-time（必填；MUST 含時區；見「時間正規化」）
- source: string（必填；非空）
- project_name: string|null（選填；Unknown/空白→轉為 null）

注意：Step 1 輸出中的 `confidence/relevance_score/urgency/project_name` 為 Step 1 的計算結果；Phase 1 的原始欄位只作提示，不可直接帶入輸出項目的非 schema 鍵。

## 欄位別名對應（aliases）

Input Adapter 需以「不分大小寫、忽略前後空白」比對以下別名；若同時出現多個別名，按列出的順序取第一個匹配者。

- id ← ["ID", "id"]
- title ← ["文章標題", "article_title", "title"]
- url ← ["文章URL", "article_url", "url"]
- publish_time ← ["發布時間", "published", "publish_time"]
- source ← ["來源", "source_title", "source"]
- project_name ← ["項目名稱", "project_name"]

以下欄位僅作提示（hints），不得出現在 Step 1 的 `relevant_articles[]` 中：

- detected_at ← ["發現時間", "detected_at"]
- keywords_matched ← ["關鍵詞", "keywords_matched"]
- phase1_confidence ← ["信心度"]（為避免混淆，轉為 `phase1_confidence` 內部欄位名，不等於 Step 1 輸出的 `confidence`）

Adapter 必須將實際使用的對應關係記錄到 `metadata.params.used_headers_map`：

```json
{
  "used_headers_map": {
    "id": "ID",
    "title": "文章標題",
    "url": "文章URL",
    "publish_time": "發布時間",
    "source": "來源",
    "project_name": "項目名稱",
    "phase1_confidence": "信心度",
    "keywords_matched": "關鍵詞",
    "detected_at": "發現時間"
  }
}
```

## 時間正規化（CSV 邊界）

規則與 `docs/CONVENTIONS.md#timezone` 一致：
- 來源含時區 → 直接格式化為 ISO 8601；
- 來源無時區（naive）→ 以環境變數 `INPUT_TZ_FALLBACK`（預設 `+00:00`）補上時區後再格式化；
- 無法解析 → 該筆記錄 MUST 跳過；記錄事件與列號。

輸出到 Step 1 前，`publish_time` MUST 含時區（Z 或 ±HH:MM）。

## 型別與正規化規則

- id: 轉為整數；<=0、非數字 → 跳過該筆並記錄。
- url: 若缺協議嘗試補 `https://` 後驗證；依 JSON Schema `format: uri` 規則檢查；無法修復 → 跳過。
- source: 優先使用 `source` 映射欄（如 `來源/source_title`）；缺失時可降級為 `url` 的 eTLD+1（需用 eTLD+1 提取庫）。
- project_name: 去空白；空字串或 `unknown`（不分大小寫）→ 轉為 null。

## 重複與缺失處理

- 重複 id：僅保留第一筆，後續重複者標記 `duplicate_id` 事件並跳過。
- 缺必填欄位：任何一個必填鍵缺失或空值 → 跳過該筆，事件記錄包含原因與列號。
- 事件記錄：寫入 `logs/{run_id}.events.jsonl`，包含 `event`（如 `row_skipped_missing_required`、`row_skipped_bad_time`、`row_skipped_invalid_url`、`duplicate_id`）、列號、原始欄位名與值摘要。

## 與 Step 1 輸出（writer）的關係

- Writer MUST 僅輸出 schema 定義的鍵到 `relevant_articles.items`：`id,title,url,publish_time,source,relevance_score,urgency,confidence,project_name`。
- 任何提示性欄位（`phase1_confidence/keywords_matched/detected_at` 等）不得出現在 `relevant_articles[]`；可彙總於 `metadata.params.source_hints`（建議包含出現比例與摘要統計）。
- `confidence`（輸出）必須由 Step 1 的邏輯/AI 產生，禁止直接複用 `phase1_confidence`。

## 範例（以中文欄名 CSV）

來源欄名：
```
ID,項目名稱,信心度,關鍵詞,發現時間,文章標題,文章URL,發布時間,來源
```

映射後的標準鍵：
```
id → ID
title → 文章標題
url → 文章URL
publish_time → 發布時間
source → 來源
project_name → 項目名稱
(hints) phase1_confidence → 信心度, keywords_matched → 關鍵詞, detected_at → 發現時間
```

## 審計與可觀測性

- `metadata.params` 建議加入：
  - `used_headers_map`（如上）；
  - `source_hints`（如 `phase1_confidence_hist`、`keywords_present_pct`）；
  - `input_tz_fallback`；
  - `records_total/records_kept/records_skipped`。

## 相依建議（實作）

- 時間解析：`python-dateutil` 或等效實作；
- eTLD+1 提取：`tldextract` 或等效實作；
- CSV 編碼：支援 UTF‑8/UTF‑8‑SIG，自動去除 BOM。

