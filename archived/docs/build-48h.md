# 48 小時 Build 計畫

## Day 1 — 基礎漏斗與資料
- Watchers 骨架：CT/DNS 偵測（介面）、RSS 探測與抓取（ETag/Last-Modified）。
- Extractor：regex 抽取 object_id；Deduper 冷卻策略（12h）。
- 資料模型：`standard-card` 實作與 JSON Schema 驗證。
- 規則：`rules/base.yml` 初值；煙霧測試與樣本。
- 交付：可將卡片寫入 Postgres(JSONB)；CLI demo：`radar ingest <url>`。

## Day 2 — 佐證、分級與輸出
- Verifier：±72h 視窗，2-of-4 classes（A/B/C/D）點查。
- Classifier：L0/L1/L2/L3 與披露標籤。
- Publisher：每日摘要（Markdown/JSON）與即時事件流（stdout/文件）。
- 儀表板：基礎 KPIs 指標管線；錯誤/延遲監控。
- 驗收：紅隊用例通過；冷卻與去重可觀察；端到端從 CT/DNS → 發布成功。

