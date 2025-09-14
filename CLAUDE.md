# LongTail 專案 - Claude 筆記

## 專案目標
通過聊天的方式，逐步設計出滿足需求的產品規劃設計

## 當前狀態
- **Phase 1 RSS 監控系統已完成** ✅ - 功能已被 Phase 8 迭代取代，待退場 
- **Phase 8 智能篩選系統** 🔄 - 階段性放棄，保留 RSS 抓取和批量篩選功能
- **Phase 9 URL-to-Markdown 爬蟲** 🚧 - 基於 Phase 8 篩選結果，專注單一功能
- 核心需求：**建立加密項目早期發現系統，提供未知項目枚舉清單** 
- 開發策略：**迭代實驗** - MVP → 測試邊界 → 學習 → 新 phase，複雜度過高時總結經驗，轉換至下一 phase 開發

## 目錄結構和工作規範

### 根目錄職責
- **純文檔管理** - 規劃、分析、策略討論
- **不寫程式碼** - 根目錄不包含任何實作代碼
- **高階協調** - Claude 在此層級提供方向指導和問題分析

### 實作工作區域  
- `/phase1-rss-monitoring/` ✅ - RSS 監控系統已完成，功能已被 Phase 8 迭代取代
- `/phase2-telegram-monitoring/` 📋 - 基礎架構準備中，暫時優先度較低
- `/phase3-tech-signals/` ⏸️ - 暫停，專注核心功能
- `/phase4-onchain-monitoring/` ⏸️ - 暫停，專注核心功能  
- `/phase5-domain-monitoring/` ⏸️ - 暫停，專注核心功能
- `/phase6-integration/` ⏸️ - 放棄，架構過於複雜
- `/phase8-smart-screening/` 🔄 - 階段性放棄，保留 RSS 抓取和 AI 篩選功能
- `/phase9-url-crawler/` ⏸️ - URL-to-Markdown 爬蟲工具，已被 Phase 11-13 迭代取代，待確認後退場
- `/phase10-crawl-optimizer/` ⏸️ - Crawl4AI 過濾參數測試工具，已被 Phase 11 迭代取代，待確認後退場
- `/phase11-crawl4ai-extraction/` 🔄 - Crawl4AI 網頁內容抓取，因內容雜訊過多而放棄
- `/phase12-llm-cleaning/` ⏸️ - LLM API 內容精清洗，已被 Phase 14 整合取代
- `/phase13-llm-enhancement/` 📋 - LLM API 內容增強和結構化，等待 Phase 14 完成後啟動
- `/phase14-ai-content-extraction/` 🚧 - AI 原生內容抓取與清洗（Gemini 2.5 Flash）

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

## 開發策略：迭代實驗法
**核心理念**：MVP → 測試邊界 → 學習教訓 → 新 phase 迭代  
**方法論**：先散後聚 - 大量獨立實驗 → 基於經驗的全新整合系統  
**技術債務隔離**：避免在現有 phase 擴展，寧可新開 phase 保持代碼清潔

### Phase 狀態標記
- ✅ 完成並可用
- 🚧 開發中
- 📋 準備啟動  
- ⏸️ 暫停
- 🔄 階段性放棄（保留有用功能）

### 當前狀態
**Phase 14** - AI 原生內容抓取：使用 Gemini 2.5 Flash 原生網路檢索能力，完全委託 AI 進行內容抓取和清洗

### 下一步規劃
**Phase 14** 實作重點：
- Gemini 2.5 Flash API 整合和內容抓取
- 智能內容清洗和 Markdown 格式化
- 品質評估和批量處理系統
- 監控：API 成本、處理成功率、內容品質指標

**Phase 13** 後續規劃（Phase 14 完成後啟動）：
- 基於 Phase 14 清洗後內容進行增強處理
- 摘要生成和關鍵詞提取
- 內容分類和結構化標記
- 為最終整合系統提供增值處理

### 長期願景
**最終整合階段** - 當累積足夠的成功實驗後，設計全新的高複雜度系統。不調用舊 phase，而是將成功模式融入統一架構中，實現低技術債的複雜功能整合。