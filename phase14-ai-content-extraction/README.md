# Phase 14 — AI 原生內容抓取與清洗

Phase 14 利用 AI 服務商的原生網路檢索能力，取代複雜的網頁爬蟲技術棧，專注於內容品質而非技術複雜度。

## 核心理念

**放棄技術爬蟲，擁抱 AI 原生能力**
- Gemini 2.5 Flash 主要方案（Deep Research + Web Browsing）
- ChatGPT Search 備案方案（文檔化但暫不實作）
- 將網頁清洗工作完全委託給 AI，專注於結果處理和品質監控

## 專案結構（極簡）

### 核心實作
- `src/config_manager.py` — YAML 配置載入和管理
- `src/logging_utils.py` — 統一日誌初始化和配置管理
- `src/url_loader.py` — SQLite 讀取和 URLRecord 資料結構
- `src/gemini_client.py` — Gemini API 調用和 ContentResult 資料結構
- `src/content_processor.py` — 主要處理邏輯
- `src/error_logger.py` — 月度錯誤日誌
- `src/utils.py` — 檔案命名工具
- `main.py` — 命令列入口

### 配置檔案
- `config/settings.yaml` — 主配置文件（查詢條件、API 設定等）
- `config/custom_settings.yaml` — 用戶自訂配置（可選）
- `config/prompts/default.txt` — 預設提示詞模板
- `config/prompts/custom.txt` — 用戶自訂提示詞（可選）

### 輸出資料
- `data/output/markdown/` — 結構化 Markdown 檔案（YAML frontmatter + 內容）
- `data/output/logs/` — 月度錯誤日誌（YYYY-MM-errors.log）

## 資料流程

```
Phase 8 SQLite → URL 載入 → Gemini API 調用 → YAML+Markdown 檔案輸出
```

**處理邏輯（極簡）**:
1. **一次性從 Phase 8 SQLite 讀取所有符合條件的 URL**
2. **逐一調用 Gemini API 進行內容抓取和清洗**
3. **成功**: 產生 `{url_id}_{title}.md` 檔案（包含 YAML frontmatter）
4. **失敗**: CLI 顯示錯誤 + 寫入月度錯誤日誌

## 快速開始

### 環境設定
```bash
# 安裝核心依賴
pip install -r requirements.txt

# 設定敏感資訊 (.env)
cp .env.example .env
# 編輯 .env: GEMINI_API_KEY=your_api_key_here

# 調整業務設定 (config/settings.yaml)
# 編輯查詢條件、處理參數等
```

### 開發與測試環境設定
```bash
# 安裝開發依賴（包含測試工具）
pip install -r requirements.txt

# 運行單元測試
python -m pytest tests/ -v

# 運行測試並生成覆蓋率報告
python -m pytest tests/ --cov=src --cov-report=html

# 運行特定測試文件
python -m pytest tests/test_config_manager.py -v

# 運行包含異步功能的測試（如有）
python -m pytest tests/ -v --asyncio-mode=auto
```

### CI/CD 環境設定
如果要在 CI 環境中執行測試，請確保安裝以下依賴：
```bash
# 必要的測試依賴
pip install pytest>=7.0.0 pytest-asyncio>=0.21.0 pytest-cov>=4.0.0

# 可選的代碼品質工具
pip install black>=23.0.0 flake8>=6.0.0
```

### 基本用法
```bash
# 使用預設配置（config/settings.yaml）
python3 main.py

# 使用自訂配置檔案
python3 main.py --config config/custom_settings.yaml

# 命令列覆寫特定參數（覆寫配置檔案設定）
python3 main.py --limit 50 --result relevant,uncertain

# CLI 輸出範例：
# Loading config: config/settings.yaml
# Query filters: result=[relevant], confidence=[high], limit=10
# Loaded 10 URLs from database
# Processing 1/10 - 001: Bitcoin breaks 100K milestone... ✓
# Processing 2/10 - 002: New DeFi protocol launches... ✗ (API timeout)
# Processing 3/10 - 003: Podcast episode... ✗ (Unsupported file type: .mp3)
# Processing 4/10 - 004: Ethereum upgrade news... ✓
# Completed: 8 success, 2 failed (80.0% success rate)
# Total time: 720.5s, Average: 72.1s per URL
```

