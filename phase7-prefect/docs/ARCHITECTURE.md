# Phase 7 架構設計

## 系統概述

Phase 7 是基於 Prefect 框架的智能加密項目發現系統，採用現代化工作流編排，實現從 Phase 1 RSS 數據到項目發現的完整自動化流程。

## 核心設計原則

### 1. Prefect 原生優先
- 使用 Prefect 原生 logging、監控、告警
- 遵循 Prefect 最佳實踐和約定
- 充分利用 Prefect UI 和可視化功能

### 2. 三步驟處理流程
```
Phase 1 CSV → Step 1 Filter → Step 2 Crawl → Step 3 Analyze → Projects JSON
```

### 3. 成本透明控制
- 實時預算追蹤和軟上限
- 詳細的 API 成本記帳
- 智能併發控制避免超支

## 系統架構

### 目錄結構
```
phase7-prefect/
├── src/phase7/
│   ├── flows/              # Prefect 流程定義
│   │   └── main.py         # 主分析流程
│   ├── tasks/              # Prefect 任務實作
│   │   ├── step1_filter.py # AI 標題篩選
│   │   ├── step2_crawl.py  # 內容爬取
│   │   └── step3_analyze.py # 項目分析
│   ├── core/               # 核心業務邏輯
│   │   └── config.py       # 配置管理
│   └── utils/              # 工具模組
│       ├── budget.py       # 預算管理
│       └── run_id.py       # 運行識別
├── docs/                   # 文檔
├── config/                 # 配置文件
├── tests/                  # 測試
└── data/                   # 數據目錄
```

### 數據流設計

#### Prefect 任務間數據傳遞
基於 Prefect 最佳實踐，採用**檔案路徑傳遞**模式，避免大數據直接記憶體傳遞的效能問題：

```python
@task
def step1_filter(input_csv_path: str) -> str:
    # 處理 AI 篩選邏輯
    output_path = f"data/output/{run_id}/step1_filtered.json"
    save_results(results, output_path)
    return output_path  # 返回檔案路徑，非數據本身

@task  
def step2_crawl(step1_output_path: str) -> str:
    # 讀取上一步結果
    articles = load_json(step1_output_path)
    # 處理爬蟲邏輯
    return step2_output_path
```

#### Step 1: AI 標題篩選
- **輸入**: Phase 1 CSV 檔案路徑 (4000+ 文章)
- **處理**: OpenAI API 分析標題相關性
- **輸出**: JSON 檔案 - 相關文章清單 (預期 200-500 篇)
- **檔案格式**: `step1_filtered_{timestamp}.json`
- **成本控制**: 批次處理，預算軟上限

#### Step 2: 內容爬取
- **輸入**: Step 1 JSON 檔案路徑
- **處理**: 多層爬蟲策略 (requests → Crawl4AI)
- **輸出**: JSON 檔案 - 帶完整內容的文章
- **檔案格式**: `step2_crawled_{timestamp}.json`
- **特性**: 速率限制，錯誤處理，降級機制

#### Step 3: 項目分析
- **輸入**: Step 2 JSON 檔案路徑  
- **處理**: OpenAI API 深度分析發現項目
- **輸出**: JSON 檔案 - 發現的加密項目 (預期 20-50 個)
- **檔案格式**: `step3_projects_{timestamp}.json`
- **成本控制**: 智能批次，優先級排序

## 數據存儲策略

### 混合存儲架構設計
採用**檔案存儲 + SQLite 索引**的混合策略，結合兩種方案的優勢：

```
📁 File Storage (內容)        📊 SQLite Index (元數據)
├── step1_filtered.json  ←→   articles 表
├── step2_crawled.json   ←→   crawl_results 表  
└── step3_projects.json  ←→   discovered_projects 表
```

### MVP 階段：檔案系統優先
**當前實作重點**：
- **主要存儲**：JSON 檔案存儲完整數據內容
- **任務傳遞**：檔案路徑傳遞，符合 Prefect 最佳實踐
- **除錯友好**：JSON 檔案可直接檢視和分析
- **相容性**：保持 Phase 6 檔案格式經驗

**檔案組織結構**：
```
data/output/{run_id}/
├── step1_filtered_{timestamp}.json     # AI 篩選結果
├── step2_crawled_{timestamp}.json      # 爬蟲內容  
├── step3_projects_{timestamp}.json     # 項目發現結果
├── budget_report.json                  # 成本報告
└── run_metadata.json                   # 執行元數據
```

**數據格式特點**：
- **簡化但相容**：現代化設計，保持核心數據欄位
- **統一 JSON**：不使用 JSONL+Sidecar，降低複雜度
- **Prefect 整合**：讓 Prefect 處理 worker、timestamp 等追蹤
- **業務專注**：只保留業務必要的數據交換資訊

### 未來增強：SQLite 索引
**升級觸發條件**：
- 需要複雜查詢和統計分析
- 跨 run 歷史趨勢比較需求
- 增量重跑和部分更新需求
- 生產運維監控統計需求

**預設計 Schema**：
```sql
-- Run 元數據
CREATE TABLE runs (
  run_id TEXT PRIMARY KEY,
  started_at TIMESTAMP,
  status TEXT,
  budget_used REAL,
  articles_processed INTEGER
);

-- 文章索引
CREATE TABLE articles (
  id TEXT PRIMARY KEY,
  run_id TEXT,
  title TEXT,
  relevance_score REAL,
  file_path TEXT,
  step_status TEXT
);

-- 項目發現
CREATE TABLE projects (
  id TEXT PRIMARY KEY,
  run_id TEXT,
  project_name TEXT,
  confidence_score REAL,
  source_article_id TEXT
);
```

## 技術特性

### Prefect 整合
- **Flow**: 主流程編排和錯誤處理
- **Tasks**: 個別步驟實作，支援重試
- **Logging**: 結構化 JSON 日誌記錄
- **Monitoring**: 內建指標和可視化
- **Alerting**: 自動告警和通知

### 配置管理
- **Pydantic Settings**: 類型安全的配置
- **Environment Variables**: 靈活的環境設定
- **Hot Reload**: 配置變更無需重啟

### 預算控制
- **實時追蹤**: API 成本即時記錄
- **軟上限**: 達到限額自動停止
- **透明報告**: 詳細的成本分析

## 部署考慮

### 本地開發
```bash
# 安裝依賴
pip install -r requirements.txt

# 配置環境
cp .env.example .env
# 編輯 .env 設定 API keys

# 運行流程
python -m phase7.flows.main
```

### Prefect Cloud 部署
- 使用 Prefect Cloud 進行生產部署
- 自動擴展和監控
- 團隊協作和權限控制

### 監控和告警
- Prefect UI 流程監控
- 自定義指標和儀表板
- 預算告警和異常通知