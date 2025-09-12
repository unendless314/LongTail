# TECH_DESIGN — Phase 11 技術架構與資料流

## 核心模組（最小 3 層）
- crawler/: 抓取與渲染（靜態→選擇器→JS），讀 Profile 的 wait_for/回退策略；可產生 HTML/DOM 快照。
- content_engine/: Extractor + Selector
  - Extractor：區塊切割、反巢狀（父子重疊只留最具體）、輕量去重（shingle/句段相似度）。
  - Selector：依 Profile 的 target_elements/excluded_selector 聚焦，必要時回退到通用選擇器。
- bench/: 離線回放與對比（讀快照、切換 Profile/Variant、輸出報表）。

## 資料流
URL → crawler.fetch → snapshot(HTML/DOM) → content_engine.extract → candidates
→ selector.apply(profile) → content → postprocess(clean/normalize)
→ output(Markdown) + sidecar(JSON: profile, variant, features, reasons, fallbacks, timings)

## 關鍵技術點
- 渲染就緒：wait_for 模板（article/p 計數、特定節點存在）、滾動策略、超時上限與原因碼。
- 反巢狀：對候選節點做父子檢查，若父包含子且皆命中，僅保留子節點。
- 去重：以 5–7 字 shingle 計數或簡易 SimHash，移除重覆片段與跨塊重複。
- 回退鏈：specific → classes/ids → content-area → main/.content → URL 變體 → JS 渲染。

## 介面定義（摘要）
- ProfileLoader.load(domain) → Profile
- Crawler.fetch(url, profile) → Snapshot {html, dom_meta, timings}
- Extractor.extract(snapshot, profile) → List[Block]
- Selector.select(blocks, profile, variant) → Selection {markdown, reasons, features}
- Bench.run(urls, profile, variant, mode=snapshot|replay) → Report

## Sidecar JSON（示例）
{
  "url": "https://example.com/x",
  "profile": "medium.yaml",
  "variant": "v1",
  "strategy_path": ["specific_article", "classes"],
  "features": {"len": 2431, "paragraphs": 12, "link_density": 0.04},
  "fallback": "js_render",
  "timings_ms": {"static": 600, "selector": 900, "js": 0}
}

## 觀測與日誌
- 事件：fetch_started/selector_applied/scored/fallback_triggered/output_written。
- 統計：成功率、回退命中率、90/95/99 延遲、常見錯誤分類。

