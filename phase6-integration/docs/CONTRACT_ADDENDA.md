# Contract Addenda

本文件補充契約細節，屬於規範性（normative）。與 `docs/api/*.schema.json` 一同構成約束。

## A1. Project ID 規則 v1（Step 3）

- 目標：產生穩定、可重算的 `projects[].id`，跨 run 一致，不依賴 `run_id`。
- 規則：
  - 若存在官方網站：取 eTLD+1（主域名），`id = proj_{sha256(domain)[:6]}`。
  - 否則：取經正規化的名稱 `normalized_name`，`id = proj_{sha256(normalized_name)[:6]}`。
  - 碰撞：極少見時追加 `-a/-b` 或擴至 8 碼。
- 正規化：
  - 名稱：小寫、ASCII fold、去標點與常見後綴（如 protocol/labs/dao/finance 等）、壓縮空白、可 `slug` 化。
  - 網域：小寫、移除 `www`、punycode 正規、去尾斜線，取 eTLD+1。
- 追溯：在 `projects[].analysis.id_basis` 寫入 `{type: 'domain'|'name', value: 'foo.io'|'normalized_name', algo: 'sha256-6', version: 'v1'}`。
- 版本：日後若更改算法，提升 `version` 並在變更說明列出遷移策略；讀者端可用 Adapter 對齊。

## A2. Step 2 失敗占位檔與 JSONL 記錄

- 規則：無論成功與否，每篇輸入必須在 JSONL 產生一行（成功/失敗）。
- 失敗行（`crawl_success=false`）要求：
  - `content_path` 指向空內容占位檔（gzip），採通用共享檔案：
    - 空字串的 SHA‑256：`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
    - 路徑：`data/content/e3/e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855.txt.gz`
  - `text_length = 0`
  - `checksum_sha256` 為上述空字串 SHA‑256
  - `extraction_metadata.status_code`：無 HTTP 回應時填 0
  - `extraction_metadata.robots_allowed`：依實際檢查結果填布林
- 成功行則照一般規則產生三元組（外掛存儲）與欄位。

備註：占位檔是共享檔，避免重複寫入；實作時可先確保該檔存在（若不存在以空內容建立）。

