# Phase 6 智能分析系統

**狀態**: Luigi Workflow Ready - 完整工作流編排系統已實作  
**下一階段**: AI 模組、爬蟲整合、生產驗證

---

## 🎯 系統概述

Phase 6 是一個智能加密項目發現系統，專門處理來自 Phase 1 RSS 監控的大量文章，透過三步驟 AI 分析流程自動發現未知的加密貨幣項目。

### 核心價值
- **自動化發現**：從 4000+ 篇文章中發現 20-50 個有價值項目
- **成本可控**：透明的 AI API 成本，每項目 <$5
- **高準確率**：>80% 發現項目具實際價值
- **零耦合架構**：檔案交換設計，支援斷點續傳

## 🏗️ 系統架構

### 處理流程
```
Phase 1 RSS → Step 1 Filter → Step 2 Crawl → Step 3 Analysis → Projects
```

### 關鍵設計
- **規範性文檔**：機器可驗證的嚴格契約 (CONVENTIONS.md, API_CONTRACTS.md, schemas)
- **外掛存儲**：內容不嵌入，使用 content_path + checksum + text_length
- **Luigi 工作流**：專業任務編排，冪等性和斷點續傳
- **CI 驗證**：自動化 schema 驗證 + E2E 測試 + 時區檢查

## 📋 快速開始

### 環境需求
- Python 3.9+
- OpenAI API Key
- 8GB+ 記憶體

### 安裝步驟
```bash
# 1. 安裝依賴
pip install -r requirements.txt

# 2. 設置配置
cp .env.example .env
# 編輯 .env：
# - 填入 OPENAI_API_KEY
# - （可選）調整 AI 模型與提示詞模板路徑：
#     OPENAI_MODEL_STEP1=gpt-5-mini
#     OPENAI_MODEL_STEP3=gpt-5-mini
#     PROMPTS_DIR=config/prompts
#     PROMPT_STEP1_TEMPLATE=step1_title_filter.prompt.j2
#     PROMPT_STEP3_TEMPLATE=step3_project_analysis.prompt.j2

# 3. 驗證安裝
# 核心框架已實作，可執行 dry-run 測試
python run.py --input data/input/examples/sample_articles.csv --dry-run
# 使用 docs/CI_VALIDATION.md 的指令驗證 schema 與產出。
 
# 4.（建議）設定輸入時間時區補齊
# 來源 CSV 的時間若無時區，輸出前將以此預設時區補齊（預設 UTC）
# 在 .env 中設定：INPUT_TZ_FALLBACK=+00:00
```

### 基本使用

#### Luigi 工作流（推薦）
```bash
# 完整管道執行
python run.py luigi-flow --input-file data/input/examples/sample_articles.csv

# 只執行特定步驟
python run.py luigi-flow --input-file data/input/examples/sample_articles.csv --step step1

# 使用實際爬蟲（非 stub 模式）
python run.py luigi-flow --input-file data/input/examples/sample_articles.csv --crawl-mode live

# 強制重新執行
python run.py luigi-flow --input-file data/input/examples/sample_articles.csv --force

# 詳細說明參見 docs/WORKFLOW_LUIGI.md
```

#### 傳統方式（向後相容）
```bash
# 標準執行（dry-run 模式）
python run.py legacy --input data/input/examples/sample_articles.csv --dry-run --format json

# 驗證輸出
# 詳見 docs/CI_VALIDATION.md
```

## 📖 文檔導航

### 🔒 規範性文檔（必須遵守）
- **[系統約定](docs/CONVENTIONS.md)** - RFC 2119 規範，MUST/SHOULD/MAY 規則
- **[API 契約](docs/API_CONTRACTS.md)** - 三步驟處理契約索引
- **[Schema 規格](docs/api/)** - 機器可驗證的格式規範
- **[輸入 CSV 契約](docs/INPUT_CSV.md)** - Phase 1 → Phase 6 欄位別名與正規化（Input Adapter）
- **[Run ID/Hash 規範](docs/RUN_ID_AND_PARAMHASH.md)** - 固定鍵集合與序列化（簡版）

