**PRD v2 — Phase 16 URL Collection Module**

- **目的**：以最小模組取代 Phase 8 的 URL 收集功能，為後續 AI 模組提供穩定、輕量的資料來源。
- **範圍**：ChainFeeds `RAW.opml` → YAML 配置 → RSS 抓取 → SQLite 儲存；不涵蓋 API、UI、進階排程。
- **成功指標**：600 個來源在 <10 分鐘處理完；SQLite 可查到最新 URL；配置與來源啟用/停用以 YAML 控制。

- **核心流程**：`RAW.opml` 匯入 → 產生 `categories.yaml`、`rss-sources.yaml` → 讀 YAML → 串行或分類併行抓取 → 寫入 SQLite（去重）。
- **輸入**：`RAW.opml`、YAML 配置檔。**輸出**：`db/rss.db`（含 `categories`、`sources`、`urls`）。

- **功能需求**  
  - OPML → YAML：支援重新執行、保留既有 `id`/分類；可跳過停用項。  
  - 配置管理：`categories.yaml`、`rss-sources.yaml` 皆含 `enabled` 欄位，變更後重啟程式即生效。  
  - RSS 抓取：根據 `enabled` 來源抓取最新 entry；可依分類併發；錯誤不阻斷整體流程；回寫 `etag`、`last_modified` 以支援增量抓取。  
  - URL 儲存：`urls` 表 `UNIQUE(url)`，保留標題、摘要、作者、時間；記錄 `collected_at`。  
  - LLM 評估欄位：同一 URL 可直接存放 `result`（relevant / irrelevant / uncertain）與 `confidence`（high / medium / low），必要時更新 `evaluated_at`。  
  - 監控最小需求：stderr/log 顯示成功/失敗數、失敗原因摘要。

- **非功能需求**  
  - Python 3.11、`aiohttp`+`asyncio` 或同步 `requests` 起步皆可。  
  - 記憶體 <200MB；支援手動重跑（非常駐服務）。  
  - 失敗來源需顯示在日誌，並允許在 YAML 將其 `enabled: false`。  
  - 配置、資料庫皆可在本地 repo 中初始化；不提交 `.env`、`data/`、`logs/`。

- **資料庫設計**  
  - `categories(id, name, enabled)`  
  - `sources(id, title, xml_url UNIQUE, html_url, category_id FK, enabled, etag, last_modified, fetch_interval_minutes?, last_success_at?, last_error_at?, error_count?)`  
  - `urls(id, source_id FK, title, url UNIQUE, summary, author, published, collected_at, result, confidence, evaluated_at?, content_hash?)`  
  - 停用來源建議保留於 YAML 中（只增不刪），並透過 `enabled` 控制抓取。

- **操作腳本**  
  - `python scripts/opml_to_yaml.py`：輸出/更新 YAML。  
  - `python scripts/init_db.py`：建表、匯入 YAML 中的來源與分類。  
  - `python main.py`：讀 YAML，抓取 RSS，寫入 SQLite，輸出統計。  
  - `python tests/test_pipeline.py`（可選）：針對解析與寫庫做單元測試。

- **開發里程碑**  
  1. OPML 解析 & YAML 生成（1 天）：完成腳本與樣本輸出。  
  2. DB Schema & 初始化（1 天）：建表、驗證寫入。  
  3. RSS 抓取流程（2 天）：最小流程串接、去重、錯誤處理。  
  4. 測試與優化（1 天）：加上基本單測、整理 README/使用說明。