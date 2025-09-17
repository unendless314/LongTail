# Phase 13 - LLM 內容增強系統 PRD

## 1. 產品概述

### 1.1 產品定位
Phase 13 是一個智能內容評估系統，旨在自動化分析 markdown 文章 (含 YAML front matter)，並基於價值判斷為內容運營提供排序建議。

### 1.2 目標用戶
- **主要用戶**：內容運營人員
- **使用場景**：需要從大量文章中快速識別高價值內容進行推廣或深度加工

### 1.3 核心價值主張
- **效率提升**：取代低效的手動逐篇閱讀流程
- **成本控制**：最小化 LLM API token 消耗
- **決策支持**：提供客觀、量化的內容價值評估

### 1.4 解決的核心問題
- **現狀痛點**：手動對話篩選文章效率低下、成本高昂
- **技術挑戰**：平衡分析品質與 token 消耗成本
- **業務需求**：快速識別值得推薦的高價值內容

## 2. 功能需求

### 2.1 核心功能模組

#### 2.1.1 結構提取器 (Core)
**功能描述**：批量讀取所有 markdown 文件並提取結構化信息
- **輸入**：data/input/ 目錄下的所有 .md 文件
- **處理邏輯**：
  - 使用 python-frontmatter 分離 YAML front matter 和正文
  - 使用 mistune 解析 markdown 結構
  - 提取標題、摘要（來自 YAML front matter）、標題結構
  - 從檔名提取 URL ID（檔名格式：{數字ID}_{sanitized_title}.md，數字長度不限）
- **輸出**：記憶體中的結構化數據（不存檔）

**關鍵指標**：
- 強制要求 YAML front matter，無 front matter 的文件直接跳過
- 允許部分文件提取失敗，記錄錯誤但繼續處理其他文件
- 僅處理符合本規格的清洗後 Markdown 文件

#### 2.1.2 總覽生成器 (Core)
**功能描述**：將結構提取器的輸出彙整為總覽清單並輸出
- **輸入**：
  - 結構提取器的結構化數據（ArticleStructure 物件列表）
  - YAML 欄位配置規格（定義哪些欄位要包含在總覽中）
- **處理邏輯**：
  - 固定 JSON 結構：總覽 JSON 包含固定欄位 id/title/summary/keywords/headings，其餘 front matter 欄位全部進入 metadata
  - 動態 CSV 欄位：CSV 格式以本批次檔案中實際出現的 metadata 欄位聯集決定欄位
  - 統計整體信息（文章數量、成功/失敗統計）
  - 標準化數據格式為 LLM 友好的 JSON
- **輸出**：overview.json 檔案（+ 可選的 overview.csv）

#### 2.1.3 API 調用處理器 (Core)
**功能描述**：負責 LLM API 調用的技術實現和結果處理
- **輸入**：
  - overview.json 檔案內容（文章結構化數據）
  - prompt 模板（定義評分標準和輸出格式）
- **處理邏輯**：
  - 將 overview 數據注入 prompt 模板構建完整請求
  - 調用 LLM API（真正的評分由 LLM 完成）
  - 處理 API 回應和格式錯誤檢測
  - 重試機制和錯誤處理
- **輸出**：report.md 檔案

**關鍵指標**：
- Token 消耗：僅監控記錄，不設限制
- API 技術指標：回應時間、成功率、重試次數

### 2.2 支援功能

#### 2.2.1 配置管理
- 支援 YAML 配置文件
- LLM 參數可調整（model, temperature, tokens）
- Prompt 模板可自定義

#### 2.2.2 即時監控
- CLI 即時顯示處理進度
- Token 消耗統計
- 錯誤計數和統計

#### 2.2.3 命令行介面
- 直觀的 CLI 操作
- 支援批量處理
- 進度顯示

## 3. 非功能需求

### 3.1 性能需求
- **處理目標**：支援幾十篇文章的批量處理
- **記憶體使用**：合理的記憶體佔用
- **容錯能力**：允許部分文件處理失敗