### 📘 說明性文檔（導航和概覽）
- **[文檔導航](docs/README.md)** - 規範性 vs 非規範性說明
- **[Luigi 工作流](docs/WORKFLOW_LUIGI.md)** - **✨ 新功能** - 工作流編排使用指南
- **[產品需求](docs/PRD.md)** - 完整產品規劃和成功標準
- **[檔案格式](docs/FILE_FORMATS.md)** - 範例和路徑說明
- **[處理流程](docs/PROCESSING_FLOW.md)** - 流程概覽
- **[存儲策略](docs/STORAGE_STRATEGY.md)** - 外掛存儲和保留策略
- **[CI 驗證](docs/CI_VALIDATION.md)** - 本地和 CI 驗證指令

## 🧪 驗證和測試

### 本地驗證
```bash
# Step 1 和 Step 3 範例驗證
jsonschema -i data/output/examples/step1.json docs/api/STEP1_TITLE_FILTER.schema.json
jsonschema -i data/output/examples/step3.json docs/api/STEP3_PROJECTS.schema.json

# Step 2 JSONL 逐行驗證（詳見 docs/CI_VALIDATION.md）
```

注意：
- Phase 1 → Phase 6 邊界輸入為 CSV，來源時間欄位可能不含時區。
- 在寫出任何步驟的輸出檔前，必須以 `INPUT_TZ_FALLBACK`（預設 `+00:00`）補上時區並格式化為 ISO 8601，否則 CI 會拒絕。

提示詞外部化：
- 所有 AI 提示詞以外部模板檔管理（禁止硬編碼）。詳見 `docs/PROMPTS.md`。

### E2E 測試（待實作）
```bash
# 乾跑測試
python run.py --input data/input/examples/sample_articles.csv --dry-run --format json

# 驗證產出（使用 docs/CI_VALIDATION.md 的完整指令）
```

### CI 狀態
所有提交都會自動執行：
- Schema 驗證（Step 1/2/3）
- E2E 乾跑測試
- 時區合規檢查
- Sidecar 完整性驗證

## 🛠️ 開發狀態

### ✅ 已完成
- **完整文檔系統**：規範性和非規範性文檔齊全
- **配置架構**：環境變數系統和合規特性
- **驗證機制**：CI/CD 自動化驗證流程
- **核心框架**：輸入適配器、hash basis、步驟寫入器、時區工具已實作（~400+ 行）
- **工作中 CLI**：run.py 支援 dry-run 模式和基礎管道
- **✨ Luigi 工作流系統**：完整任務編排、冪等性執行、斷點續傳、驗證機制
- **整合測試**：Luigi 工作流 integration 測試覆蓋 idempotent 和恢復場景
- **參考資源**：Luigi 和 Crawl4AI 代碼範本

### 🚧 待實作
- **AI 模組整合**：OpenAI API 調用和處理
- **爬蟲系統**：Crawl4AI + 備援爬蟲整合  
- **生產驗證**：大規模資料測試和效能優化

## 📁 目錄結構

```
phase6-integration/
├── docs/                    # 完整文檔系統
│   ├── CONVENTIONS.md      # 🔒 系統約定（規範性）
│   ├── API_CONTRACTS.md    # 🔒 API 契約（規範性）  
│   ├── api/*.schema.json   # 🔒 Schema 規格（規範性）
│   ├── PRD.md              # 產品需求文檔
│   ├── README.md           # 文檔導航
│   ├── FILE_FORMATS.md     # 檔案格式說明
│   ├── PROCESSING_FLOW.md  # 處理流程概覽
│   ├── STORAGE_STRATEGY.md # 存儲策略
│   └── CI_VALIDATION.md    # 驗證指令
├── src/                    # 原始碼
│   └── phase6/            # Phase 6 套件
│       ├── core/          # 數據處理核心（hash_basis、input_adapter 等）
│       ├── utils/         # 工具函數（時區、事件等）
│       ├── writers/       # 契約輸出寫入器（Step1/2/3 檔名與 sidecar）
│       ├── ai/            # AI 分析模組（預留）
│       ├── crawler/       # 爬蟲組件（預留）
│       └── luigi/         # ✨ Luigi 工作流系統（已實作）
├── data/                  
│   ├── input/examples/           # 測試輸入數據（Phase 1 → Phase 6 邊界：CSV）
│   ├── output/examples/          # Golden 範例檔案
│   ├── output/{run_id}/          # 每次處理的產出目錄（依 CONVENTIONS 命名）
│   └── content/                  # 外掛存儲內容（Step 2 文本 gzip 三元組）
├── config/                # 配置與提示詞
│   └── prompts/           # 外部化提示詞模板（已提供占位模板）
├── tests/                 # 測試文件（待實作；尚未建立）
├── archived/              # 歷史文檔備份
├── references/            # Luigi 和 Crawl4AI 參考代碼
├── .github/workflows/     # CI 驗證流程
└── run.py                 # 最小 CLI 入口（dry-run 可用）
```

