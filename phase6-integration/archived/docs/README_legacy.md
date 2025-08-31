# Phase 6 - 智能分析系統

## 🎯 專案概述

Phase 6 智能分析系統是 LongTail 專案的核心模組，負責將 Phase 1 RSS 監控收集的文章透過自研 AI 分析模組，自動發現和枚舉未知的加密項目。

### 系統特色
- **自研 AI 模組** - 完全客製化的分析邏輯，透明的成本控制
- **智能爬蟲組合** - Crawl4AI 主力 + 傳統爬蟲備用，確保高成功率
- **Luigi 工作流** - 專業任務編排，支援斷點續傳和錯誤恢復
- **多格式支援** - CSV、JSON、JSONL 靈活輸出
- **結果導向** - 專注於發現有價值的早期項目線索

## 📋 快速開始

### 環境需求
- Python 3.9+
- OpenAI API Key
- 8GB+ 記憶體（處理大量文章時）

### 安裝步驟
```bash
# 1. 進入專案目錄
cd phase6-integration

# 2. 安裝 Python 依賴
pip install -r requirements.txt

# 3. 設置 API 金鑰和配置
cp .env.example .env
# 編輯 .env，填入你的 OPENAI_API_KEY

# 4. 準備測試數據（首次使用建議從這裡開始）
# 系統已內建測試數據，可直接開始
```

## 🛠️ **用戶操作指南**

### System Prompt 迭代調整

**調整 System Prompt**：
```bash
# 編輯 System Prompt（AI 角色定義）
nano config/prompts/title_analysis_system.txt

# 編輯 User Prompt 模板（具體指令）
nano config/prompts/title_analysis.txt
```

**測試 Prompt 效果**：
```bash
# 快速測試新的 prompt 設計
python3 test_prompts.py --input data/test_cases/new_projects_sample.csv --mock

# 使用真實 API 測試（小預算）
python3 test_prompts.py --input data/test_cases/version_updates_sample.csv --budget 1.0

# 保存測試結果以便比較
python3 test_prompts.py --input data/test_cases/new_projects_sample.csv --save-output
```

### 測試數據管理

**查看可用測試案例**：
```bash
python3 test_prompts.py --list-test-cases
```

**添加自定義測試數據**：
```bash
# 在 data/test_cases/ 目錄下創建 CSV 文件
# 格式與 Phase 1 輸出一致
cp data/input/examples/sample_articles.csv data/test_cases/my_test.csv
nano data/test_cases/my_test.csv  # 編輯測試案例
```

**內建測試案例**：
- `new_projects_sample.csv` - 真實新項目發布案例
- `version_updates_sample.csv` - 版本更新案例（應被過濾）

### 觀察和比較結果

**查看測試輸出**：
```bash
# 查看最新的測試結果
ls -la data/test_outputs/

# 查看詳細結果
cat data/test_outputs/prompt_test_YYYYMMDD_HHMMSS.json
```

**比較不同 prompt 版本**：
```bash
# 測試版本 A
python3 test_prompts.py --input data/test_cases/new_projects_sample.csv --save-output

# 修改 prompt，測試版本 B
nano config/prompts/title_analysis.txt
python3 test_prompts.py --input data/test_cases/new_projects_sample.csv --save-output

# 比較結果文件
ls data/test_outputs/
```

### 完整流程測試

**執行完整 Pipeline**：
```bash
# 單步測試（推薦開發時使用）
python3 luigi_runner.py step1 --input data/input/examples/sample_articles.csv --budget 5.0

# 完整流程測試  
python3 luigi_runner.py pipeline --input data/input/examples/sample_articles.csv --budget 10.0
```

**查看執行結果**：
```bash
# 查看中間結果
ls data/luigi_output/

# 查看最終結果
ls data/output/
cat data/output/projects_*.csv  # CSV 格式結果
cat data/output/phase6_pipeline_*.json  # 完整執行報告
```

### Luigi 工作流管理

#### 啟動 Luigi Scheduler
```bash
# 1. 啟動 Luigi scheduler（必需，後台服務）
luigid --port 8082 --background

# 2. 查看 Luigi Web UI
# 瀏覽器開啟 http://localhost:8082
# 功能：任務狀態、執行歷史、依賴關係圖、重試機制
```

#### Luigi 核心優勢
- **冪等性**：重跑時自動跳過已完成任務，節省 API 成本
- **斷點續傳**：從中斷處繼續，無需重頭開始
- **依賴管理**：自動管理 Step 1→2→3 的執行順序
- **狀態持久化**：任務狀態存儲在 `data/checkpoints/` 目錄
- **原子性操作**：使用 .tmp → rename 確保檔案完整性

#### 狀態檢查
```bash
# 查看任務狀態
ls data/checkpoints/

# 清除狀態重新開始（慎用！）
rm -rf data/checkpoints/*
```

### 基本使用

⚠️ **開發中警告**：核心業務邏輯尚未實作，以下命令為規劃中的介面

```bash
# 標準運行（推薦）- 待實作
python run.py --input data/input/articles.csv --budget 50

# 自定義參數 - 待實作  
python run.py \
  --input data/input/articles.csv \
  --budget 30 \
  --threshold 7 \
  --batch-size 50 \
  --output data/output/projects.csv
```

## 🏗️ 系統架構

### 當前開發狀態

**✅ 完成的基礎設施**
- 完整的技術文檔系統
- 環境變數配置系統（支援爬蟲合規、快取管理）
- Luigi 工作流設計規範
- 項目結構和抽象層設計

**📚 可用參考資源**
- Luigi 官方代碼範本 (`references/luigi-reference/`)
- Crawl4AI 框架參考 (`references/crawl4ai-reference/`)

