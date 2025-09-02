# Project Aggregation and IDs

這份文件用「白話」解釋：為什麼要做聚合？怎麼做？ID 怎麼產生？

## 現行政策（重要）
目前僅啟用「強信號」聚合：當且僅當官方網站的主域名（eTLD+1）相同時才合併為同一個 project。中/弱信號（名稱相似度、社群 handle 等）暫不啟用，保留未來升級空間。

對應設定：`.env` 可設 `AGGREGATION_POLICY=strong_only`（預設）。

影響：短期內可能保留部分重複專案（名稱像但官網不同或無官網時），以便後續觀察重複比例再決定是否開啟更進階規則。

## 為什麼需要聚合？
同一個新項目，可能被多篇文章、不同來源、不同標題提到。若不聚合，輸出會出現很多重複的專案，研究與追蹤都會很亂。

聚合的目標是：把「其實在講同一個專案」的多篇文章，合併成一筆 `project`，並把所有來源放到 `projects[].source_refs[]` 裡（保留血緣）。

## 核心概念（直觀版）
- 名稱像、官網一樣、社群帳號一樣 → 很可能就是同一個專案。
- 我們先把名稱/網址做「正規化」，再用簡單的規則判斷要不要合併。

## 正規化（Normalization）
- 名稱：統一成小寫、去掉符號和常見後綴（protocol/labs/dao/finance 等）、壓縮多餘空白，得到一個乾淨的 `normalized_name`（也可轉成 `slug`）。
- 網站：取 eTLD+1 主域名（`app.foo.io` → `foo.io`），忽略 `www`、大小寫、結尾斜線。
- 社群：把 Twitter(X)/Telegram/Discord/GitHub 的網址轉成統一的 handle（如 `https://x.com/Acme_Proj` → `acme_proj`）。

## 合併規則（現行啟用 = 強信號）
- 強匹配（啟用中）：主域名相同（同 eTLD+1）→ 合併。

（未啟用，保留未來選項）
- 中匹配：名稱相似度高（≥0.92）且 至少一個社群 handle 一樣 → 可設定為合併。
- 弱匹配：僅名稱相似度高 → 可設定為「不自動合併、僅標記可能重複」。

提示：若未來開啟中/弱信號，可在 `config/aggregation.yml` 配置名稱相似度門檻（建議 `NAME_SIM_THRESHOLD=0.92`）與停用詞清單。

## 合併後怎麼決定欄位？
- `name`：多個候選名稱中選最可信的（例如出現在官網標題的名稱）或出現次數最多者。
- `official_website`：有多個網址時，選最通用的主域（不是特定子域），且來源可信。
- `tags`：聯集去重，統一小寫。
- `source_refs[]`：合併所有來源（包含 `article_id/url/title`）。
- `confidence_score`：可做加權平均（依來源品質或模型信心）。
- 透明度：把合併決策與證據記錄到 `analysis.merge_trace[]`（規則、分數、來源）。

## 專案 ID 規則（要穩定、可重算）
- 有官網 → `proj_{sha256(eTLD+1)[:6]}`（用主域名的雜湊，6 碼）。
- 無官網 → `proj_{sha256(normalized_name)[:6]}`（用正規化名稱的雜湊，6 碼）。
- 記錄可追溯基準：在 `projects[].analysis.id_basis` 寫入 `{type: 'domain'|'name', value: 'foo.io'|'normalized_name', algo: 'sha256-6', version: 'v1'}`。
- 演進：若未來更改算法（例如擴至 8 碼或增強規則），提升 `version` 並於變更記錄中說明；讀者端可用 Adapter 對齊。
- 碰撞很少見；若發生：附上 `-a/-b` 或加長到 8 碼，並在 `analysis.aliases[]` 記錄其它別名/網站。
- 不把 `run_id` 放進 ID，確保跨多次執行是一致的（同一專案得到同一 ID）。

## 小例子
1. 文章 A：
   - 標題：Introducing Acme Protocol
   - 官網：https://acme.xyz
   - Twitter：https://twitter.com/Acme
2. 文章 B：
   - 標題：Acme Labs raises seed round
   - 網址：無官網，Twitter https://x.com/acme

正規化後：
- 名稱都接近 `acme`；Twitter handle 都是 `acme`；A 有官網 `acme.xyz`。
- 規則判斷：中匹配滿足（名稱相似 + 社群一致）→ 合併。
- 輸出：
  - `id = proj_{sha256('acme.xyz')[:6]}`
  - `name = Acme`（取可信名稱）
  - `official_website = https://acme.xyz`
  - `source_refs = [A, B]`

## 可選的增強
- 跨 run 穩定表：`data/catalog/projects_registry.json`（把已知主域名 → 穩定 ID/別名），能進一步減少碰撞與漂移。
- 額外訊號：白皮書、合約地址、docs 網域等，作為次要比對依據。

## Registry 結構與關係

### Registry 與 ID Basis 關係

項目註冊表（Projects Registry）建立在 `id_basis` 概念之上：

- **ID 生成**：每個項目的穩定 ID 基於 `id_basis.value`（domain 或 name）計算
- **跨 run 追蹤**：Registry 累積歷史數據，記錄每個項目的首次/最後發現時間
- **漂移檢測**：當同一 `id_basis.value` 產生不同 ID，或同一 ID 對應不同 `id_basis.value` 時觸發警告

### ID 長度升級策略

當前使用 6 位 SHA256 前綴（`proj_abc123`），未來可升級：

1. **碰撞檢測**：Registry 自動監測 `id_basis.value` 對應多個 ID 的情況
2. **升級觸發**：碰撞率達到閾值（建議 >1%）時考慮升級至 8 位（`proj_abc12345`）
3. **版本管理**：透過 `id_basis.version` 和 `hash_v` 追蹤算法版本
4. **向後相容**：舊 ID 保留在 `analysis.aliases[]` 中，確保可追溯性

### Registry 格式

- **JSON 格式**：完整 registry 結構，包含 metadata 和 entries 數組
- **JSONL 格式**：每行一個 entry，用於增量追加和分散處理
- **Schema 驗證**：透過 `docs/api/PROJECTS_REGISTRY.schema.json` 確保格式一致性

### 統計分析工具

使用 `python run.py stats project-summary` 分析：

- **重複率檢測**：by ID 和 by domain 的重複比例
- **漂移分析**：domain→多 ID 或 ID→多 domain 的異常情況
- **碰撞監測**：早期發現潛在 ID 碰撞問題
- **決策支援**：自動建議是否需要實作完整 Registry 系統

### 實作建議

**階段性實作**：
1. **統計階段**（已完成）：跨 run 分析工具，量化重複和漂移問題
2. **最小 Registry**：當統計數據顯示必要時，實作輕量級 JSONL 追加機制
3. **完整 Registry**：包含自動合併、衝突解決、Web UI 等進階功能

**觸發條件**：
- 跨 run 重複率 > 10-15%（by domain 或 by id）
- 觀測到明顯 ID/域名漂移（>5 個案例）
- 出現實際或疑似 ID 碰撞
