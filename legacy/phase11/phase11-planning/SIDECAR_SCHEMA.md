# SIDECAR_SCHEMA — 爬蟲過程資訊格式

## 用途
在終端顯示爬蟲統計信息，幫助用戶了解不同 profile 配置的量化效果和處理狀況。

## 輸出位置  
- 終端顯示：爬蟲完成後的摘要信息
- 可選檔案：`phase11-data/results/markdown/{profile}_{variant}_{id}_{title}.json`

## 欄位說明
- `url` (string): 原始 URL
- `title` (string, optional): 抽取到的標題
- `profile` (string): 使用的 site profile (如 "medium")  
- `variant` (string): 使用的 variant (如 "v1")
- `strategy_path` (string[]): 選擇器回退鏈實際命中的步驟
- `features` (object): 內容特徵統計
  - `len`: 抽取內容字數
  - `paragraphs`: 段落數量  
  - `link_density`: 連結密度
- `success` (boolean): 抽取是否成功
- `timings_ms` (object): 各階段耗時
- `created_at` (string): 處理時間戳

## 終端顯示範例
```
✓ medium/v1 | example.com/article | 2431字 12段 | 1.2s | article→content_classes
✗ generic/v1 | broken-site.com | 失敗: 超時 | 5.0s | timeout
```

## JSON 範例
```json
{
  "url": "https://example.com/article",
  "title": "Sample Article Title",
  "profile": "medium", 
  "variant": "v1",
  "strategy_path": ["specific_article", "content_classes"],
  "features": {"len": 2431, "paragraphs": 12, "link_density": 0.04},
  "success": true,
  "timings_ms": {"total": 1200, "crawl": 800, "extract": 400},
  "created_at": "2025-09-12T09:30:00Z"
}
```

