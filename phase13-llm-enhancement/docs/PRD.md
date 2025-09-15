# Phase 13 - LLM 內容增強系統 PRD

## 1. 產品概述

### 1.1 產品定位
Phase 13 是一個智能內容評估系統，旨在自動化分析 markdown 文章，並基於價值判斷為內容運營提供排序建議。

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
  - 提取標題、摘要（來自 metadata）、標題結構
  - 從檔名提取文章 ID（檔名格式：{id}_{profile}_{variant}_{title}.md）
- **輸出**：記憶體中的結構化數據（不存檔）

**關鍵指標**：
- 支援有/無 YAML front matter 的文件
- 允許部分文件提取失敗，記錄錯誤但繼續處理
- 實施 fallback 機制確保所有文件都能產生基礎結構

#### 2.1.2 總覽生成器 (Core)
**功能描述**：將所有文件的結構數據彙整為總覽清單並輸出
- **輸入**：記憶體中的所有文件結構化數據
- **處理邏輯**：
  - 統計整體信息（文章數量、成功/失敗統計）
  - 標準化數據格式為 LLM 友好的 JSON
  - 可選：生成人類可讀的 CSV 格式
- **輸出**：overview.json 檔案（+ 可選的 overview.csv）

#### 2.1.3 智能評分器 (Core)
**功能描述**：基於總覽清單進行單次 LLM 評估
- **輸入**：overview.json 檔案內容
- **處理邏輯**：
  - 單次 LLM API 調用完成所有文章的分類和排序
  - 基於預設的 8 個分類標準
  - 包含格式錯誤檢測和重試機制
- **輸出**：rankings.json + report.md 檔案

**關鍵指標**：
- Token 消耗：僅監控記錄，不設限制
- 評價維度：社群行銷價值、技術深度、時效性、獨特性

### 2.2 支援功能

#### 2.2.1 配置管理
- 支援 YAML 配置文件
- LLM 參數可調整（model, temperature, tokens）
- Prompt 模板可自定義

#### 2.2.2 日誌與監控
- 詳細的處理日誌
- Token 消耗統計
- 錯誤追蹤和恢復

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
- **錯誤記錄**：詳細的錯誤日誌和統計

### 3.4 可擴展性
- **批量處理**：支援處理幾十篇文章
- **功能擴展**：預留新評價維度接口
- **格式兼容**：向前兼容 YAML front matter

## 4. 輸入輸出規格

### 4.1 輸入規格
```
data/input/
├── 1297_profile1_variant1_dForce-Launches-RWA-Market.md    # Phase 12 清洗後的 markdown 文件
├── 8268_profile2_variant3_OpenSea-Pledges-Million-NFT.md    # 檔名格式：{id}_{profile}_{variant}_{title}.md
└── ...                                                     # ID 從檔名開頭數字部分提取
```

**文件要求**：
- 格式：UTF-8 編碼的 .md 文件
- 檔名：{id}_{profile}_{variant}_{title}.md 格式，ID 為可變長度數字
- 內容：可能包含 YAML front matter，也支援純 markdown

**YAML Metadata 規格**：
- **位置**：僅支援檔案開頭的 front matter（使用 `python-frontmatter` 解析）
- **摘要欄位**：按優先度尋找：`summary` > `description` > `abstract`
- **格式範例**：
```yaml
---
summary: "這是文章的簡要描述"
title: "文章標題"
date: "2024-01-01"
---
```

**Fallback 機制**（上游 SQLite 保證檔名格式，僅需考慮內容異常）：
- **缺少 front matter 或摘要欄位**：取正文首段或首個 H2 標題下的段落作為摘要
- **標題結構異常**：若無標題結構，則標記為「無結構」但仍參與評估

