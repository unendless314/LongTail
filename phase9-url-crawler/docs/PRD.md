# Phase 9 URL-to-Markdown 爬蟲系統 - 產品需求文檔

## 🎯 專案定位

從預篩選的高質量文章清單中批量獲取目標 URL，並使用爬蟲工具和 LLM 做內容保存和加工。

## 📋 核心處理流程

```
SQLite / CSV → URL 清單 → 網頁爬取 → 原始 Markdown 保存 + AI 加工 → 結構化輸出
```

## 🚀 MVP 設計原則

- **單筆順序處理**: 不做併發，簡單可靠
- **失敗允許**: 失敗就記錄日誌，繼續下一個
- **進度追蹤**: 記錄處理狀態，便於監控

## 🎁 功能需求

### F1. 數據來源處理
**優先級**: P0  
**描述**: 從 SQLite 數據庫或 CSV 檔案獲取 URL 清單，支援 SQL 篩選控制

**核心模組**:
- **SQLiteReader**: SQLite 數據庫讀取，`query(result, confidence, period)`
- **CSVReader**: CSV 數據讀取，`read_urls_one_by_one()`

**功能要點**:
- 支援基於信心度的篩選（high/medium/low）
- 支援基於相關度的篩選 （relevant/uncertain/irrelevant）
- 支援基於時間範圍的篩選（published_from/published_to）

### F2. 網頁內容抓取
**優先級**: P0  
**描述**: 穩定抓取網頁內容並轉換為 Markdown 格式

**核心模組**:
- **WebCrawler**: 網頁爬取，`crawl(url)`
- **RetryHandler**: 重試處理，`retry_crawl()`, `should_retry()`

**功能要點**:
- 使用爬蟲程式進行網頁爬取
- 容錯處理和智能重試（網絡錯誤重試2-3次）
- 原始內容完整保存備份

### F3. AI 智能分析
**優先級**: P0  
**描述**: 從非結構化內容中提取結構化的項目資訊

**核心模組**:
- **LLMClient**: LLM API 調用，`call_API(content, prompt)`
- **PromptLoader**: Prompt 管理，`load_template()`, `build_prompt()`
- **ResponseParsers**: AI 回應解析，`parse()`

**提取目標**:
- 項目基本信息（名稱、類型、階段）
- 技術特點和創新點
- 代幣經濟模型（如有）
- 團隊和融資信息（如有）
- 風險因素識別

### F4. 結構化存儲
**優先級**: P0  
**描述**: 生成統一格式的項目資料和狀態管理

**核心模組**:
- **RawStorage**: 原始 Markdown 存儲，`save_markdown_file()`
- **ProcessedStorage**: 處理結果存儲，`save_processed_file()`
- **EventStorage**: 事件日誌，`log_event()`
- **ProgressStorage**: 進度狀態，`save_status()`, `get_stats()`

**輸出格式**:
- 標準化的項目資訊模板
- 清晰的層次結構組織
- 檔案命名規範: `{id}_{project}_{safe_title}.md`

### F5. 處理協調與監控
**優先級**: P1  
**描述**: 處理協調和進度監控

**核心模組**:
- **ProcessScheduler**: 處理協調，`get_next_article()`, `mark_completed()`, `mark_failed()`
- **ProgressReporter**: 進度數據，`print_progress()`, `print_final_report()`
- **AnalyticsStorage**: 分析報告存儲，`save_daily_report()`

**監控維度**:
- 實時處理進度追蹤
- 成功失敗率統計分析
- 錯誤原因分類診斷

## ⚡ 品質標準

### 性能需求
- **處理速度**: 單篇文章完整處理時間 < 30秒
- **資源消耗**: 內存使用峰值 < 2GB
- **可用性**: 系統連續運行時長 > 24小時無故障

### 準確性需求
- **網頁爬取成功率**: > 85%
- **AI 項目資訊提取成功率**: > 80%
- **原始數據完整保存率**: = 100%
- **輸出格式標準化程度**: = 100%

## 🏆 MVP 成功標準

### 核心目標
- **數據覆蓋**: 成功處理 85% 以上的目標 URL 清單
- **準確度**: 人工抽樣檢查，關鍵信息準確率達 80% 以上
- **穩定性**: 系統連續運行 24 小時以上無中斷
- **可用性**: 用戶能在 5 分鐘內完成環境配置並開始處理

### 驗證方法
- 處理預定義的 URL 清單
- 生成結構化的內容資訊文件
- 產出原始 Markdown 和處理後的結構化資料
- 提供完整的處理日誌和進度報告

---

## 📚 相關文檔

- **[CLAUDE.md](../CLAUDE.md)** - 開發指引和模組索引
- **[TECHNICAL_SPEC.md](TECHNICAL_SPEC.md)** - 技術實現方案和架構細節
- **[API_REFERENCE.md](API_REFERENCE.md)** - 完整的開發接口文檔