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

# 2. 安裝依賴
pip install -r requirements.txt

# 3. 設置 API 金鑰
cp .env.example .env
# 編輯 .env，填入你的 OPENAI_API_KEY

# 4. 準備輸入數據
# 將 Phase 1 的 CSV 文件放入 data/input/ 目錄
```

### 基本使用
```bash
# 標準運行（推薦）
python run.py --input data/input/articles.csv --budget 50

# 自定義參數
python run.py \
  --input data/input/articles.csv \
  --budget 30 \
  --threshold 7 \
  --batch-size 50 \
  --output data/output/projects.csv
```

## 🏗️ 系統架構

### 核心組件
1. **CSV Reader** - 讀取 Phase 1 客製化數據（支援 CSV、JSON、JSONL）
2. **Custom AI Filter** - 自研標題分析模組，直接呼叫 OpenAI API
3. **Smart Crawler** - Crawl4AI 主力 + Fallback 機制確保成功率
4. **Custom AI Analyzer** - 自研深度分析模組，專為項目發現優化
5. **Luigi Orchestrator** - 工作流編排和任務管理

## 📊 處理流程

### Layer 1: 自研標題篩選
- **輸入**：4000+ 篇文章標題（來自客製化 RSS 系統）
- **處理**：直接呼叫 OpenAI API，自定義提示詞
- **輸出**：項目相關性評分 + 緊急度標記 + 信心度指標
- **成本**：約 $2-5（透明可控）

### Layer 1.5: 智能內容獲取
- **主力**：Crawl4AI，LLM 友好的 Markdown 輸出
- **備用**：requests + BeautifulSoup 處理簡單頁面
- **終極**：Playwright 處理複雜 SPA 應用
- **成功率**：95%+ 綜合覆蓋率

### Layer 2: 自研深度分析  
- **輸入**：Layer 1 篩選的高品質內容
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
├── docs/                    # 文檔
│   ├── PRD.md              # 產品需求文檔
│   └── TECHNICAL_SPEC.md   # 技術規格文檔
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
│   ├── checkpoints/       # Luigi 斷點存檔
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
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini  # 可選，預設使用性價比最高的模型
MAX_CONTENT_LENGTH=50000   # 文章最大字數限制
CRAWLER_DELAY=1            # 爬蟲延遲秒數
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

## 🔧 故障排除

### 常見問題
1. **API 限流**：降低並發數或增加延遲
2. **爬蟲失敗**：檢查網路連線或啟用 Playwright
3. **記憶體不足**：減小批次處理大小
4. **成本超支**：調整篩選閾值或減少處理量

### 日誌檢查
```bash
# 查看最新日誌
tail -f data/logs/app.log

# 查看錯誤信息
grep ERROR data/logs/app.log
```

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