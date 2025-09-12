# SIDECAR_SCHEMA — Phase 11 輸出 JSON 規格

檔名：`phase11-data/outputs/<variant>/<id>.json`

欄位說明
- `url` (string): 原始 URL。
- `title` (string, optional): 抽取到的標題（若可得）。
- `profile` (string): 使用的 site profile 檔名。
- `variant` (string): 使用的 variant 檔名或名稱。
- `strategy_path` (string[]): 選擇器回退鏈實際命中的步驟序列。
- `features` (object): 內容特徵（len、paragraphs、link_density、structure 等）。
- `fallback` (string|null): 最終採用的回退策略（如 `js_render`）。
- `timings_ms` (object): 各階段耗時（static/selector/js）。
- `created_at` (string): ISO8601 時間戳。
- `version` (object): 配置版本、程式版本（可選）。

範例
```json
{
  "url": "https://example.com/x",
  "profile": "medium.yaml",
  "variant": "v1.yaml",
  "strategy_path": ["specific_article", "content_classes"],
  "features": {"len": 2431, "paragraphs": 12, "link_density": 0.04},
  "fallback": null,
  "timings_ms": {"static": 600, "selector": 900, "js": 0},
  "created_at": "2025-09-12T09:30:00Z",
  "version": {"profiles": "1", "bench": "0.1.0"}
}
```

