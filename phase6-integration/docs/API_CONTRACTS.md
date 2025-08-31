# API Contracts

契約摘要＋錨點，唯一規則文本。所有細節以 `docs/api/*.schema.json` 為準。
補充契約請參見 `docs/CONTRACT_ADDENDA.md`（ID 規則、失敗占位檔）。

## 處理步驟

### [Step 1: Title Filter](#step1)
輸入/輸出規範詳見 `docs/api/STEP1_TITLE_FILTER.schema.json`
- 輸入為 CSV；輸出前 MUST 依據 CONVENTIONS 的「輸入時間正規化」補齊時區並格式化為 ISO 8601。

### [Step 2: Content Crawl](#step2) 
輸入/輸出規範詳見 `docs/api/STEP2_CONTENT_CRAWL.schema.json`

### [Step 3: Projects](#step3)
輸入/輸出規範詳見 `docs/api/STEP3_PROJECTS.schema.json`

## <a id="step1"></a>Step 1: Title Filter

共通規則參見 CONVENTIONS.md 對應錨點。
必填字段（relevant_articles.items）：
- `id`, `title`, `url`, `publish_time`, `source`，以及以下四項：
- `relevance_score`（0–10）、`urgency`（自由字串，按外部清單）、`confidence`（high|medium|low）、`project_name`（string|null）。
註：`urgency` 不再以 schema enum 限定，請參考外部清單（見 docs/LISTS.md）。
輸出位置與命名（MUST）：
- 產出寫入 `data/output/{run_id}/` 目錄；`run_id` 依 CONVENTIONS 規則生成並跨步驟共用。
- 檔名遵循 `{task}_{timestamp}_{param_hash}_v{schema_version}.{ext}`；`{param_hash}` 必與 `run_id` 之 `paramhash6` 一致。
- `producer` 固定為 `phase6:title_filter_task`。

## <a id="step2"></a>Step 2: Content Crawl

共通規則參見 CONVENTIONS.md 對應錨點。

JSONL 變體（規範性）：
- 生產預設採用 JSONL；每一行記錄 MUST 符合 `docs/api/STEP2_CONTENT_CRAWL.schema.json` 中 `properties.crawled_articles.items` 的子 schema。
- 每個 JSONL 主檔 MUST 與同名 `.meta.json` sidecar 成對；sidecar 中 MUST 僅包含 `metadata` 物件。

失敗語義（MUST）：
- 無論成功與否，皆須寫出一行記錄；失敗記錄 `crawl_success=false`。
- 失敗記錄之三元組（`content_path`, `text_length`, `checksum_sha256`）應指向一個空內容占位檔，`text_length=0`，`checksum_sha256` 為空字串之 SHA‑256；`extraction_metadata.status_code` 可填 0 表示無 HTTP 回應。
 - 失敗占位檔與空字串 SHA‑256 的詳細規則見 `docs/CONTRACT_ADDENDA.md#A2-step-2-失敗占位檔與-jsonl-記錄`。

JSON 變體（小批量除錯）：
- 小批量（batch_size < 50）允許使用對應 schema 的 JSON（包含 `crawled_articles` 陣列）以利除錯；語義與 JSONL 等價。

輸出位置與命名（MUST）：
- 產出寫入 `data/output/{run_id}/`；檔名遵循 `{task}_{timestamp}_{param_hash}_v{schema_version}.jsonl`；sidecar 使用同名 `.meta.json`。
- `producer` 固定為 `phase6:content_crawl_task`。

## <a id="step3"></a>Step 3: Projects

共通規則參見 CONVENTIONS.md 對應錨點。

輸出位置與命名（MUST）：
- 產出寫入 `data/output/{run_id}/`；主要輸出檔名使用 `projects_{timestamp}_{param_hash}_v{schema_version}.json`。
- `producer` 固定為 `phase6:project_analysis_task`。

字段說明（補充）：
- `category`、`stage`：自由字串，值集由外部清單維護（見 docs/LISTS.md）；schema 不以 enum 限制。
- `blockchain`：已自 schema 移除；如需網路分佈資訊，請放入 `analysis` 物件（例如 `analysis.networks[]`）。
 - `projects[].id` 的生成與版本化詳見 `docs/CONTRACT_ADDENDA.md#A1-project-id-規則-v1step-3`。

## 相容性與嚴格性（Compatibility）
- Schemas 採用嚴格模式（`additionalProperties: false`），用於對當前產出物與 Golden 範例進行機器驗證。
- Writers MUST 產出符合當前版本的嚴格格式。
- Readers MAY 透過「讀取端 Adapter」接受舊鍵／大小寫差異（如將 legacy 鍵映射為新鍵、正規化枚舉小寫、移除未知鍵），再進行 schema 驗證。
- CI 僅驗證當前產出與 Golden 範例；legacy 檔案不直接以嚴格 schema 驗證，需先經 Adapter 正規化（例如移除 `blockchain` 等淘汰鍵）。
