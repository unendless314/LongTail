**Technical Spec — Phase 16 URL Collection Module**

- **Overview**  
  - Python CLI service converting `raw-base/RAW.opml` into YAML config, ingesting enabled sources, fetching RSS items, and storing URLs (plus LLM flags) into SQLite.  
  - MVP runs on demand; no background scheduler or external APIs beyond RSS.

- **Success Criteria**  
  - End-to-end command pipeline completes without fatal errors on >600 sources under 10 minutes (network permitting).  
  - SQLite `urls` table contains deduplicated entries for enabled feeds with LLM `result/confidence` slots ready.  
  - Logs summarize processed/failed counts so operators can spot unhealthy feeds.

- **System Architecture**  
  - Scripts: `scripts/opml_to_yaml.py`, `scripts/init_db.py`.  
  - Core runner: `main.py` orchestrating config load, fetch execution, persistence.  
  - Optional tests: `tests/test_pipeline.py` for regression.  
  - Support packages: `lib/config.py`, `lib/db.py`, `lib/fetcher.py`, `lib/models.py`（建議結構以利維護）。

- **Data Flow**  
  1. OPML 解析產生 `categories.yaml`、`rss-sources.yaml`。  
  2. 初始化腳本將 YAML 載入 SQLite（遵守 `enabled` 設定）。  
  3. 主程式讀 YAML（或同步的 DB），篩選啟用來源，依分類批次並視需要啟動 async worker。  
  4. 抓取器發送 RSS 請求，帶入已儲存的 `etag`/`last_modified`。  
  5. 解析條目、清理摘要、保留原始描述、轉換時間。  
  6. DB 層 `UNIQUE(url)` 去重、更新 `sources` 狀態欄位。  
  7. 執行結果輸出到 console/log。

- **Configuration Strategy**  
  - YAML 採「只增不刪」策略，停用來源使用 `enabled: false`。  
  - YAML `id` 與 DB 主鍵一致，避免自增漂移。  
  - 讀取時進行基本 schema 驗證並回報缺失欄位。  
  - 環境變數可設定 `LOG_LEVEL`、`CONCURRENCY`、`DB_PATH`、`YAML_DIR`，程式內具備合理預設。

- **Concurrency Model**  
  - 預設每分類一個 async 任務（`asyncio.TaskGroup`），分類內以 `Semaphore` 控制併發（預設 1）。  
  - 共用 `aiohttp.ClientSession`，設定逾時與有限度重試。  
  - 任務級錯誤記錄後不中止其他分類。

- **Database Schema**  
  - `categories(id PK, name TEXT, enabled BOOLEAN, created_at TIMESTAMP)`  
  - `sources(id PK, title TEXT, xml_url TEXT UNIQUE, html_url TEXT, category_id FK, enabled BOOLEAN, etag TEXT, last_modified TEXT, fetch_interval_minutes INTEGER NULL, last_success_at TIMESTAMP NULL, last_error_at TIMESTAMP NULL, error_count INTEGER DEFAULT 0, created_at TIMESTAMP)`  
  - `urls(id PK AUTOINCREMENT, source_id FK, title TEXT, url TEXT UNIQUE, summary TEXT, description_raw TEXT, author TEXT, published TIMESTAMP, collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, result TEXT CHECK(result IN ('relevant','irrelevant','uncertain') OR result IS NULL), confidence TEXT CHECK(confidence IN ('high','medium','low') OR confidence IS NULL), evaluated_at TIMESTAMP NULL, content_hash TEXT NULL)`  
  - `summary` 建議清洗後截斷（約 200 字元），`description_raw` 保留原始描述但限制長度（約 200 字元）。  
  - 索引：`CREATE INDEX idx_urls_source_published ON urls(source_id, published DESC)`；啟用 `PRAGMA foreign_keys = ON`。  
  - 架設 `scripts/init_db.py` 建表，未來遷移放在 `migrations/`。

- **Fetching & Parsing**  
  - 使用 `aiohttp` + `async_timeout`，解析可選 `feedparser` 或自訂 `defusedxml`。  
  - 條件式請求：以 `If-None-Match` / `If-Modified-Since` 使用 DB 儲存值，收到 304 則跳過寫入並更新 `last_success_at`。  
  - 內容清洗：`summary` 去除 HTML、壓縮空白後截斷；`description_raw` 保留原字串並套用字元上限；缺摘要時允許 `summary` 為 `NULL`。  
  - 錯誤處理：HTTP、逾時、解析失敗分別記錄，更新 `error_count` 與 `last_error_at`。

- **Logging & Metrics**  
  - 採 `logging`，寫入 `logs/url_collection.log`（RotatingFileHandler）。  
  - 每輪顯示已處理來源數、成功/失敗/跳過（304）統計。  
  - 可選 DEBUG 模式儲存失敗來源的原始回應於 `logs/raw/`。

- **LLM Integration Prep**  
  - 目前不呼叫 LLM；`urls.result`、`urls.confidence`、`urls.evaluated_at` 預留未來批次寫入。  
  - DB 層提供更新函式以 `url` 或 `id` 更新評估結果。  
  - 若需保留 prompt/response，另建 log 或表格（非 MVP 範圍）。

- **Command Interface**  
  - `python scripts/opml_to_yaml.py --input raw-base/RAW.opml --outdir .`  
  - `python scripts/init_db.py --db db/rss.db --config-dir .`  
  - `python main.py`（可選參數 `--db`, `--config-dir`, `--concurrency`, `--log-level` 覆寫預設）

- **Testing Guidelines**  
  - 單元測試：OPML 解析、YAML 驗證、DB 插入去重、抓取器 header 邏輯（使用 mock HTTP）。  
  - 整合測試：以小型 YAML fixture 對本地 mock feed 執行完整流程。  
  - CI 預留 `python -m pytest`，待測試完成後啟用。

- **Ops Notes**  
  - 套件版本寫於 `requirements.txt`（建議固定版本）。  
  - SQLite 儲存在 `db/`，確保 `.gitignore` 排除 DB 和 log。  
  - 重跑流程：更新 YAML 後，執行 `main.py` 重抓即可；必要時清理 `logs/`。  
  - 重大 schema 變更前備份 `rss.db`。

- **Future Extensions（非本期範圍）**  
  - 導入排程器利用 `fetch_interval_minutes` 動態抓取。  
  - 建立歷史 LLM 評估表支援多模型比較。  
  - 提供 HTTP API 以類別輸出最新 URL。
