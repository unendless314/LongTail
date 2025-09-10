# 🚀 加密貨幣項目智能發現系統

> **自動將網路文章轉換為結構化的加密貨幣項目資料庫，幫助您發現下一個潛力項目**

## ✨ 核心價值

- **🎯 精準篩選**: 基於 AI 預篩選的 410+ 高價值加密貨幣相關文章
- **🤖 智能提取**: 自動從網頁內容中提取項目名稱、技術特點、代幣資訊等關鍵數據  
- **📊 結構化輸出**: 生成統一格式的項目資料，便於分析和比較
- **🔄 全程備份**: 保留原始網頁內容，確保資料完整性和可追溯性
- **📊 觀察性系統**: 完整的事件日誌、進度追蹤和分析報告 (Epic 7)

## 🚀 快速開始

### 1. 環境準備
```bash
# 安裝依賴
pip install crawl4ai>=0.7.0 openai>=1.0.0 anthropic>=0.21.0

# 配置 API Key 和觀察性設定
cp .env.example .env
# 編輯 .env 文件，填入您的 OpenAI API Key

# 新增的 Epic 7 觀察性配置項：
# PROGRESS_DB_PATH=data/progress.db          # 進度追蹤數據庫
# ENABLE_EVENT_LOGGING=true                 # 啟用事件日誌記錄
# REPORT_GENERATION=manual                  # 報告生成模式 (manual|auto|off)
```

### 2. 立即運行
```bash
# 處理高信心度項目
python src/main.py --confidence high

# 生成分析報告
python src/main.py --confidence high --generate-report

# 限制處理數量（用於測試）
python src/main.py --confidence high --limit 10

# 乾燥運行（查看會處理哪些文章）
python src/main.py --confidence high --dry-run
```

## 📋 輸出範例

處理完成後，您將得到兩類文件：

```bash
data/
├── output/
│   ├── raw/                    # 原始網頁 Markdown
│   │   └── 2024/01/
│   │       └── 123_defillama_tvl-reaches-new-high.md
│   └── processed/              # AI 提取的結構化項目資訊
│       └── 2024/01/
│           └── 123_defillama_tvl-reaches-new-high.md
├── logs/                       # 事件日誌 (Epic 7)
│   ├── system/events-2024-01-15.jsonl
│   ├── crawl/events-2024-01-15.jsonl
│   └── llm/events-2024-01-15.jsonl
├── analytics/                  # 分析報告 (Epic 7)
│   └── report_2024-01-15.json
└── progress.db                 # 進度追蹤數據庫 (Epic 7)
```

**AI 處理後的結構化輸出範例**：
```markdown
# DefiLlama TVL 突破新高分析

## 項目概要
- **項目名稱**: DefiLlama
- **項目類型**: DeFi 數據聚合平台
- **代幣符號**: 暫無原生代幣
- **核心功能**: TVL 追蹤、協議分析

## 技術特點  
- 多鏈數據聚合
- 實時 TVL 監控
- 開源透明
...
```

## 🎯 使用場景

### 對於加密投資者
- **項目發掘**: 從海量文章中自動提取新項目資訊
- **趨勢分析**: 識別熱門技術和市場動向
- **盡職調查**: 獲得項目基本資料作為研究起點

### 對於研究機構
- **市場監控**: 系統性追蹤加密貨幣生態發展
- **數據建構**: 建立結構化的項目資料庫
- **報告生成**: 為研究報告提供數據支撐
- **性能分析**: 透過 Epic 7 分析報告追蹤處理效率和成本

## 📊 觀察性與分析 (Epic 7)

系統提供完整的觀察性功能，幫助您監控和分析處理過程：

### 進度追蹤
- **實時進度**: 顯示當前處理進度、速率和預估完成時間
- **狀態管理**: 自動追蹤每篇文章的處理狀態（待處理/處理中/成功/失敗）
- **斷點續傳**: 支援中斷後從上次停止處的繼續處理

### 事件日誌
- **JSONL 格式**: 結構化日誌便於分析
- **類別分類**: 系統、爬取、LLM、儲存事件分別記錄
- **日界線輪轉**: 按日期自動分割日誌文件

### 分析報告
- **日報告**: 包含處理統計、成功率、錯誤分析
- **性能指標**: 平均處理時間、吞吐量統計
- **成本估算**: Token 使用和 API 費用估算

### 使用範例
```bash
# 查看當日處理統計
python src/main.py --confidence high --generate-report

# 查看分析報告
cat data/analytics/report_$(date +%Y-%m-%d).json

# 監控事件日誌
tail -f data/logs/system/events-$(date +%Y-%m-%d).jsonl
```


## 📚 文檔導航

### 🎯 產品理解
- **[產品需求文檔](docs/PRD.md)** - 功能需求和業務目標

### 🏗️ 技術實現  
- **[系統架構文檔](docs/SYSTEM_ARCHITECTURE.md)** - 系統架構和設計原理
- **[API 參考手冊](docs/IMPLEMENTATION_REFERENCE.md)** - 完整開發接口文檔

### 📈 項目管理
- **[開發路線圖](docs/ROADMAP.md)** - 版本規劃和開發進度

---

**🚧 專案狀態**: 開發中 - LongTail 專案 Phase 9  
**📧 問題回報**: 發現問題請在 GitHub Issues 中提交  
**🤝 貢獻指南**: 歡迎提交 Pull Request 或功能建議