## ⚙️ 配置選項

### 環境變數
```bash
# AI 配置
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL_STEP1=gpt-5-mini
OPENAI_MODEL_STEP3=gpt-5-mini
PROMPTS_DIR=config/prompts
PROMPT_STEP1_TEMPLATE=step1_title_filter.prompt.j2
PROMPT_STEP3_TEMPLATE=step3_project_analysis.prompt.j2

# Step 1 AI 控制（預設關閉；本地可先開啟 stub 模式）
ENABLE_STEP1_AI=0          # 1=啟用 AI 過濾
STEP1_AI_MODE=stub         # stub|live（stub 不連網，live 呼叫 OpenAI）
USE_RESPONSES_API=false    # true=優先使用 Responses API，失敗回退 Chat

# 爬蟲配置
MAX_CONTENT_LENGTH=50000
CRAWLER_DELAY=1.0
RESPECT_ROBOTS_TXT=true
ENABLE_CACHE=true

# 預算/記帳（精算 + 軟上限）
MAX_BUDGET_USD=50.0
BUDGET_SOFT_CAP_PCT=0.90
BUDGET_CONCURRENCY_THROTTLE_PCT=0.85
PRICE_CONFIG_PATH=config/pricing/openai.json
```

### 主要參數（待實作）
- `--input`: 輸入檔案路徑
- `--budget`: API 預算限制
- `--dry-run`: 乾跑模式
- `--export-format`: 額外匯出副本（csv/none），僅供人類檢查；契約輸出固定為 Step 1/3 JSON、Step 2 JSONL

備註：根目錄提供一份大型真實輸入檔 `all_projects_2025-08-28.csv`（約 3000 筆）供驗證使用；亦提供 `data/input/examples/` 內的小型範例檔以便快速測試。

## 📊 預期效果

### 目標指標
- **發現項目數**：20-50 個/次
- **準確率**：>80%
- **成本效益**：<$5/項目
- **處理速度**：2-4 小時/4000 篇文章

### 技術指標
- **Schema 合規率**：100%（CI 強制）
- **時區合規率**：100%（自動檢查）
- **爬蟲成功率**：>95%

## 🚀 下一步

### 開發優先級
-  1. **DataSource 抽象層** - CSV（Phase 1 邊界）/ JSONL（步驟間）讀取
-  2. **run.py 主入口** - 命令行介面
-  3. **Luigi 基礎任務** - 工作流框架
-  4. **AI 模組整合** - Step 1 標題分析
-  5. **爬蟲系統** - Step 2 內容獲取
-  6. **項目分析** - Step 3 深度分析

### 參考資源
- **Luigi 範例**：`references/luigi-reference/examples/`
- **Crawl4AI 架構**：`references/crawl4ai-reference/crawl4ai/`
- **技術細節**：`docs/CRAWLER_RECIPES.md`

---

**重要**：本系統遵循嚴格的規範性文檔架構。所有開發都必須符合 `docs/CONVENTIONS.md` 和對應 schema 規範。在開發前，請詳閱文檔導航 (`docs/README.md`) 了解完整架構。

**法律聲明**：本系統設計用於研究目的，請遵守相關法規和網站使用條款。
