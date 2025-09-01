# Phase 6 Documentation

導航、規範性說明（normative vs non-normative）。

## 常用入口（Quick Links）

- 入門＆驗證：`README.md`（根目錄） / `docs/CI_VALIDATION.md`
- 邊界輸入（CSV）：`docs/INPUT_CSV.md`
- 契約與 Schema：`docs/API_CONTRACTS.md` / `docs/api/*.schema.json`
- 規則＆命名：`docs/CONVENTIONS.md` / `docs/RUN_ID_AND_PARAMHASH.md`
- 乾跑與日誌：`docs/DRY_RUN.md` / `docs/LOGGING.md`
- 爬蟲策略與示例：`docs/CRAWLER_POLICY.md` / `docs/CRAWLER_RECIPES.md`
- 存儲與外掛：`docs/STORAGE_STRATEGY.md`
- 改進與參考地圖：`docs/IMPROVEMENT_LOG.md`

## 文檔結構

- **CONVENTIONS.md** - 系統規範和約定
- **API_CONTRACTS.md** - API 契約摘要
- **STORAGE_STRATEGY.md** - 存儲策略
- **FILE_FORMATS.md** - 檔案格式規範
- **PROCESSING_FLOW.md** - 處理流程
- **CI_VALIDATION.md** - CI 驗證規範
- **PROMPTS.md** - 提示詞模板外部化與版本規範
- **BUDGETING.md** - 成本精算、軟上限與記帳規範
- **AGGREGATION.md** - 專案聚合與穩定 ID 規則（白話版）
- **CRAWLER_POLICY.md** - 爬蟲策略（MIME、重試、robots、失敗語義）
 - **LOGGING.md** - 日誌與可觀測性（事件 JSONL 與彙總）
 - **DRY_RUN.md** - 乾跑策略（合成/fixtures、無外網）
- **CONTRACT_ADDENDA.md** - 契約補充（ID 規則、失敗占位檔）
- **INPUT_CSV.md** - Phase 1 → Phase 6 輸入 CSV 契約與欄位別名對應（Input Adapter）
- **RUN_ID_AND_PARAMHASH.md** - run_id 與 paramhash6 的固定鍵集合與序列化規範（簡版）
- **api/** - API Schema 規格檔案

## 規範性說明

Normative: CONVENTIONS.md（規則前言）、API_CONTRACTS.md（契約索引）、docs/api/*.schema.json（機器可驗證）。其餘文檔為 non-normative。

輸入邊界（CSV）
- Phase 1 → Phase 6 的唯一輸入為 CSV；來源可能包含「無時區」的時間字串（例如 `YYYY-MM-DD HH:MM`）。
- 在產出任一步驟的契約檔前，必須先做時間正規化：
  - 能解析出時區者：維持原時區，格式化為 ISO 8601。
  - 無時區（naive）者：以 `INPUT_TZ_FALLBACK`（預設 `+00:00`）補上時區再格式化。
  - 無法解析：跳過該筆並記錄日誌（行號＋原字串）。
  - 所有輸出 MUST 含時區（Z 或 ±HH:MM），以符合 schema 與 CI。