### 3.2 成本控制
- **監控機制**：記錄 token 使用量和 API 調用成本
- **設計目標**：通過結構化總覽減少 token 消耗

### 3.3 可維護性
- **模組化設計**：各功能組件獨立
- **配置外部化**：關鍵參數可調整
- **錯誤統計**：CLI 顯示錯誤計數和統計


## 4. 輸入輸出規格

### 4.1 輸入規格
```
data/input/
├── 1001_Bitcoin_breaks_100K.md                            # 清洗後的 markdown 文件
├── 2002_OpenSea_Pledges_Million_NFT_Reserve.md           # 檔名格式：{數字ID}_{sanitized_title}.md
└── ...                                                   # URL ID 從檔名開頭連續數字提取（長度不限）
```

**文件要求**：
- 格式：UTF-8 編碼的 .md 文件
- 檔名：{數字ID}_{sanitized_title}.md 格式，數字長度不限
- 內容：包含 YAML front matter + Markdown 正文（標準化格式）

**YAML Metadata 規格**（動態可配置格式）：
- **位置**：檔案開頭的 front matter（使用 `python-frontmatter` 解析）
- **核心必需欄位**（配置 `yaml_fields.required`）：
  - `summary`: 文章摘要（< 200 字元）
  - `keywords`: 關鍵詞陣列（3-5 個）
- **其他欄位**：自動加入 metadata，無需預先定義
  - 如：`reflection_question`, `difficulty_level`, `target_audience` 等
- **格式範例**：
```yaml
---
summary: "dForce 推出專注於大中華區資產的首個 RWA 市場，旨在將真實世界資產與 DeFi 結合"
keywords: ["dForce", "RWA", "DeFi", "real-world-assets"]
reflection_question: "RWA 市場的發展如何改變傳統金融與 DeFi 的邊界？"
---
```

**錯誤處理策略**：
- **缺少 front matter**：報錯並跳過該文件，不參與評估
- **缺少必需欄位**（根據 `yaml_fields.required` 配置檢查）：報錯並跳過該文件
- **其他欄位缺少**：正常情況，該欄位在 metadata 中標記為缺少或不包含
- **標題結構異常**：標記為「無結構」但仍參與評估
- **檔名解析失敗**：報錯並跳過該文件

### 4.2 總覽清單格式（動態欄位）
```json
{
  "articles": [
    {
      "id": 1,
      "title": "Bitcoin breaks 100K milestone amid institutional adoption",
      "summary": "Bitcoin 突破 10 萬美元大關，機構採用推動價格上漲，標誌著加密貨幣市場新里程碑...",
      "keywords": ["Bitcoin", "100K", "institutional-adoption", "milestone"],
      "metadata": {
        "reflection_question": "Bitcoin 突破 100K 對傳統金融體系有什麼長期影響？",
        "difficulty_level": "intermediate"
      },
      "headings": [
        "H1: Bitcoin breaks 100K milestone amid institutional adoption",
        "H2: Market Analysis and Driving Factors",
        "H2: Institutional Investment Trends",
        "H3: Future Price Predictions"
      ]
    },
    {
      "id": 2,
      "title": "OpenSea Pledges Million NFT Reserve",
      "summary": "OpenSea 承諾投入 100 萬美元支持 NFT 儲備基金，以穩定市場並支持創作者...",
      "keywords": ["OpenSea", "NFT", "reserve-fund", "creator-support"],
      "metadata": {
        "reflection_question": "NFT 市場的復甦需要哪些關鍵因素？",
        "difficulty_level": null
      },
      "headings": [
        "H1: OpenSea Pledges 1 Million to NFT Reserve Ahead of Market Recovery",
        "H2: Background and Market Context",
        "H2: Impact on Creator Economy"
      ]
    }
  ]
}
```

