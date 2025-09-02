# Crawler Policy (Step 2)

本文件定義 Step 2 的爬蟲策略與失敗語義（policy 級）。技術示例仍見 `docs/CRAWLER_RECIPES.md`。

## 目標
- 高成功率：優先抓到可解析的純文字內容。
- 合規優先：尊重 robots.txt，域名級速率限制。
- 成本可控：預設不啟用 LLM 解析，必要時再開。

## 策略總覽

### 三層爬蟲架構
- **主力：Crawl4AI**（預設禁用 LLM extraction，僅做高品質提取/Markdown 化）
- **備援：LiveFetcher**（requests + BeautifulSoup，簡單頁面與降級方案）
- **測試：StubFetcher**（無網路測試模式，產生確定性結果）
- **自動降級**：Crawl4AI 不可用時自動退回 LiveFetcher，LiveFetcher 不可用時退回 StubFetcher

### 核心策略
- **MIME 控制**：僅允許 `text/html`, `application/xhtml+xml`, `text/plain`；預設拒收二進位格式
- **速率限制**：基於滑動窗口的域名級速率限制，預設每分鐘每域名最多 30 請求
- **合規性**：MUST 尊重 robots.txt；可選的 override 僅限本地除錯＋明確白名單
- **重複處理**：URL 標準化與標題正規化進行文章去重，節省爬取成本
- **內容限制**：對提取到的「純文字」做字數上限裁切，並寫入外掛檔（gzip）

## 環境變數（.env）

### 爬蟲模式設定
- `CRAWL_MODE=stub`：爬蟲模式選擇 (`stub`|`live`|`crawl4ai`)
- `ENABLE_CRAWL4AI=true`：啟用主力爬蟲
- `CRAWL4AI_USE_LLM=false`：預設關閉 LLM 提取（節省成本）

### 速率限制與重試
- `CONCURRENT_REQUESTS=3`：全局最大併發
- `RATE_LIMIT_WINDOW_SECONDS=60`：速率限制時間窗口（秒）
- `RATE_LIMIT_MAX_REQUESTS=30`：每個時間窗口內每個域名的最大請求數
- `CRAWLER_DELAY=1.0`：同域名呼叫間隔秒數
- `CRAWL_MAX_RETRIES=3`：最大重試次數（指數退避）
- `RETRY_BACKOFF_MS=1000`：重試指數退避基礎延遲（毫秒）
- `CRAWL_TIMEOUT_S=30`：單請求超時秒數

### 內容處理
- `MAX_HTML_BYTES=500000`：單頁面最大下載位元組數
- `ALLOWED_CONTENT_TYPES=text/html,application/xhtml+xml,text/plain`：允許的 MIME 列表
- `USER_AGENT=Mozilla/5.0 (compatible; Phase6Crawler/1.0)`：預設 UA

### robots.txt 合規性
- `RESPECT_ROBOTS_TXT=1`：預設尊重 robots
- `ROBOTS_OVERRIDE_ENABLED=false`：預設關閉繞過
- `ROBOTS_OVERRIDE_ALLOWLIST_PATH=docs/crawler_allowlist.txt`：繞過白名單（本地除錯用）

### 去重與最佳化
- `ENABLE_DEDUPLICATION=1`：啟用文章去重（1=是，0=否）
- `FORCE_RECRAWL=0`：強制重新爬取，跳過冪等性檢查（僅限測試）

## LLM extraction（預設關閉）
- Step 2 主要任務是「抓原始內容並外掛存儲」，不是語義總結，因此 LLM 提取預設關閉。
- 若特定站點動態內容或阻擋導致純文字品質差，可針對該站點白名單開啟 LLM 提取（僅在必要情況）。

## 失敗與重試語義

### 重試策略
- **暫時性錯誤**：5xx/連線超時/429 觸發重試，最多 `CRAWL_MAX_RETRIES` 次
- **指數退避**：基於 `RETRY_BACKOFF_MS` 進行指數退避（1s→2s→4s→8s）
- **立即放棄**：明確 4xx（除 429）不重試，robots.txt 禁止不重試
- **三層降級**：Crawl4AI 失敗 → LiveFetcher → StubFetcher（測試模式）

### 速率限制語義
- **域名級限制**：基於 eTLD+1 域名進行滑動窗口速率限制
- **自動延遲**：超過速率限制時自動計算並執行延遲
- **並發安全**：多執行緒環境下的執行緒安全速率限制

### 去重與最佳化
- **URL 標準化**：移除追蹤參數、正規化協定/域名/路徑
- **標題正規化**：跨來源重複檢測，移除常見前綴/後綴
- **冪等性復用**：自動檢索並複用先前爬取的相同內容
- **統計追蹤**：詳細記錄去重統計與處理效率

### JSONL 記錄語義
- **強制寫入**：無論成功與否，都 MUST 寫出一筆到 JSONL
- **失敗處理**：`crawl_success=false` 的三元組策略：
  - `content_path` 指向占位檔（空內容 `.txt.gz`）
  - `text_length=0`，`checksum_sha256` 為空字串 SHA-256
- **元數據記錄**：`extraction_metadata` 包含完整的爬取統計與錯誤資訊
- **冪等性標記**：複用記錄包含原始爬取資訊與複用追蹤

## 內容處理與外掛存儲
- 純文字正規化：UTF‑8、NFC、去 NUL、壓縮連續空白、保留段落換行。
- 長度裁切：若超過 `MAX_CONTENT_LENGTH`，僅保留前 N 字元（截斷）；
  - `text_length` 為實際寫入的字數；
  - `checksum_sha256` 計算於「未壓縮純文字的 UTF‑8 bytes」（與 `text_length` 一致），避免重壓縮影響校驗。
- 三元組：`content_path`（`data/content/{sha256[:2]}/{sha256}.txt.gz`）+ `text_length` + `checksum_sha256`。

## robots 策略
- 預設：MUST 尊重 robots.txt；User-Agent 使用 `USER_AGENT`。
- 例外（本地除錯）：
  - 僅在 `ROBOTS_OVERRIDE_ENABLED=true` 且 URL 在 `ROBOTS_OVERRIDE_ALLOWLIST_PATH` 白名單內時，才允許抓取；
  - 每次繞過需在 commit/PR 說明理由與有效期；不允許在生產環境開啟。

## 模組架構

爬蟲系統已進行模組化設計，避免代碼重複和維護問題：

### 核心模組
- **`core/robots.py`** - robots.txt 處理與 allowlist 功能
- **`core/rate_limit.py`** - 域名級速率限制系統  
- **`core/url_utils.py`** - URL 標準化與去重工具

### Fetcher 模組
- **`core/fetchers/stub.py`** - 測試模式 fetcher
- **`core/fetchers/live.py`** - 標準 HTTP fetcher (requests)
- **`core/fetchers/crawl4ai.py`** - 進階 fetcher (Crawl4AI)
- **`core/fetchers/factory.py`** - Fetcher 創建工廠
- **`core/fetchers/base.py`** - 基礎介面

### 向後相容
- **`core/crawler.py`** - 簡化的入口點，重新導出 `create_fetcher()`

**重要**：所有 fetcher 都使用統一的 robots 與 rate limiting 邏輯，確保行為一致性。

