# CLAUDE.md
This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 專案概述
此為 LongTail 專案的 Phase 9 - URL-to-Markdown 爬蟲系統。將 Phase 8 篩選的 410+ 相關 URL 轉換為結構化的加密貨幣項目資訊。

## 核心處理流程
Phase 8 SQLite → URL 清單 → 網頁爬取 → 原始 Markdown 保存 + AI 加工 → 結構化輸出

## 開發指令

### 基本運行
```bash
# 安裝依賴
pip install crawl4ai>=0.7.0 openai>=1.0.0 anthropic>=0.21.0

# 運行主程序
python src/main.py --confidence high

```

### 測試
```bash
# 運行所有測試 (TODO: 測試尚未實作)
# python -m unittest discover tests/
```

## 關鍵配置

系統使用 `.env` 文件配置，複製 `.env.example` 並填入 API Key：
```bash
# 基本配置
PHASE8_DB_PATH=../phase8-smart-screening/data/index.db
OUTPUT_RAW_DIR=data/output/raw
OUTPUT_PROCESSED_DIR=data/output/processed

# LLM 配置
LLM_PROVIDER=openai
LLM_MODEL=gpt-5-mini
OPENAI_API_KEY=your_key_here
```

## 核心模組

### 業務邏輯層
- **SQLiteReader** - Phase 8 數據庫讀取：`query()`
- **CSVReader** - CSV 數據讀取：`read_urls_one_by_one()`
- **WebCrawler** - 網頁爬取：`crawl()`
- **RetryHandler** - 重試處理：`retry_crawl()`, `should_retry()`
- **LLMClient** - LLM API：`call_API()`, `get_token_count()`
- **PromptLoader** - Prompt 管理：`load_template()`, `build_prompt()`
- **ResponseParsers** - AI 回應解析：`parse()`

### 存儲服務層
- **RawStorage** - 原始 Markdown 存儲：`save_markdown_file()`
- **ProcessedStorage** - 處理結果存儲：`save_processed_file()`
- **EventStorage** - 事件日誌：`log_event()`
- **ProgressStorage** - 進度狀態：`save_status()`, `get_stats()`
- **AnalyticsStorage** - 分析報告存儲：`save_daily_report()`

### 協調控制層
- **ProcessScheduler** - 處理協調：`get_next_article()`, `mark_completed()`, `mark_failed()`

### 分析展示層
- **ProgressReporter** - 進度數據：`print_progress()`, `print_final_report()`

## MVP 設計原則

- **單筆順序處理**: 不做併發，簡單可靠
- **失敗允許**: 失敗就記錄日誌，繼續下一個
- **進度追蹤**: 記錄處理狀態，便於監控

## 檔案命名規範
- 原始檔案: `{id}_{project}_{safe_title}.md`
- 日誌檔案: `{category}_YYYY-MM-DD.{format}`

## 相關文檔

- **[README.md](README.md)** - 產品入口和快速開始
- **[PRD.md](docs/PRD.md)** - 產品需求和業務目標
- **[SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md)** - 系統架構設計
- **[IMPLEMENTATION_REFERENCE.md](docs/IMPLEMENTATION_REFERENCE.md)** - 完整 API 接口文檔