#### 4.2.1 CSV 格式 (人類閱讀，動態欄位)
```csv
ID,標題,摘要,關鍵詞,反思問題,難度等級,標題結構
1,"Bitcoin breaks 100K milestone","Bitcoin 突破 10 萬美元大關...","Bitcoin,100K,institutional-adoption","Bitcoin 突破 100K 對傳統金融體系有什麼長期影響？","intermediate","H1:Bitcoin breaks 100K|H2:Market Analysis|H3:Future Predictions"
2,"OpenSea Pledges Million NFT Reserve","OpenSea 承諾投入 100 萬美元...","OpenSea,NFT,reserve-fund","NFT 市場的復甦需要哪些關鍵因素？","","H1:OpenSea Pledges 1 Million|H2:Background|H2:Impact on Creator Economy"
```

**注意**：CSV 欄位會根據實際檔案中出現的 metadata 欄位動態決定，每次執行可能產生不同的欄位結構。

### 4.3 輸出規格

**輸出檔案**（檔名包含日期 timestamp，格式 YYYYMMDD）：
```
data/output/
├── 20241213_overview.json      # 總覽清單 (LLM 輸入用)
├── 20241213_overview.csv       # 總覽清單 (人類閱讀用) - 可選
└── 20241213_report.md          # 人類可讀報告
```


## 5. 系統架構

### 5.1 技術棧
- **語言**：Python 3.9+
- **核心依賴**：
  - python-frontmatter: YAML front matter 處理
  - mistune: Markdown 解析
  - openai: LLM API 調用
  - pyyaml: 配置管理

### 5.2 架構設計原則
- **職責分離**：每個模組單一職責
- **數據流單向**：提取 → 總覽 → API調用
- **配置驅動**：關鍵參數外部化
- **錯誤隔離**：單文件錯誤不影響整體流程
- **最小必要中間成果**：系統以一次性處理為主，僅保留重現和除錯必要的中間文件（overview.json/CSV）

### 5.3 工作流程
```
清洗後文檔 (.md 文件) + YAML 欄位配置
        ↓
[結構提取器] → 提取標題、摘要、標題結構
        ↓
[總覽生成器] → 生成 overview.json (給 LLM) + 可選 overview.csv
        ↓
[API 調用處理器] → overview.json + prompt 模板 → 調用 LLM API → 直接輸出 report.md
```

## 6. 配置管理

### 6.1 主配置文件 (settings.yaml)
```yaml
llm:
  model: "gpt-5-mini"
  temperature: 1
  max_completion_tokens: 8000
  timeout: 120

processing:
  extract_only: false    # 是否只做提取，不調用 LLM
  generate_csv: false    # 是否生成 CSV 總覽文件

# 動態 YAML 欄位配置
yaml_fields:
  required: ["summary", "keywords"]  # 必需欄位，缺少則跳過文件
  # 其他欄位自動加入 metadata，無需預先定義

# 模板配置
prompt_template: "config/prompts/evaluation.txt"

paths:
  input_dir: "data/input"
  output_dir: "data/output"
```

## 7. 錯誤處理策略

### 7.1 文件級錯誤
- **策略**：跳過錯誤文件，繼續處理其他文件
- **顯示**：面板顯示跳過的文件數量

### 7.2 API 級錯誤
- **重試機制**：最多重試 3 次
- **顯示**：面板顯示 API 調用結果

### 7.3 數據完整性
- **校驗**：輸入文件格式檢查
- **容錯**：允許部分文件失敗但繼續處理

## 8. CLI 輸出顯示

**即時處理進度**：
```
Processing: 3 success, 1 failed, 4/10 total
API Token Usage: 1,234 prompt + 567 completion = 1,801 total
```

**最終統計**：
```
=== Processing Complete ===
Files: 8 success, 2 failed, 10 total (80% success rate)
API Tokens: 2,456 prompt + 1,234 completion = 3,690 total
Output: data/output/20241216_report.md
```
