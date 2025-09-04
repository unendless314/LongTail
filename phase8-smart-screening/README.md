# Phase 8 Smart Screening

兩階段智能篩選系統，用於從 Web3 RSS 文章中高效發現加密貨幣項目資訊。

## 快速開始

### 1. 初始化數據庫
```bash
python3 scripts/init_database.py
```

### 2. 抓取 RSS 文章
```bash
# 日常更新 (推薦 - 智能錯誤上限)
python3 scripts/fetch_update.py

# 首次初始化或完整抓取 (無錯誤上限)
python3 scripts/fetch_all.py
```

### 3. 執行 Stage 1 篩選
```bash
cd src/stage1
python3 integration_test.py
```

## 系統架構

```
Stage 1: 標題快速篩選 (200 tokens/文章, 85% 準確率目標)
  └── 篩選出 10-20% 相關文章進入 Stage 2

Stage 2: 深度內容分析 (5K tokens/文章, 80% 完整度目標)  
  └── 提取結構化項目數據
```

## 數據存儲

- **SQLite 索引**: `data/index.db` - 元數據和處理狀態
- **文章內容**: `data/content/YYYY/MM/` - 按日期組織的文件存儲
- **分析結果**: `data/results/` - Stage 2 結構化輸出

## 主要命令

### RSS 管理
```bash
# 檢查 RSS 源狀態
sqlite3 data/index.db "SELECT COUNT(*) FROM sources WHERE active = 1;"

# 查看文章統計
sqlite3 data/index.db "SELECT COUNT(*) as total, COUNT(CASE WHEN stage1_processed = 1 THEN 1 END) as processed FROM articles_index;"

# 檢查源的成功/失敗狀態
sqlite3 data/index.db "SELECT COUNT(*) as total, COUNT(CASE WHEN last_success IS NOT NULL THEN 1 END) as successful FROM sources WHERE active = 1;"

# 查看需要更新的源 (超過24小時)
sqlite3 data/index.db "SELECT COUNT(*) FROM sources WHERE active = 1 AND (last_success IS NULL OR last_success < datetime('now', '-24 hours'));"
```

### 模組測試
```bash
# 測試 RSS 抓取模組
cd src/rss_sources && python3 integration_test.py

# 測試 Stage 1 篩選模組  
cd src/stage1 && python3 integration_test.py
```

### 數據庫操作
```bash
# 重置數據庫 (危險操作)
python3 scripts/init_database.py --reset

# 數據庫管理工具
python3 scripts/db_manager.py --help
```

## 處理流程

1. **RSS 源管理** (`src/rss_sources/`)
   - 從 RAW.opml 匯入 600+ Web3 RSS 源
   - 自動抓取文章內容並去重

2. **Stage 1 篩選** (`src/stage1/`)
   - 基於標題的快速 AI 篩選
   - 批次處理，支援斷點續傳

3. **Stage 2 分析** (待實現)
   - 深度內容分析
   - 提取結構化項目資料

4. **結果存儲** (`src/storage/`)
   - 雙重存儲策略：SQLite + JSON
   - 災難恢復和數據備份

## 性能指標

- **處理吞吐量**: Stage 1 約 50 篇/批次 (2-3 分鐘)
- **成本優化**: 相比直接處理節省 75% token 成本  
- **發現目標**: 預期發現 50+ 高價值加密貨幣項目

## 數據源

使用 **RAW (RSS Aggregator for Web3)** 作為數據源，包含：
- 300+ 直接項目源 (L1/L2 鏈、DApps、開發工具)
- 120+ GitHub 更新源
- 10+ 媒體/聚合器 (CoinDesk, Messari)
- 30+ 研究/VC 源

## 系統要求

- Python 3.8+
- SQLite 3
- 網路連接 (抓取 RSS)

## RSS 抓取策略

### 使用場景選擇

**日常更新（推薦）：**
```bash
python3 scripts/fetch_update.py        # 智能錯誤上限，只處理需要的源
```

**首次初始化或完整抓取：**
```bash
python3 scripts/fetch_all.py           # 無錯誤上限，處理所有源
```

**定期更新判斷：**
```bash
# 檢查有多少源需要更新（超過24小時算過期）
sqlite3 data/index.db "SELECT COUNT(*) FROM sources WHERE active = 1 AND (last_success IS NULL OR last_success < datetime('now', '-24 hours'));"

# 如果數量 > 0，執行智能更新
python3 scripts/fetch_update.py
```

## 故障排除

### 常見問題

**Q: RSS 抓取失敗？**
```bash
# 檢查錯誤日誌
tail logs/fetch_update.log
tail logs/fetch_all.log

# 手動測試單個源
cd src/rss_sources && python3 rss_fetcher.py
```

**Q: 數據庫錯誤？**
```bash
# 驗證數據庫完整性
sqlite3 data/index.db "PRAGMA integrity_check;"

# 重新初始化
python3 scripts/init_database.py --reset
```

**Q: Stage 1 處理失敗？**
```bash
# 檢查未處理文章數量
sqlite3 data/index.db "SELECT COUNT(*) FROM articles_index WHERE stage1_processed = 0;"

# 重新運行篩選
cd src/stage1 && python3 stage1_batch_processor.py
```

## 開發狀態

- ✅ RSS 源管理系統 (100%)
- ✅ 數據存儲架構 (100%) 
- ✅ Stage 1 篩選模組 (90%)
- 🚧 Stage 2 分析模組 (架構完成，待實現)
- 🚧 批次處理自動化 (需用戶確認機制)

## 相關文檔

詳細技術文檔請參見 `docs/` 目錄：
- `docs/PRD.md` - 產品需求文檔
- `docs/ENHANCEMENT_ROADMAP.md` - 功能增強路線圖
- `docs/specs/` - 詳細技術規格