### 4.2 總覽清單格式
```json
[
  {
    "id": 1297,
    "title": "dForce Launches RWA Market Focused on Assets",
    "summary": "dForce 推出專注於大中華區資產的首個 RWA 市場，旨在將真實世界資產與 DeFi 結合...",
    "headings": [
      "H1: dForce Launches the First RWA Market Focused on Assets Originated from Greater China",
      "H2: The Rise of Real-World Assets",
      "H2: Introducing dForce RWA Markets & Vaults",
      "H2: RWA Markets: Tailored, Asset-Specific",
      "H3: Key Features and Benefits"
    ]
  },
  {
    "id": 8268,
    "title": "OpenSea Pledges Million NFT Reserve",
    "summary": "OpenSea 承諾投入 100 萬美元支持 NFT 儲備基金...",
    "headings": [
      "H1: OpenSea Pledges 1 Million to NFT Reserve Ahead of",
      "H2: Background",
      "H2: Impact Analysis"
    ]
  }
]
```

#### 4.2.1 CSV 格式 (人類閱讀)
```csv
ID,標題,摘要,標題結構
1297,"dForce Launches RWA Market","dForce 推出專注於大中華區資產...","H1:dForce Launches the First RWA Market|H2:The Rise of Real-World Assets|H2:Introducing dForce RWA Markets"
8268,"OpenSea Pledges Million NFT Reserve","OpenSea 承諾投入 100 萬美元...","H1:OpenSea Pledges 1 Million|H2:Background|H2:Impact Analysis"
```

### 4.3 輸出規格

**輸出檔案**（檔名包含日期 timestamp，格式 YYYYMMDD）：
```
data/output/
├── 20241213_overview.json      # 總覽清單 (LLM 輸入用)
├── 20241213_overview.csv       # 總覽清單 (人類閱讀用) - 可選
├── 20241213_rankings.json      # 分類排序結果
└── 20241213_report.md          # 人類可讀報告
```

#### 4.3.1 雙層評估結果

**第一層：文章分類標籤** - 每篇文章的完整分類歸屬
**第二層：分類內排序** - 每個分類內按價值排序

```json
{
  "article_classifications": [
    {
      "id": 1297,
      "title": "dForce Launches the First RWA Market",
      "categories": ["technical_education", "investment_analysis", "industry_news", "project_introduction"]
    },
    {
      "id": 8155,
      "title": "Linea Everything You Need to Know",
      "categories": ["technical_education", "community_content"]
    },
    {
      "id": 7835,
      "title": "ZIG is available for trading",
      "categories": ["skip"]
    }
  ],
  "category_rankings": {
    "technical_education": {
      "ranking": [1297, 8155, 7906],
      "reason": "dForce (1297) 提供最深度的 RWA 技術架構說明，Linea (8155) 為完整的 Layer2 技術教學，Tempo (7906) 為新區塊鏈技術介紹"
    },
    "investment_analysis": {
      "ranking": [1297, 8268],
      "reason": "dForce (1297) 包含具體市場數據和投資機會分析，OpenSea (8268) 的資金投入對市場有重大影響"
    },
    "skip": {
      "ranking": [7835, 8016, 8017, 8018],
      "reason": "都為簡單的代幣上線交易公告，缺乏深度分析價值"
    }
  }
}
```

#### 4.3.2 分類定義

- **investment_analysis**: 投資分析、市場機會、財務數據
- **technical_education**: 技術教學、協議原理、開發指南
- **industry_news**: 重要動態、政策變化、市場事件
- **project_introduction**: 新項目、功能更新、生態介紹
- **market_trends**: 趨勢分析、宏觀預測、數據報告
- **community_content**: 科普內容、討論話題、入門指南
- **others**: 有價值但無法明確歸類的內容
- **skip**: 建議跳過的低價值內容

