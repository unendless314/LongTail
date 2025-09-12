# DEVELOPER_GUIDE — Phase 11 開發指引

## 專案結構
- `phase11-profiles/`：YAML 配置檔案（site-profiles/, variants/）
- `phase11-data/results/markdown/`：markdown 輸出檔案
- `sqlite_reader.py`：從 Phase 8 DB 讀取 URL
- `crawl_compare.py`：主程式

## 核心流程
```bash
# 1. 設定環境
export DB_PATH=/path/to/phase8/data/index.db

# 2. 執行 profile 對比
python crawl_compare.py --sample 10 --profiles medium,generic --variants v1
```

## 核心模組實作

### ProfileLoader (`src/profile_loader.py`)
- 載入 `phase11-profiles/site-profiles/*.yaml` 配置
- 依據 URL domain 選擇對應的 profile
- 載入 variants 設定

### Crawler (`src/crawler.py`) 
- Crawl4AI AsyncWebCrawler wrapper
- 支援 profile 的 wait_for 條件和 JS 渲染
- 回傳 markdown 內容

### ContentEngine (`src/content_engine.py`)
- 實作反巢狀邏輯（父子重疊只留子節點）
- 輕量去重演算法（移除重複句段）
- 依據 profile 的 excluded_selector 和 fallback_chain 處理

## 輸出格式
- **Markdown**: `{profile}_{variant}_{id}_{title}.md`
- **終端摘要**: 處理狀態、字數統計、耗時、策略路徑

## 驗收標準
- 成功產生不同 profile 配置的 markdown 檔案
- 成功抽取率 ≥ 80%，重複句段比 ≤ 5%
- 終端顯示清楚的處理統計信息

