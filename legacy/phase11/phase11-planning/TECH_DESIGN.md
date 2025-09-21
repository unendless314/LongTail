# TECH_DESIGN — Phase 11 技術架構與資料流

## 核心模組（Profile 對比專用）
- **crawler/**: Crawl4AI wrapper，抓取與渲染（靜態→選擇器→JS），讀 Profile 的 wait_for/回退策略
- **content_engine/**: Extractor + Selector
  - **Extractor**: 區塊切割、反巢狀（父子重疊只留最具體）、輕量去重（shingle/句段相似度）
  - **Selector**: 依 Profile 的 target_elements/excluded_selector 聚焦，必要時回退到通用選擇器
- **profile_loader/**: YAML 配置載入，依 domain 選擇對應 profile

## 資料流（直接對比模式）
```
Phase8_DB → URLRecord → crawler.fetch(url, profile, variant) → content_engine.process
→ markdown_content + stats → output({profile}_{variant}_{id}_{title}.md)
→ terminal_summary(成功率, 字數, 耗時, 策略路徑)
```

## 關鍵技術點
- **渲染就緒**: wait_for 模板（article/p 計數、特定節點存在）、滾動策略、超時處理
- **反巢狀**: 對候選節點做父子檢查，若父包含子且皆命中，僅保留子節點
- **去重**: 以 5-7 字 shingle 計數或簡易 SimHash，移除重複片段與跨塊重複
- **回退鏈**: specific → classes/ids → content-area → main/.content → JS 渲染

## 介面定義
- `ProfileLoader.load(domain) → Profile`
- `Crawler.fetch_with_profile(url, profile, variant) → markdown_content`
- `ContentEngine.process(html, profile) → processed_content`
- `crawl_compare.main(sample_size, profiles, variants) → markdown_files`

## 終端統計格式（即時反饋）
```
✓ medium/v1 | example.com/article | 2431字 12段 | 1.2s | article→content_classes
✗ generic/v1 | broken-site.com | 失敗: 超時 | 5.0s | timeout
```

## 可選 JSON 輸出（除錯用）
```json
{
  "url": "https://example.com/x",
  "profile": "medium", "variant": "v1",
  "strategy_path": ["specific_article", "classes"],
  "features": {"len": 2431, "paragraphs": 12, "link_density": 0.04},
  "success": true,
  "timings_ms": {"total": 1200, "crawl": 800, "extract": 400}
}
```

