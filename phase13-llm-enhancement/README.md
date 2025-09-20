# Phase 13 - LLM 內容增強系統

> ✅ **開發完成**：Phase 13 MVP 已完成開發，所有核心功能均已實現並通過測試。

## 概述

Phase 13 是一個智能內容評估系統，專門用於分析 markdown 文章並基於價值判斷提供分類和排序建議，幫助內容運營團隊快速識別高價值內容。

## 核心特性

- ✅ **智能結構提取**：使用 frontmatter + mistune 解析 markdown 結構
- ✅ **成本可控**：通過結構化數據降低 LLM token 消耗
- ✅ **動態 metadata 處理**：自動識別和處理任意 YAML 欄位
- ✅ **多格式輸出**：JSON（LLM 用）+ CSV（人類閱讀）雙格式
- ✅ **容錯處理**：部分文件失敗不影響整體流程
- ✅ **CLI 介面**：直觀的命令行操作和即時進度顯示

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
python3 main.py
```

### 命令行選項
```bash
# 指定輸入目錄
python3 main.py data/input

# 指定配置文件
python3 main.py --config custom_settings.yaml

# 只進行結構提取，不調用 LLM
python3 main.py --extract-only

# 生成 CSV 總覽文件
python3 main.py --generate-csv

# 詳細日誌輸出
python3 main.py --verbose

# 組合使用
python3 main.py test_data/ --extract-only --generate-csv --verbose
```

## 工作流程

```
清洗後文檔 (.md 文件)
        ↓
[結構提取器] → 提取標題、摘要、標題結構
        ↓
[總覽生成器] → 生成 overview.json + 可選 overview.csv
        ↓
[API 處理器] → LLM 分析 → 輸出 report.md
```

## 輸出結果

系統會產生帶有日期戳記的輸出檔案（格式：YYYYMMDD_filename）：

### data/output/YYYYMMDD_overview.json
```json
{
  "articles": [
    {
      "id": 1297,
      "title": "dForce Launches RWA Market",
      "summary": "dForce 推出專注於大中華區資產的首個 RWA 市場...",
      "keywords": ["dForce", "RWA", "DeFi"],
      "metadata": {
        "reflection_question": "RWA 市場如何改變 DeFi？",
        "difficulty_level": "intermediate"
      },
      "headings": ["H1: Title", "H2: Background", "H3: Key Features"]
    }
  ]
}
```

### data/output/YYYYMMDD_overview.csv
動態欄位 CSV 格式，根據文件中的 metadata 自動生成欄位結構。

### data/output/YYYYMMDD_report.md
LLM 生成的內容分析報告，基於 `config/prompts/evaluation.txt` 模板。

## 配置說明

### config/settings.yaml
```yaml
# LLM API 設定
llm:
  model: "gpt-5-mini"              # OpenAI 模型名稱
  temperature: 1                   # 創造性參數 (0-2)
  max_completion_tokens: 8000      # 最大回應 token 數
  timeout: 120                     # API 超時秒數

# 處理選項
processing:
  extract_only: false              # true: 僅提取結構，不調用 LLM
  generate_csv: false              # true: 額外生成 CSV 格式總覽

# YAML Front Matter 處理
yaml_fields:
  required: ["summary", "keywords"]  # 必需欄位，缺少則跳過文件

# 檔案路徑
paths:
  input_dir: "data/input"          # 預設輸入目錄 (CLI 可覆蓋)
  output_dir: "data/output"        # 輸出目錄
  prompt_template: "config/prompts/evaluation.txt"  # System prompt 模板

# 輸出檔案命名 (自動加上日期)
output_format:
  report_filename: "report.md"           # 最終報告：YYYYMMDD_report.md
  overview_filename: "overview.json"    # 中間產物：YYYYMMDD_overview.json
  overview_csv_filename: "overview.csv" # 可選 CSV：YYYYMMDD_overview.csv
```

## 目錄結構

```
phase13-llm-enhancement/
├── main.py                  # CLI 入口點
├── src/                     # 源代碼目錄
│   ├── __init__.py
│   ├── data_types.py       # 數據結構定義
│   ├── config.py           # 配置管理
│   ├── structure_extractor.py  # 結構提取器
│   ├── overview_generator.py   # 總覽生成器
│   ├── api_processor.py    # API 處理器
│   └── utils.py            # 工具函數
├── config/                 # 配置文件
│   ├── settings.yaml       # 主配置
│   └── prompts/            # LLM Prompt 模板
│       └── evaluation.txt
├── data/                   # 數據目錄
│   ├── input/              # 輸入 markdown 文件
│   └── output/             # 輸出結果
├── tests/                  # 測試文件
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_data_types.py
│   ├── test_structure_extractor.py
│   ├── test_overview_generator.py
│   └── test_api_processor.py
├── test_data/              # 測試用數據
├── requirements.txt        # Python 依賴
├── .env.example           # 環境變數範例
└── docs/                  # 文檔
    ├── PRD.md             # 產品需求文檔
    ├── TECH_SPEC.md       # 技術規格文檔
    └── PLAN.md            # 實作計劃
```

## 開發狀態

- ✅ 架構設計完成
- ✅ PRD 文檔完成
- ✅ 技術規格完成
- ✅ 目錄結構建立
- ✅ **核心功能開發完成**
- ✅ **單元測試完成**
- ✅ **CLI 整合完成**
- ✅ **端到端測試通過**

## 測試

```bash
# 運行所有測試
python3 -m pytest tests/ -v

# 測試特定模組
python3 -m pytest tests/test_structure_extractor.py -v

# 測試系統整合
python3 main.py test_data/ --extract-only --generate-csv --verbose
```

## 技術棧

- **Python 3.9+**
- **python-frontmatter**: YAML front matter 處理
- **mistune**: Markdown 解析
- **openai**: LLM API 調用
- **pyyaml**: 配置管理

## 故障排除

### 常見問題

1. **API Key 錯誤**：在 `.env` 文件中設置 `OPENAI_API_KEY`
2. **文件格式錯誤**：確保文件包含有效的 YAML front matter
3. **缺少必需欄位**：確保 YAML 包含 `summary` 和 `keywords` 欄位

### 除錯模式

```bash
python3 main.py --verbose
```

## 貢獻指南

1. 查看 `docs/PRD.md` 了解產品需求
2. 遵循模組化設計原則
3. 為新功能編寫測試
4. 提交前確保所有測試通過

## 授權

本專案為 LongTail 專案的一部分，遵循專案整體授權協議。