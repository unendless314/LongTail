# Phase 15 ChatGPT Content Extraction System

基於 ChatGPT API + Web Search Tool 的智能內容抓取與清洗系統，專為加密貨幣相關內容設計。

## 🎯 專案概述

Phase 15 是 LongTail 加密項目早期發現系統的核心組件，使用 ChatGPT API 替代 Phase 14 的 Gemini 實現，避免 Google 內容審查政策對加密貨幣內容的限制。

### 核心功能
- 🌐 **智能網頁抓取**: 使用 ChatGPT API + Web Search Tool 提取網頁內容
- 🧹 **AI 內容清洗**: 自動移除雜訊，保留核心文章內容
- 📄 **結構化輸出**: 生成標準化 YAML frontmatter + Markdown 格式
- 📊 **批量處理**: 支援大量 URL 的自動化處理
- 🔍 **智能篩選**: 從 Phase 8 資料庫篩選相關內容
- ⚡ **安全限制**: 內建查詢限制避免系統崩潰

## 🚀 快速開始

### 1. 環境準備

```bash
# 安裝依賴
pip install -r requirements.txt

# 設定環境變數
cp env.example .env
# 編輯 .env 檔案，填入您的 OpenAI API Key
```

### 2. 配置設定

編輯 `config/settings.yaml`：

```yaml
chatgpt:
  model: "gpt-5-mini"          # 成本效益模型
  api_key: "從環境變數載入"

query:
  result: ["relevant"]          # 篩選相關內容
  confidence: ["high"]          # 高置信度
  limit: 100                   # 處理數量限制
  published_after: "2025-09-14"  # 時間範圍
```

### 3. 基本使用

```bash
# 查看資料庫統計
python3 main.py --stats-only

# 預覽模式（不實際處理）
python3 main.py --dry-run --limit 5

# 處理 10 個最新文章
python3 main.py --limit 10

# 測試單一 URL
python3 main.py --url "https://coindesk.com/tech/2024/01/15/example-article"
```

## 📖 詳細使用說明

### 命令列選項

```bash
# 基本操作
python3 main.py                              # 使用預設配置
python3 main.py --limit 10                   # 限制處理 10 個 URL
python3 main.py --config config/custom.yaml  # 使用自訂配置

# 篩選選項
python3 main.py --result relevant,uncertain  # 篩選結果類型
python3 main.py --confidence high,medium     # 篩選置信度
python3 main.py --id 8508                    # 處理指定 ID

# 測試模式
python3 main.py --dry-run                    # 預覽模式
python3 main.py --sample 5                   # 隨機取樣
python3 main.py --stats-only                 # 只顯示統計

# 輸出控制
python3 main.py --output-dir custom/path     # 自訂輸出目錄
python3 main.py --no-skip-existing           # 重新處理已存在檔案
python3 main.py --log-level DEBUG            # 詳細日誌
```

### 查詢配置

系統支援強大的 SQL 查詢配置，避免處理過多資料導致崩潰：

```yaml
query:
  result: ["relevant", "uncertain"]     # 結果類型篩選
  confidence: ["high", "medium"]        # 置信度篩選
  limit: 100                           # 處理數量限制
  published_after: "2025-09-14"        # 開始日期
  published_before: "2025-09-20"       # 結束日期（可選）
  order_by: "published"                # 排序欄位
  order_direction: "DESC"              # 排序方向
```

### 輸出格式

處理後的檔案保存為 `{id}_{title}.md` 格式：

```markdown
---
System Prompt 指定的 YAML 內容
---
```

# 文章標題

清洗後的 Markdown 內容...
```

## ⚙️ 高級功能

### 1. 批量處理監控

```bash
# 啟用檔案日誌
python3 main.py --enable-file-logging --limit 50

# 查看處理進度
tail -f data/output/logs/error_log_2025-01.log
```

### 2. 品質控制

系統內建多重品質檢查：
- 最小內容長度驗證（預設 300 字元）
- YAML frontmatter 格式驗證
- URL 可訪問性檢查
- 內容完整性評估

### 3. 錯誤處理

- **自動重試**: API 超時、限制錯誤自動重試
- **錯誤分類**: 區分可重試和不可重試錯誤
- **月度日誌**: 錯誤記錄按月歸檔

## 📊 系統監控

### 處理統計

```bash
# 查看資料庫統計
python3 main.py --stats-only