### 配置檔案範例

**.env** (敏感資訊，不進版控)：
```bash
# API Keys
GEMINI_API_KEY=your_api_key_here

# 路徑設定
DB_PATH=../phase8-smart-screening/data/index.db

# 可選：環境設定
ENVIRONMENT=development
LOG_LEVEL=INFO
```

**config/settings.yaml** (業務設定，可進版控)：
```yaml
# 查詢條件和處理邏輯
query:
  result: ["relevant"]          # 篩選條件
  confidence: ["high"]          # 信心度
  limit: 10                     # 處理數量
  published_after: null         # 時間範圍 (YYYY-MM-DD)
  order_by: "published"         # 排序欄位
  order_direction: "DESC"       # 排序方向

# Gemini API 行為設定 (API Key 從 .env 讀取)
gemini:
  model: "gemini-2.5-flash"
  prompt_file: "config/prompts/default.txt"
  timeout: 120
  max_retries: 3

# 輸出設定
output:
  markdown_dir: "data/output/markdown"
  logs_dir: "data/output/logs"
  filename_template: "{url_id}_{title}"

# 處理設定
processing:
  min_content_length: 100
```

## 自定義 YAML 輸出格式

### ⚠️ 重要：Prompt 和輸出格式必須同步修改

**系統只驗證 YAML 格式正確性，不驗證內容結構**。用戶必須確保：

1. **Prompt 文件**（`config/prompts/default.txt`）明確指定期望的 YAML 格式
2. **YAML frontmatter** 結構與 Prompt 要求完全一致

### 自定義範例

**config/prompts/crypto_analysis.txt**：
```
請分析以下加密貨幣新聞內容，並提供以下格式回覆：

---
summary: "一句話摘要主要內容"
keywords: ["關鍵詞1", "關鍵詞2", "關鍵詞3"]
word_count: 1500
bitcoin_mentions: 5
defi_protocols: ["Uniswap", "Compound"]
price_mentioned: true
sentiment: "positive"
---

# 文章標題

清洗後的文章內容...

請確保：
- 嚴格遵守上述 YAML 格式
- keywords 和 defi_protocols 使用 JSON 陣列格式
- sentiment 只能是 "positive"、"negative" 或 "neutral"
- price_mentioned 只能是 true 或 false
```

**對應的使用**：
```bash
python3 main.py --config config/settings.yaml --prompt-file config/prompts/crypto_analysis.txt
```

## 技術優勢

### 相較於 Phase 11 Crawl4AI
- ❌ **技術債務**: 無複雜爬蟲配置和選擇器維護
- ❌ **內容雜訊**: 無需處理 DOM 解析和清洗規則
- ✅ **AI 智能**: 自動理解內容結構和重要性
- ✅ **完全自定義**: 用戶可定義任意 YAML 輸出格式
- ✅ **極簡架構**: 6 個核心檔案，易於維護和擴展

### 輸出格式範例

```yaml
---
summary: "Bitcoin 突破歷史新高，達到 100,000 美元"
keywords: ["Bitcoin", "BTC", "100K", "歷史新高"]
related_topics: ["加密貨幣市場", "機構採用", "ETF 需求"]
---

# Bitcoin 達到歷史新高 $100,000

比特幣今日突破重要心理關卡，首次觸及 100,000 美元...

## 市場分析

機構投資者持續湧入...
```

## 依賴項目

### 必要套件（極簡）
- **google-generativeai** — Gemini API 官方客戶端
- **python-dotenv** — 環境變數管理
- **python-frontmatter** — YAML frontmatter 專業解析
- **PyYAML** — 配置文件解析

### Phase 依賴
- **Phase 8 資料庫**: URL 來源 `../phase8-smart-screening/data/index.db`

## 版本歷史
- **v1.0** (Current): 極簡架構，Gemini 2.5 Flash 實作，取代 Crawl4AI