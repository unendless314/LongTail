# 系統設計（文字版）

## 架構模組
- Watchers：CT Logs、DNS、RSS/Atom、Change-Watch（HTTP 差異）。
- Extractor：從文本與 feeds 抽取 object_id（地址/交易、ENS、CID、commit、semver、邀請連結、網域）。
- Deduper：以 object_id 與 eTLD+1 合併，套用冷卻策略。
- Verifier：在 ±72h 視窗內做點查（鏈上、Release/CI、Infra、Social）。
- Classifier：依規則產出 L0/L1/L2/L3 與披露標籤。
- Publisher：寫入儲存、產生每日/即時摘要輸出。
- Storage/Index：Postgres(JSONB) +（選配）Meilisearch。

## 資料流程
CT/DNS → Feed 探測 → 抓取/解析 → 抽取 object_id → 去重/冷卻 → 佐證（2-of-4）→ 分級 → 發布。

## 儲存與索引
- 表/集合：cards、sources、verifications、events。
- 查詢：依 object_id、eTLD+1、時間窗、等級與披露標籤。

## 可靠性與成本
- 輪詢間隔：CT/DNS 5–10m；RSS 5–15m；變更 15–30m。
- 節流：域名/來源併發上限；退避重試；快取 ETag/Last-Modified。
- 觀測：處理延遲、抓取錯誤率、2-of-4 命中率。

