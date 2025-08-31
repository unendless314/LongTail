# Phase 6 - 技術規格總覽

## 📚 文檔導航

Phase 6 智能分析系統的技術文檔已模塊化拆分，便於維護和查閱：

### 🏗️ 核心設計文檔
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - 系統架構設計
  - 檔案交換架構原理
  - 處理流程概覽
  - 分階段演進策略

### 💾 數據處理文檔  
- **[DATA_SOURCES.md](DATA_SOURCES.md)** - 數據來源設計
  - CSV vs JSONL 格式策略
  - DataSource 抽象層設計
  - 批量處理優化機制

- **[API_CONTRACTS.md](API_CONTRACTS.md)** - 步驟間資料契約
  - Step 1/2/3 JSON/JSONL 契約摘要
  - JSON Schema: `docs/api/*.schema.json`

- **[STORAGE_STRATEGY.md](STORAGE_STRATEGY.md)** - 大內容存儲策略（外掛 + 校驗）

- **[FILE_FORMATS.md](FILE_FORMATS.md)** - 檔案格式規範
  - 輸入/輸出格式範例
  - 檔案命名規範
  - 除錯檔案格式

### 🔄 流程和配置文檔
- **[PROCESSING_FLOW.md](PROCESSING_FLOW.md)** - 處理流程設計  
  - Step 1-3 詳細流程
  - Luigi 工作流編排
  - 錯誤處理策略

- **[CONFIG_REFERENCE.md](CONFIG_REFERENCE.md)** - 配置參考手冊
  - 所有配置選項說明
  - 環境變數設定
  - 批量處理模式

### 📋 產品文檔
- **[PRD.md](PRD.md)** - 產品需求文檔
  - 功能需求和驗收標準
  - MVP vs 生產階段對比
  - 成本效益分析

### 🛠️ 開發環境設定
- **環境設置**:
  ```bash
  pip install -r requirements.txt
  cp .env.example .env
  # Edit .env to add your OPENAI_API_KEY
  ```
- **Luigi 工作流管理**:
  ```bash
  luigid --port 8082 --background
  # Luigi Web UI: http://localhost:8082
  ```
- **主程式執行**:
  ```bash
  python run.py --input data/input/articles.csv --budget 50
  ```
- **測試和代碼品質**:
  ```bash
  pytest -v          # 運行測試
  black .            # 格式化代碼
  flake8 .           # 代碼檢查  
  mypy src/          # 類型檢查
  ```

## 🎯 快速索引

### 我要...

**🚀 了解系統架構** → [ARCHITECTURE.md](ARCHITECTURE.md)
- 為什麼選擇檔案交換？
- 系統如何處理 4000+ 篇文章？
- MVP 到生產的演進路徑？

**💾 設計數據處理** → [DATA_SOURCES.md](DATA_SOURCES.md)  
- 如何實現批量處理節省成本？
- CSV 和 JSONL 怎麼選？
- DataSource 抽象層如何設計？

**⚙️ 配置系統參數** → [CONFIG_REFERENCE.md](CONFIG_REFERENCE.md)
- Economy/Balanced/Precision 模式差異？
- OpenAI API 怎麼配置？
- 如何設定預算限制？

**🔄 理解處理流程** → [PROCESSING_FLOW.md](PROCESSING_FLOW.md)
- Step 1-3 分別做什麼？
- 多層爬蟲策略如何運作？
- Luigi 工作流怎麼編排？

**📂 查看檔案格式** → [FILE_FORMATS.md](FILE_FORMATS.md)
- 輸入 CSV 格式是什麼樣？
- 輸出結果有哪些格式？
- 除錯檔案怎麼看？

## 🎨 設計亮點

### 📁 檔案交換架構
- **模組隔離**：Phase 1/6 獨立運行，零資源衝突
- **故障隔離**：各模組當機不互相影響
- **擴展友好**：未來 Phase 2-5 統一檔案介面

### 💰 成本優化設計
- **批量處理**：節省 60-80% API 成本
- **智能調節**：Economy/Balanced/Precision 動態切換
- **透明控制**：預算限制 + 實時成本追蹤

### 🔄 分階段演進
- **MVP階段**：邊界 CSV；步驟之間採 JSON/JSONL 契約，手動觸發，快速驗證
- **生產階段**：JSONL 為主（尤其 Step 2），自動執行，穩定運營
- **無縫升級**：改配置即可升級，零技術債

### 🕷️ 智能爬蟲組合
- **雙層保障**：Crawl4AI (內建 Playwright) → requests
- **95%+ 成功率**：多重降級機制
- **LLM 友好**：Markdown 輸出，分析效果更好

## 📊 系統指標

### 處理能力
- **輸入**：4000+ 篇文章標題 + 完整內容
- **輸出**：20-50 個高品質項目發現
- **處理時間**：2-4 小時（完整流程）
- **成功率**：>80% 項目具有研究價值

### 成本控制
- **MVP 預算**：$20-30 (CSV 手動模式)
- **生產預算**：$10-15 (JSONL 自動模式) 
- **每項目成本**：<$5 (具有實際價值的項目)
- **ROI**：發現一個潛力項目的投資回報遠超成本

### 技術性能
- **記憶體使用**：<400MB (批量處理優化)
- **磁碟空間**：~2GB (包含除錯檔案)
- **並發處理**：支援但建議單線程避免 API 限流
- **容錯能力**：斷點續傳 + 自動重試

## 🚨 重要提醒

### 開發前必讀
1. **先讀 [ARCHITECTURE.md](ARCHITECTURE.md)**，理解整體設計理念
2. **再讀 [DATA_SOURCES.md](DATA_SOURCES.md)**，了解數據處理策略
3. **配置時參考 [CONFIG_REFERENCE.md](CONFIG_REFERENCE.md)**
4. **除錯時查看 [FILE_FORMATS.md](FILE_FORMATS.md)**

### 當前開發階段
⚠️ **實作前準備階段**：技術規格已完成，核心業務邏輯待開發

**可用資源**：
- 完整的配置系統 (`config/settings.py`)
- 參考項目代碼庫 (`references/`)
- Luigi、Crawl4AI 官方實作可直接研究

**下一步**：從 DataSource 抽象層開始實作核心功能

### 檔案格式注意
- CSV 範例僅供參考，需根據 Phase 1 真實匯出調整
- JSONL 格式適合複雜結構，但工具支援較少
- 除錯檔案會佔用額外空間，定期清理

### 成本控制關鍵
- 批量處理是節省成本的核心，務必正確實現
- 設定預算上限避免意外超支
- Economy 模式適合日常使用，Precision 模式適合重要分析

---

**最後更新**：2024-01-27
**文檔版本**：v1.0 (模塊化版本)
**維護責任**：各模塊文檔獨立維護，本文檔作為索引導航
### 🗄️ 儲存與整合
- **[DB_INTEGRATION_GUIDE.md](DB_INTEGRATION_GUIDE.md)** - SQLite 混合式整合與後續整併策略
- **[CI_VALIDATION.md](CI_VALIDATION.md)** - CI 驗證（JSON Schema + E2E）
