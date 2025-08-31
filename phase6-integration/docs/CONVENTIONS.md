# System Conventions

系統規範和約定的統一權威前言。本文採用 RFC 2119 語氣：MUST/SHOULD/MAY。

## 規則目錄

- [Metadata](#metadata) - 元數據結構規範
- [Timezone](#timezone) - 時區處理規範  
- [Run ID](#run-id) - 執行 ID 格式
- [Naming](#naming) - 命名約定
- [JSONL + Sidecar](#jsonl-sidecar) - 檔案配對規範
- [Enums](#enums) - 枚舉值規範
- [Business Rules](#business-rules) - 業務規則

## <a id="metadata"></a>Metadata

所有產出包含 metadata：schema_version, producer, generated_at, run_id, input_file, params；細節由 docs/api/*.schema.json 定義。
建議在 `params` 中加入以下鍵以提升可觀測性（SHOULD）：
- `input_tz_fallback`：輸入時間無時區時所採用的預設時區（例如 `+00:00`）。
- `batch_size` / `analysis_batch_size`：本次處理的批次大小。
- 其他與成本/策略相關的參數（例如 `processing_mode`, `crawl_strategy`）。
 - `model`：實際使用的 AI 模型（例如 `gpt-5-mini`）。
 - `prompt_version` / `prompt_name`：提示詞模板版本與名稱（見 `docs/PROMPTS.md`）。
 - `used_headers_map`：輸入轉接器實際採用的欄位別名對應（見 `docs/INPUT_CSV.md`）。
 - `source_hints`：來自輸入的提示統計（如 `phase1_confidence_hist`, `keywords_present_pct`）。
 - `records_total/records_kept/records_skipped`：輸入逐筆處理統計。

Producer（MUST）：
- `producer` 字段應使用固定標識以便審計與統計：
  - Step 1：`phase6:title_filter_task`
  - Step 2：`phase6:content_crawl_task`
  - Step 3：`phase6:project_analysis_task`

## <a id="timezone"></a>Timezone

所有時間戳 MUST 含時區；建議 UTC 並以 Z 結尾。

### 輸入時間正規化（CSV 邊界）
- 來源：Phase 1 → Phase 6 的邊界輸入為 CSV。
- 允許的輸入格式（最佳努力解析）：
  - ISO 8601（含時區）：`YYYY-MM-DDTHH:MM:SSZ` 或 `YYYY-MM-DDTHH:MM:SS±HH:MM`
  - RFC 2822/1123：`Wed, 28 Aug 2025 15:12:00 GMT`
  - 常見無時區格式：`YYYY-MM-DD HH:MM[:SS]`
- 正規化策略（規範性）：
  - 若解析得到明確時區，保留並標準化為 ISO 8601；
  - 若無時區（naive datetime），MUST 視為 UTC，附加 `Z`（可用 `INPUT_TZ_FALLBACK` 環境變數覆寫，預設 `+00:00`）；
  - 無法解析時，該筆記錄 MUST 排除於後續處理，並在日誌中記錄原因（包含原字串與列號）。
  
所有步驟輸出的時間戳 MUST 使用 ISO 8601 且包含時區（優先使用 UTC `Z`）。

### 輸入轉接器（Input Adapter）
- Phase 1 → Phase 6 的 CSV 欄位名稱允許多語系/多命名；Step 1 Writer MUST 支援欄位別名對應並轉為標準鍵，詳見 `docs/INPUT_CSV.md`。
- 對應結果（canonical → 原始欄名）MUST 記錄於 `metadata.params.used_headers_map`。

## <a id="run-id"></a>Run ID

格式 {YYYYMMDDTHHMMSSZ}-{paramhash6}；同一流程各步共用同一 run_id。`paramhash6` 的鍵集合、序列化與預設值規範見 `docs/RUN_ID_AND_PARAMHASH.md`（規範性）。

## <a id="naming"></a>Naming

檔名 {task}_{timestamp}_{param_hash}_v{schema_version}.{ext}；task=step1|step2|step3|projects。
範例：`step2_20250101T120000Z_ab12cd_v1.0.0.jsonl`

輸出目錄層級（MUST）：
- 所有輸出應寫入 `data/output/{run_id}/` 目錄，同一次處理（同一 run_id）的所有步驟產出集中於此。

一致性約束（MUST）：
- `{param_hash}` 必須等於 `run_id` 的 `paramhash6`。
- `{timestamp}` 為 `metadata.generated_at` 的緊湊形式：`YYYYMMDDTHHMMSSZ`（UTC 或含偏移時區時以 UTC 正規化後再取緊湊形式）。
- `metadata.run_id` 與目錄名 `{run_id}` 相同；各步驟共享同一 run_id。

Sidecar（Step 2，MUST）：
- JSONL 主檔與同名的 `.meta.json` sidecar 成對出現，位於同一資料夾。

原子寫入（SHOULD）：
- 先寫 `*.tmp` 再 `rename` 為正式檔名；sidecar 與主檔需同時達成一致。

## <a id="jsonl-sidecar"></a>JSONL + Sidecar

Step 2 預設 JSONL，sidecar 與主檔同名加 .meta.json；臨界值：batch_size ≥ 50 → JSONL；<50 允許 JSON（除錯）。
Sidecar（metadata）必要欄位：`schema_version, producer, generated_at, run_id, input_file, params`。

備註：Phase 1 → Phase 6 邊界允許 CSV 作為唯一輸入格式；步驟之間的契約交換不得使用 CSV。

## <a id="enums"></a>Enums

所有枚舉值小寫；以 schema 為準。

例外（不以 enum 限定，改由外部清單維護，見 `docs/LISTS.md`）：
- `urgency`（Step 1/2）
- `category`（Step 3）
- `stage`（Step 3）

## <a id="business-rules"></a>業務規則

- **Step 2 門檻**：batch_size ≥ 50 → JSONL；<50 → JSON 允許（除錯）
- **保留策略**：TTL=30天、容量=2GB、清理頻率=每週；嚴禁刪除被引用的內容檔
- **blockchain 欄位**：已自 Step 3 schema 移除；寫入端不得產出。讀取端 MAY 在 Adapter 層丟棄 legacy `blockchain`。如需網路分佈資訊，請置於 `analysis.networks[]`。
- **時區規則**：所有生成時間戳必含時區，建議 UTC + Z
- **Step 3 聚合策略**：預設 `AGGREGATION_POLICY=strong_only`，僅在官方網站主域名（eTLD+1）一致時才合併；中/弱信號（名稱相似度、社群 handle 等）暫不啟用，保留未來選項。
 - **Step 3 消費規則**：僅消費 `crawl_success=true` 的 Step 2 記錄；其餘記為 skipped 並記錄原因。
 - **寫檔前驗證**：寫出任何 Step 1/2/3 產物前，建議先以對應 schema 驗證；不可修復的個別記錄應跳過並統計。
 - **事件日誌**：每次執行（run）應輸出 `logs/{run_id}.events.jsonl` 的事件流，對應最小欄位見 `docs/LOGGING.md`。
 - **工作流開發順序**：MUST 先提供 `run.py` CLI（含 `--dry-run`）以便本地與 CI 驗證；其後再引入 Luigi，並以相同契約輸出落地。CLI 後續可作為 Luigi 的薄封裝。
 - **輸入淨化**：Step 1 的 `relevant_articles.items` MUST 僅包含 schema 定義鍵；任何提示性/來源側欄位（如 `phase1_confidence/keywords_matched/detected_at`）不得出現在 items 內，應彙總於 `metadata.params`。
 - **信心度來源**：Step 1 `confidence` 值 MUST 由 Step 1 的邏輯/AI 產生，不得直接沿用 Phase 1 的「信心度」。