#### 4.3.3 人類可讀報告範例
```markdown
# 內容分類評估報告

## 執行摘要
- 處理文章數：18 篇
- Token 消耗：456 tokens
- 處理時間：42 秒
- 生成分類：7 個有效分類
- 高價值文章（多分類重疊）：3 篇

## 分類內排序結果

### 投資分析 (Investment Analysis)
1. dForce RWA 市場分析 - 深度市場數據和投資機會分析
2. OpenSea NFT 儲備基金 - 重大資金投入影響市場估值

### 技術教學 (Technical Education)
1. dForce RWA 市場分析 - RWA 技術架構詳細說明
2. Linea 完整指南 - Layer2 協議技術教學

### 行業動態 (Industry News)
1. Stripe-Paradigm 合作 - 重大行業合作消息
2. OpenSea NFT 儲備基金 - 重要行業資金投入動態

### 跳過內容 (Skip)
- 4篇代幣上線公告 - 簡單交易通知，缺乏深度價值

## 多分類重疊分析
**高價值識別**：
- dForce (ID: 1297): 4個分類重疊 → 最高優先級
- OpenSea (ID: 8268): 2個分類重疊 → 高優先級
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
- **數據流單向**：提取 → 總覽 → 評分
- **配置驅動**：關鍵參數外部化
- **錯誤隔離**：單文件錯誤不影響整體流程
- **最小必要中間成果**：系統以一次性處理為主，僅保留重現和除錯必要的中間文件（overview.json/CSV）

### 5.3 工作流程
```
清洗後文檔 (.md 文件)
        ↓
[結構提取器] → 提取標題、摘要、標題結構
        ↓
[總覽生成器] → 生成 overview.json (給 LLM) + overview.csv (給人類)
        ↓
[智能評分器] → LLM 雙層分類評估
        ↓
輸出結果 → rankings.json + report.md
```

## 6. 配置管理

### 6.1 主配置文件 (settings.yaml)
```yaml
llm:
  model: "gpt-5-mini"
  temperature: 1
  max_completion_tokens: 5000
  timeout: 120

processing:
  extract_only: false  # 是否只做提取，不調用 LLM

paths:
  input_dir: "data/input"
  output_dir: "data/output"
  log_dir: "logs"
```

### 6.2 Prompt 模板
- `config/prompts/evaluation_draft.txt`: 雙層分類評估 prompt
  - 第一層：文章分類標籤歸屬
  - 第二層：分類內價值排序
  - 包含 8 分類定義和 6 個排序標準

## 7. 錯誤處理策略

### 7.1 文件級錯誤
- **策略**：記錄錯誤，繼續處理其他文件
- **恢復**：生成錯誤報告，標記問題文件

### 7.2 API 級錯誤
- **重試機制**：最多重試 3 次
- **降級策略**：API 失敗時保存中間結果
- **監控**：Token 消耗預警

### 7.3 數據完整性
- **校驗**：輸入文件格式檢查
- **記錄**：處理過程和錯誤統計
- **容錯**：允許部分文件失敗但繼續處理

## 8. 成功指標

### 8.1 功能指標
- ✅ 批量提取文章結構信息（允許部分失敗）
- ✅ 生成雙層分類排序結果
- ✅ 產出完整的 JSON + CSV + 報告檔案

### 8.2 監控指標
- 📊 結構提取成功率統計
- 📊 Token 消耗量記錄
- 📊 API 調用成本追蹤

### 8.3 技術指標
- ✅ 系統穩定運行（錯誤不中斷流程）
- ✅ 模組化代碼結構
- ✅ 完整的配置管理和日誌

## 9. 里程碑規劃

### Phase 1: MVP 實現 (Week 1)
- ✅ 基礎結構提取功能
- ✅ 總覽生成器
- ✅ 簡單 LLM 評分

### Phase 2: 功能完善 (Week 2)
- ✅ 錯誤處理機制
- ✅ 配置管理系統
- ✅ CLI 介面優化

### Phase 3: 生產就緒 (Week 3)
- ✅ 性能優化
- ✅ 完整測試覆蓋
- ✅ 部署文檔

## 10. 風險評估

### 10.1 技術風險
- **API 限流**：影響評分功能
- **解析失敗**：markdown 格式異常
- **依賴變更**：第三方庫更新

### 10.2 業務風險
- **評價偏差**：LLM 判斷與人工標準不一致
- **成本超支**：token 消耗超出預期
- **擴展性**：文章數量激增時性能下降

### 10.3 緩解策略
- 多模型測試驗證
- 成本監控告警
- 分批處理機制