**🚧 待實作的核心組件**
1. **CSV Reader** - 讀取 Phase 1 客製化數據（支援 CSV、JSON、JSONL）
2. **Custom AI Filter** - 自研標題分析模組，直接呼叫 OpenAI API
3. **Smart Crawler** - Crawl4AI 主力 + Fallback 機制確保成功率
4. **Custom AI Analyzer** - 自研深度分析模組，專為項目發現優化
5. **Luigi Orchestrator** - 工作流編排和任務管理實作

## 📊 處理流程

### Step 1: 智能標題篩選
- **輸入**：4000+ 篇文章標題（來自客製化 RSS 系統）
- **處理**：直接呼叫 OpenAI API，自定義提示詞
- **輸出**：項目相關性評分 + 緊急度標記 + 信心度指標
- **成本**：約 $2-5（透明可控）

### Step 2: 智能內容獲取
- **主力**：Crawl4AI，LLM 友好的 Markdown 輸出
- **備用**：requests + BeautifulSoup 處理簡單頁面
- **成功率**：95%+ 綜合覆蓋率

### Step 3: 深度項目分析  
- **輸入**：Step 1 篩選的高品質內容
- **處理**：自研 AI 分析模組，專為項目發現設計
- **輸出**：結構化項目資訊 + 創新分析 + 行動建議
- **成本**：約 $20-40

### 結果管理
- **Luigi 保障**：任務不遺漏、不重複、支援斷點續傳
- **多格式輸出**：CSV、JSON、JSONL 按需選擇
- **智能去重**：基於項目名稱和官網自動合併
- **分類標籤**：自定義標籤系統，便於後續分析

## 📁 目錄結構

```
phase6-integration/
├── docs/                    # 系統規範文檔
│   ├── README.md           # 文檔導航
│   ├── CONVENTIONS.md      # 系統約定（規範性）
│   ├── API_CONTRACTS.md    # API 契約（規範性）
│   ├── api/*.schema.json   # 機器可驗證契約（規範性）
│   ├── PRD.md              # 產品需求文檔
│   └── TECHNICAL_SPEC.md   # 技術規格文檔
├── archived/               # 歷史文檔和備份
├── src/                    # 原始碼
│   ├── core/              # 數據處理核心
│   ├── ai/                # 自研 AI 分析模組
│   ├── crawler/           # 智能爬蟲組件
│   ├── workflow/          # Luigi 工作流
│   └── utils/             # 工具函數
├── config/                 # 設定和提示詞
│   ├── settings.py        # 系統配置
│   └── prompts/           # AI 提示詞模板
├── data/                  # 數據目錄
│   ├── input/             # Phase 1 輸入數據
│   ├── output/            # 處理結果
│   ├── checkpoints/       # Luigi 斷點存檔（任務持久化）
│   └── logs/              # 系統日誌
├── tests/                 # 測試文件
└── requirements.txt
```

## ⚙️ 配置選項

### 主要參數
- `--budget`: 預算限制（美元）
- `--threshold`: Layer 1 篩選分數閾值
- `--batch-size`: 批次處理大小
- `--resume`: 從斷點續傳

### 環境變數
```bash
# AI 配置
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-5-mini  # 可選，預設使用性價比最高的模型

# 爬蟲配置
MAX_CONTENT_LENGTH=50000   # 文章最大字數限制
CRAWLER_DELAY=1.0          # 爬蟲延遲秒數

# 爬蟲合規性（推薦保持開啟）
RESPECT_ROBOTS_TXT=true    # 檢查 robots.txt 文件
ENABLE_CACHE=true          # 啟用內容快取，避免重複抓取
```

## 📈 效果評估

### 預期指標
- **發現項目數**：每次處理預期發現 20-50 個項目
- **準確率**：>80% 的項目具有實際研究價值
- **成本效益**：每個有效項目發現成本 <$5
- **處理速度**：4000 篇文章完整處理約 2-4 小時

### 品質檢查
系統會自動生成品質報告，包括：
- 發現項目的類型分布
- AI 信心度統計
- 重複項目比例
- 處理成功率

## 🚧 開發指南

### 開始開發
```bash
# 研究參考項目（建議順序）
cd references/
ls -la

# 1. 先研究 Luigi 工作流設計
cd luigi-reference/examples/
# 重點文件：hello_world.py, top_artists.py

# 2. 研究 Crawl4AI 爬蟲架構  
cd ../crawl4ai-reference/crawl4ai/
# 重點文件：web_crawler.py, extraction_strategy.py
```

### 實作優先級
1. **配置系統測試** - 驗證環境變數載入
2. **DataSource 抽象層** - 實作 CSV 讀取器
3. **Luigi 基礎任務** - Hello World 級別的任務編排
4. **AI API 集成** - 標題分析的 MVP 版本
5. **爬蟲整合** - 基於 Crawl4AI 的內容獲取

### 故障排除（實作後適用）

**目前階段主要問題**：
1. **缺少 run.py**：主入口文件待實作
2. **src/ 目錄空白**：核心邏輯待開發
3. **依賴未安裝**：需要根據實作進度調整 requirements.txt

## 🚀 下一步計劃

### 短期優化
- [ ] 優化 AI 提示詞，提高分析準確度
- [ ] 增加更多爬蟲來源支援
- [ ] 實現 Web UI 介面

### 長期發展
- [ ] 與其他 Phase 系統整合
- [ ] 項目追蹤和更新提醒
- [ ] 投資機會評估模組

## 📞 支援

如有問題或建議，請在根目錄創建 issue 或直接與開發團隊聯繫。

---

**重要提醒**：本系統設計用於研究目的，請遵守相關法規和各網站的使用條款。