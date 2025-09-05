# Phase 9 URL-to-Markdown 爬蟲工具

## 功能範圍
**輸入**: CSV 文件（從 Phase 8 匯出的已篩選 URL 清單）  
**輸出**: 本地 Markdown 文件  
**核心**: 單純的 URL → Markdown 轉換器

## 設計原則
- **單一職責**: 只負責爬取和格式轉換
- **輕量化**: 避免複雜邏輯，專注核心功能  
- **可組合**: 產出標準 Markdown，供後續 phase 使用

## 工具選擇
- **Crawl4AI**: 主要爬蟲工具
- **批次處理**: 支援斷點續傳
- **錯誤處理**: 簡單的失敗重試機制

## 預期數據規模
- Phase 8 篩選出 410 篇 relevant 文章
- 477 篇 uncertain（可選處理）

## 目錄結構
```
src/
├── csv_reader.py      # 讀取 CSV 輸入
├── crawler.py         # 爬蟲核心邏輯  
└── markdown_saver.py  # 保存 Markdown

data/
├── input/             # CSV 文件
└── output/            # Markdown 文件
```

## 成功指標
- 能夠批次處理 CSV 中的 URL
- 穩定轉換為 Markdown 格式
- 基本的錯誤處理和重試機制
- 進度追蹤和統計報告