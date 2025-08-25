# LongTail 專案 - Claude 筆記

## 專案目標
通過聊天的方式，逐步設計出滿足需求的產品規劃設計

## 當前狀態
- **需求調查階段已完成** ✅
- `archived` 中的技術規格僅供參考，真實需求已在對話中釐清
- 核心需求：**建立加密項目早期發現系統，提供未知項目枚舉清單**
- 重點：自動化 + 現成工具組合，非技術友好

## 目錄結構和工作規範

### 根目錄職責
- **純文檔管理** - 規劃、分析、策略討論
- **不寫程式碼** - Phase 6 整合階段前，根目錄不包含任何實作代碼
- **高階協調** - Claude 在此層級提供方向指導和問題分析

### 實作工作區域
- `/phase1-rss-monitoring/` - Phase 1 RSS 監控實作
- `/phase2-telegram-monitoring/` - Phase 2 Telegram 監控實作
- `/phase3-tech-signals/` - Phase 3 技術信號監控實作
- `/phase4-onchain-monitoring/` - Phase 4 鏈上監控實作
- `/phase5-domain-monitoring/` - Phase 5 域名監控實作
- `/phase6-integration/` - Phase 6 系統整合實作

### 協作模式
- **用戶：** 在各 phase 子目錄進行技術實作
- **Claude：** 在根目錄提供策略分析、問題解決、文檔管理
- **文檔流：** 實作經驗 → 根目錄文檔更新 → 策略調整

### Git 管理職責分工
- **根目錄 Claude (me)：** 統一處理所有 git 操作 (add, commit, push)
- **子目錄 Claude：** 僅負責代碼開發，完成後通知「準備提交」
- **協作流程：** 開發完成 → 通知根目錄 → 統一 review & commit
- **避免衝突：** 子目錄 Claude 禁止執行 git commit/push/init 等操作

### 資料管理
- `/data/` - 所有產出資料統一存放
- `/shared/` - 跨階段共用資源
- `/docs/` - 集中式文檔管理

## 關鍵文檔
- `docs/需求調查總結.md` - 最終需求和實施計劃
- `docs/工具選擇策略筆記.md` - 工具選擇原則和迭代策略  
- `docs/完整實施計劃-多階段演進.md` - 6 階段詳細課表
- `目錄結構說明.md` - 目錄使用說明

## 當前階段
**Phase 1 準備階段** - 用戶將在 `phase1-rss-monitoring/` 開始實作