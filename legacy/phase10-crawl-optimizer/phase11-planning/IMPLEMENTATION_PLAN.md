# IMPLEMENTATION_PLAN — 落地計畫與驗收標準

## Sprint 1（1–2 天）— 站點化 + 抽取品質
- Profiles：建立 `profiles/site-profiles/` 與基本 YAML（medium、hackernoon、generic），含 fallback_chain、excluded_selector、wait_for。
- Extractor：實作反巢狀與輕量去重（shingle），提供簡單統計（刪除段落數、重複比）。
- 渲染模板：就緒條件與超時/滾動策略可配置，落盤 timings 與原因碼。

驗收：
- 在 50 篇樣本上，成功抽取率 ≥ 80%，重複句段比 ≤ 5%。
- 90p 時間預算：靜態≤1s，選擇器≤2s，JS≤5s。

## Sprint 2（1–2 天）— 離線快照與 Bench
- 快照：crawler 輸出 HTML/DOM 到 `snapshots/<id>/raw.html`。
- Replay：bench 重放快照，切換 Profile/Variant，輸出 side-by-side 與 sidecar JSON。
- 報表：彙總成功率、重複率、回退命中率、延遲分佈。

驗收：
- 同一快照 + Profile/Variant，replay 結果可重現（hash 不變）。
- 以 matrix 對比 v0→v1 指標改善達 PRD 目標。

## 風險與緩解
- 站點差異大：以 YAML 覆寫策略，先支援 Top 3 網域。
- 性能瓶頸：限制 per-domain 並發，採用工作者池重用 crawler。
- 規則迭代慢：靠快照/bench 提升實驗迭代速度，縮短回饋迴路。

