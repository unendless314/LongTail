# Crawler Policy (Step 2)

本文件定義 Step 2 的爬蟲策略與失敗語義（policy 級）。技術示例仍見 `docs/CRAWLER_RECIPES.md`。

## 目標
- 高成功率：優先抓到可解析的純文字內容。
- 合規優先：尊重 robots.txt，域名級速率限制。
- 成本可控：預設不啟用 LLM 解析，必要時再開。

## 策略總覽
- 主力：Crawl4AI（預設禁用 LLM extraction，僅做高品質提取/Markdown 化）。
- 備援：requests + BeautifulSoup（簡單頁面與降級方案）。
- MIME：僅允許 `text/html`, `application/xhtml+xml`, `text/plain`，可選 `text/markdown`；預設拒收 `application/pdf` 等二進位格式。
- 限流：每域名最大並行 2、同域名請求間隔 ≥ 1s。
- robots：預設 MUST 尊重 robots.txt；嚴禁默默繞過。可選的 override 僅限本地除錯＋明確白名單。
- 長度：對提取到的「純文字」做字數上限裁切（`MAX_CONTENT_LENGTH`），並寫入外掛檔（gzip）。

## 環境變數（.env）
- `ENABLE_CRAWL4AI=true`：啟用主力爬蟲
- `CRAWL4AI_USE_LLM=false`：預設關閉 LLM 提取（節省成本）
- `CONCURRENT_REQUESTS=3`：全局最大併發
- `CRAWLER_DELAY=1.0`：同域名呼叫間隔秒數
- `MAX_CONTENT_LENGTH=50000`：純文字最大長度（超過即裁切）
- `CRAWL_MAX_RETRIES=3`：最大重試次數（指數退避 1s/2s/4s）
- `CRAWL_TIMEOUT_S=30`：單請求超時秒數
- `CRAWL_MAX_REDIRECTS=3`：最大重定向次數
- `ACCEPT_MIME_TYPES=text/html,application/xhtml+xml,text/plain`：允許的 MIME 列表
- `USER_AGENT=Phase6Crawler/1.0 (+https://example.org/contact)`：預設 UA（請填入實際聯絡頁）
- `RESPECT_ROBOTS_TXT=true`：預設尊重 robots
- `ROBOTS_OVERRIDE_ENABLED=false`：預設關閉繞過
- `ROBOTS_OVERRIDE_ALLOWLIST_PATH=docs/crawler_allowlist.txt`：繞過白名單（本地除錯用；PR 記錄理由與有效期）

## LLM extraction（預設關閉）
- Step 2 主要任務是「抓原始內容並外掛存儲」，不是語義總結，因此 LLM 提取預設關閉。
- 若特定站點動態內容或阻擋導致純文字品質差，可針對該站點白名單開啟 LLM 提取（僅在必要情況）。

## 失敗與重試語義
- 重試：遇到暫時性錯誤（5xx/連線超時/429）時，最多 `CRAWL_MAX_RETRIES` 次，指數退避（1s→2s→4s）。
- 立即放棄：明確 4xx（除 429）不重試。
- robots 禁止：`robots_allowed=false` 並不抓取內容。
- JSONL 記錄：
  - 無論成功與否，都 MUST 寫出一筆到 JSONL（便於衡量成功率與回補）。
  - 失敗行（`crawl_success=false`）的三元組策略：
    - `content_path` 指向一個占位檔（空內容 `.txt.gz`），便於後續稽核與對齊檔案集合；
    - `text_length=0`，`checksum_sha256` 為空字串 SHA-256（`e3b0c442...b855`）。
  - `extraction_metadata.status_code`、`robots_allowed` 應填入實際觀察值（無 HTTP 回應者以 0 表示）。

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

