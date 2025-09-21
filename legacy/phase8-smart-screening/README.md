# Phase 8 Smart Screening

兩階段智能篩選系統，用於從 Web3 RSS 文章中高效發現加密貨幣項目資訊。

## 快速開始

### 1. 初始化配置
```bash
# 初始化 .env 配置檔案
python3 config.py --init

# 互動式設定 API keys
python3 config.py --setup

# 檢查配置狀態
python3 config.py --check
```

### 2. 初始化數據庫
```bash
python3 scripts/init_database.py
```

### 3. 抓取 RSS 文章
```bash
# 日常更新 (推薦 - 智能錯誤上限)
python3 scripts/fetch_update.py

# 首次初始化或完整抓取 (無錯誤上限)
python3 scripts/fetch_all.py
```

### 4. 配置 API Keys (可選)

**🚀 快速開始**:
```bash
# Mock 模式 (無需 API key)
python3 cli.py --llm mock

# 真實 API (互動式設定)
python3 config.py --setup
python3 cli.py --llm claude  # 推薦: 最經濟
```

**💰 API 選擇**:
- **Claude Haiku**: ~$0.05/1000篇 - **推薦**
- **OpenAI GPT-5-mini**: ~$0.40/1000篇
- **Mock 模式**: 免費測試

**🔒 .env 配置**: 統一環境變數配置，支援 API keys、RSS 參數、System Prompts、所有調教參數，詳見 [配置指南](CONFIGURATION.md)

### 5. 執行智能篩選
```bash
# 使用新的統一 CLI (推薦)
python3 cli.py

# 或使用原始測試模式
cd src/stage1 && python3 integration_test.py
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

## CLI 使用說明

### 新的統一介面
```bash
# 顯示系統資訊
python3 cli.py --info

# 檢查系統狀態
python3 cli.py --status

# 設定 API keys
python3 cli.py --setup-keys

# 啟動互動模式
python3 cli.py --llm openai    # 使用 OpenAI
python3 cli.py --llm claude    # 使用 Claude  
python3 cli.py --llm mock      # 使用 Mock (預設)
```

**互動模式功能**:
- ✅ 批次處理控制 (用戶確認每個批次)
- ✅ 即時進度顯示和統計
- ✅ 智能操作推薦
- ✅ 錯誤處理和恢復
- ✅ 結果匯出功能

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

## 配置管理

### 📝 System Prompts
系統支援完全可配置的 AI 提示詞：

```
prompts/
├── stage1_system.txt        # Stage1 篩選提示詞
├── stage2_system.txt        # Stage2 分析提示詞
├── stage1_example.txt       # Stage1 撰寫指南
└── stage2_example.txt       # Stage2 撰寫指南
```

### 🎛️ 可配置參數
- **API Keys**: OpenAI, Claude
- **LLM 設定**: 模型、tokens、temperature
- **RSS 抓取**: 超時、重試、間隔、User-Agent
- **批次處理**: 大小、重試、成本控制
- **System Prompts**: 完全自訂 AI 分析邏輯
- **存儲路徑**: 資料庫、內容、結果目錄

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
- ✅ Stage 1 篩選模組 (100%) - **新增統一 CLI 介面**
- ✅ 批次處理和用戶介面 (100%) - **互動式控制完成**
- 🚧 Stage 2 分析模組 (架構完成，待實現)

### 🎉 最新更新
- ✅ 統一 CLI 介面 (`cli.py`)
- ✅ 完全 .env 配置系統 (`config.py`)
- ✅ 可配置 System Prompts (`prompts/`)
- ✅ 互動式批次處理控制
- ✅ 用戶確認和進度追蹤
- ✅ 多 LLM 支援 (OpenAI, Claude, Mock)
- ✅ 60+ 個可配置參數

## 相關文檔

### 用戶文檔
- [配置管理指南](CONFIGURATION.md) - API keys 和系統配置
- [README.md](README.md) - 基本使用說明 (本檔案)

### 技術文檔  
詳細技術文檔請參見 `docs/` 目錄：
- `docs/PRD.md` - 產品需求文檔
- `docs/ENHANCEMENT_ROADMAP.md` - 功能增強路線圖
- `docs/specs/` - 詳細技術規格