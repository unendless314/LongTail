# Phase 13 - LLM 內容增強系統

> ⚠️ **開發狀態警告**：此程式尚未完成開發，實際功能可能隨時變動。請以實際程式碼為準，勿依賴本文檔的功能描述進行規劃。

## 概述

Phase 13 是一個智能內容評估系統，專門用於分析 markdown 文章並基於價值判斷提供分類和排序建議，幫助內容運營團隊快速識別高價值內容。

## 核心特性

- 🚧 **智能結構提取**：使用 frontmatter + mistune 解析 markdown 結構
- 🚧 **成本可控**：通過結構化數據降低 LLM token 消耗
- 🚧 **雙層分類評估**：文章分類標籤 + 分類內價值排序
- 🚧 **可插拔模板系統**：支援配置驅動的多領域擴展
- 🚧 **一次性 API 調用**：批量處理所有文章，最小化 API 成本

## 安裝與設置

### 1. 安裝依賴
```bash
pip install -r requirements.txt
```

### 2. 環境配置
```bash
cp .env.example .env
# 編輯 .env 設置 OPENAI_API_KEY
```

### 3. 準備數據
將 Phase 12 清洗後的 markdown 文件放入 `data/input/` 目錄

## 使用方法

### 基本使用
```bash
python -m src.main
```

### 命令行選項
```bash
# 指定輸入目錄
python -m src.main data/input

# 指定配置文件
python -m src.main --config custom_settings.yaml

# 只進行結構提取，不調用 LLM
python -m src.main --extract-only

# 生成 CSV 總覽文件
python -m src.main --generate-csv

# 指定領域（如配置了多個領域）
python -m src.main --domain crypto

# 詳細日誌輸出
python -m src.main --verbose
```

## 工作流程

```
Phase 12 輸出 (.md)
        ↓
[結構提取器] → 提取標題、關鍵詞、統計信息
        ↓
[總覽生成器] → 合併所有文章信息為總覽清單
        ↓
[智能評分器] → LLM 基於總覽進行多維度評分
        ↓
排序結果 + 推薦報告
```

## 輸出結果

系統會產生帶有日期戳記的輸出檔案（格式：YYYYMMDD_filename）：

### data/output/20241213_overview.json
```json
{
  "articles": [
    {
      "id": 1297,
      "title": "dForce Launches RWA Market",
      "summary": "dForce 推出專注於大中華區資產的首個 RWA 市場...",
      "headings": ["H1: Title", "H2: Background", "H3: Key Features"]
    }
  ]
}
```

### data/output/20241213_rankings.json
```json
{
  "article_classifications": [
    {
      "id": 1297,
      "title": "dForce Launches the First RWA Market",
      "categories": ["technical_education", "investment_analysis"]
    }
  ],
  "category_rankings": {
    "technical_education": {
      "ranking": [1297, 8155],
      "reason": "詳細的技術分析和教學內容"
    }
  }
}
```

### data/output/20241213_report.md
人類可讀的分類評估報告，包含：
- 執行摘要
- 分類內排序結果
- 多分類重疊分析

## 配置說明

### config/settings.yaml
```yaml
llm:
  model: "gpt-4o-mini"          # LLM 模型
  temperature: 0.7              # 創造性參數
  max_completion_tokens: 1000   # 最大輸出 tokens

scoring:
  domain: "crypto"              # 當前使用的領域

templates:
  crypto:
    prompt: "config/prompts/crypto_evaluation.txt"
    parser_module: "src.templates.crypto"
    parser_class: "CryptoTemplateSet"
    categories:
      - "technical_education"
      - "investment_analysis"
      - "industry_news"
      - "project_introduction"
      - "market_trends"
      - "community_content"
      - "others"
      - "skip"

processing:
  extract_only: false           # 是否僅提取結構，跳過 LLM
  generate_csv: false           # 是否生成 CSV 總覽文件

paths:
  input_dir: "data/input"
  output_dir: "data/output"
  log_dir: "logs"
```

## 目錄結構

```
phase13-llm-enhancement/
├── src/                     # 核心代碼
│   ├── main.py             # 主程序入口
│   ├── structure_extractor.py  # 結構提取器
│   ├── overview_generator.py   # 總覽生成器
│   ├── api_caller.py       # LLM API 調用器
│   ├── llm_scorer.py       # LLM 評分器
│   ├── templates/          # 模板系統
│   │   ├── base.py         # 基底抽象類
│   │   ├── crypto.py       # 加密貨幣領域模板
│   │   └── factory.py      # 模板工廠
│   └── config.py           # 配置管理
├── config/                 # 配置文件
│   ├── settings.yaml       # 主配置
│   └── prompts/            # LLM Prompt 模板
│       └── crypto_evaluation.txt
├── data/                   # 數據目錄
│   ├── input/              # 輸入文件
│   └── output/             # 最終輸出
├── logs/                   # 日誌文件
└── docs/                   # 文檔
    ├── PRD.md              # 產品需求文檔
    └── TECH_SPEC.md        # 技術規格文檔
```

## 開發狀態

- ✅ 架構設計完成
- ✅ PRD 文檔完成
- ✅ 技術規格完成
- ✅ 目錄結構建立
- 🚧 **核心功能開發中**

> ⚠️ **重要提醒**：程式碼實作尚未完成，上述功能描述僅為設計規格。實際行為請以程式碼為準。

## 技術棧

- **Python 3.9+**
- **python-frontmatter**: YAML front matter 處理
- **mistune**: Markdown 解析
- **openai**: LLM API 調用
- **pyyaml**: 配置管理

## 貢獻指南

1. 查看 `docs/PRD.md` 了解產品需求
2. 遵循模組化設計原則
3. 新增功能請先更新配置文件
4. 提交前確保測試通過

## 授權

本專案為 LongTail 專案的一部分，遵循專案整體授權協議。