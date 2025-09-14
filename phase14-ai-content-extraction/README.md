# Phase 14 — AI 原生內容抓取與清洗

Phase 14 利用 AI 服務商的原生網路檢索能力，取代複雜的網頁爬蟲技術棧，專注於內容品質而非技術複雜度。

## 核心理念

**放棄技術爬蟲，擁抱 AI 原生能力**
- Gemini 2.5 Flash 主要方案（Deep Research + Web Browsing）
- ChatGPT Search 備案方案（文檔化但暫不實作）
- 將網頁清洗工作完全委託給 AI，專注於結果處理和品質監控

## 專案結構（極簡）

### 核心實作
- `src/models.py` — 資料結構：URLRecord, ContentResult
- `src/gemini_client.py` — Gemini API 調用和提示詞
- `src/url_loader.py` — 從 Phase 8 SQLite 讀取 URL（重用 Phase 11）
- `src/content_processor.py` — 主要處理邏輯
- `src/error_logger.py` — 月度錯誤日誌
- `src/utils.py` — 檔案命名工具
- `main.py` — 命令列入口

### 輸出資料
- `data/output/markdown/` — 結構化 Markdown 檔案（YAML frontmatter + 內容）
- `data/output/logs/` — 月度錯誤日誌（YYYY-MM-errors.log）

## 資料流程

```
Phase 8 SQLite → URL 載入 → Gemini API 調用 → YAML+Markdown 檔案輸出
```

**處理邏輯（極簡）**:
1. **從 Phase 8 SQLite 讀取 URL 清單**
2. **逐一調用 Gemini API 進行內容抓取和清洗**
3. **成功**: 產生 `{url_id}_{title}.md` 檔案（包含 YAML frontmatter）
4. **失敗**: CLI 顯示錯誤 + 寫入月度錯誤日誌

## 快速開始

### 環境設定
```bash
# 安裝依賴
pip install -r requirements.txt

# 配置 API Key 和資料庫路徑
cp .env.example .env
# 編輯 .env:
# GEMINI_API_KEY=your_api_key_here
# PHASE8_DB_PATH=../phase8-smart-screening/data/index.db
```

### 基本用法
```bash
# 批量處理（預設：相關度高的 URL，限制 10 個）
python3 main.py --limit 10

# CLI 輸出範例：
# Processing 001: Bitcoin breaks 100K milestone... ✓
# Processing 002: New DeFi protocol launches... ✗ (API timeout)
# Processing 003: Ethereum upgrade news... ✓
# Completed: 8 success, 2 failed
```

## 技術優勢

### 相較於 Phase 11 Crawl4AI
- ❌ **技術債務**: 無複雜爬蟲配置和選擇器維護
- ❌ **內容雜訊**: 無需處理 DOM 解析和清洗規則
- ✅ **AI 智能**: 自動理解內容結構和重要性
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

### Phase 依賴
- **Phase 8 資料庫**: URL 來源 `../phase8-smart-screening/data/index.db`
- **Phase 11 模組**: 重用 `sqlite_reader.py`（已複製並標注 TODO）

## 設計理念

**迭代實驗法**: MVP → 測試邊界 → 學習經驗 → 新 phase

**Phase 14 實驗目標**:
1. 驗證 AI 原生能力能否取代複雜爬蟲技術棧
2. 建立內容品質基準，為 Phase 13 提供清洗後資料
3. 累積 AI 內容處理的成功經驗

**技術債務隔離**: 避免在現有 phase 擴展，保持代碼清潔度

## 版本歷史
- **v1.0** (Current): 極簡架構，Gemini 2.5 Flash 實作，取代 Crawl4AI