# 輸出範例：
📈 資料庫統計:
   total_records: 8756
   by_result: {'relevant': 479, 'uncertain': 502, 'irrelevant': 7745}
   by_confidence: {'high': 7263, 'medium': 1283, 'low': 180}
   date_range: {'earliest': '2011-04-27', 'latest': '2025-09-16'}
```

### 成功率監控

系統自動計算和報告：
- 處理成功率
- API 調用次數
- 平均處理時間
- 錯誤類型分佈

## 🔧 疑難排解

### 常見問題

1. **API Key 錯誤**
   ```bash
   ❌ 錯誤: 未設定 OPENAI_API_KEY 環境變數
   ```
   解決：檢查 `.env` 檔案中的 API Key 設定

2. **資料庫連接失敗**
   ```bash
   ❌ 錯誤: 找不到 Phase 8 資料庫
   ```
   解決：確認 `../phase8-smart-screening/data/index.db` 路徑正確

3. **處理速度慢**
   - 調整 `limit` 參數減少處理數量
   - 檢查網路連接
   - 監控 API 限制

### 效能調優

```yaml
# 針對不同需求的配置建議

# 測試環境（快速驗證）
query:
  limit: 5
  published_after: "2025-09-16"

# 生產環境（穩定處理）
query:
  limit: 50
  published_after: "2025-09-10"

# 大批量處理（謹慎使用）
query:
  limit: 200
  published_after: "2025-09-01"
```

## 📁 專案結構

```
phase15-chatgpt-extraction/
├── main.py                    # 主程式入口
├── config/
│   ├── settings.yaml          # 主配置檔案
│   └── prompts/
│       └── default.txt        # AI 提示詞模板
├── src/
│   ├── chatgpt_client.py      # ChatGPT API 客戶端
│   ├── content_processor.py   # 內容處理核心
│   ├── config_manager.py      # 配置管理
│   ├── url_loader.py          # 資料庫查詢
│   ├── error_logger.py        # 錯誤日誌
│   └── utils.py               # 工具函數
├── data/output/
│   ├── markdown/              # 輸出檔案
│   └── logs/                  # 錯誤日誌
├── requirements.txt           # Python 依賴
└── README.md                  # 本檔案
```

## 🤝 開發指南

### 環境設定

```bash
# 開發環境
git clone <repository>
cd phase15-chatgpt-extraction
pip install -r requirements.txt
cp env.example .env
```

### 測試流程

1. **配置驗證**: `python3 main.py --stats-only`
2. **單一測試**: `python3 main.py --url <test_url>`
3. **小批量測試**: `python3 main.py --limit 3 --dry-run`
4. **生產運行**: `python3 main.py --limit 50`

### 自訂提示詞

編輯 `config/prompts/default.txt` 來調整 AI 處理行為：

```txt
Role: Content Extraction & Markdown Formatter...

## Instructions:
1. Content Retrieval: Use web search tool...
2. Content Cleaning: Remove navigation...
3. Output Format: Generate Markdown with YAML frontmatter...
```

**⚠️ 重要提醒**:
- **System Prompt**: 完整任務說明在 `config/prompts/default.txt`
- **User Message**: 目前在 `src/chatgpt_client.py:180` 行有硬編碼
- **調整建議**: 如大幅修改 system prompt 模板，可能需要同步調整 user message 格式

```python
# 當前實現 (chatgpt_client.py)
{"role": "user", "content": f"Please extract and clean content from this URL: {url}"}

# 純數據版本 (可選)
{"role": "user", "content": url}  # 僅傳遞 URL，所有指令在 system prompt
```

## 📞 支援與回饋

如需技術支援或回報問題，請參考：
- Phase 15 技術文檔: `docs/TECH_SPEC.md`
- 產品需求文檔: `docs/PRD.md`
- Claude 開發指南: `CLAUDE.md`

---

**License**: Part of LongTail Cryptocurrency Discovery Project
**Version**: Phase 15 (2025)
**Powered by**: ChatGPT API + Web Search Tool