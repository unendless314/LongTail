# Storage Strategy

外掛存儲、checksum、保留策略。

## 存儲原則

不得嵌入內容；使用 `content_path` + `checksum_sha256` + `text_length`。
Sidecar 檔案僅包含 metadata。

壓縮與路徑：
- 壓縮格式：gzip（副檔名 `.txt.gz`）
- 儲存路徑模板：`data/content/{sha256[:2]}/{sha256}.txt.gz`

## 保留策略

TTL: 30 天
容量限制: 2GB  
清理頻率: 每週
**重要**: 不得刪除被引用內容檔

## Checksum 驗證

所有內容檔案使用 SHA-256 校驗和確保完整性：
- 計算對象：未壓縮的純文字（UTF‑8 bytes；經過正規化與裁切後的最終文本）。
- `text_length`：為實際寫入檔案的字數（裁切後）。
- `content_preview`：建議最長 2000 字元（與 schema 對齊），取自文本開頭。

失敗占位檔（Step 2）：
- 當 `crawl_success=false` 時，仍應生成一個空內容占位檔（gzip 壓縮），其 `text_length=0`，`checksum_sha256` 為空字串的 SHA‑256。
