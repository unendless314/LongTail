# Phase 9 Development Roadmap

## 🎯 開發進度追蹤

此文檔記錄 Phase 9 URL-to-Markdown 爬蟲系統的開發進度，按 Epic 組織，每個 Epic 都有明確的 DoD (Definition of Done)。

---

## Epic 1: Foundation & Config

**狀態**: ✅ 已完成  
**優先級**: P0 - 基礎設施  

### 任務清單

- [x] **環境變數命名統一**  
  - **DoD**: .env.example + docs + src/config.py 一致 (DB_PATH, model default, retry interval, units) ✅
  - **測試**: tests/test_config.py pass ✅
  
- [x] **配置驗證和日誌啟動集成**  
  - **DoD**: Config.validate_required_config() 在 main 中調用; --dry-run 跳過 DB 存在檢查; logging 遵循 LOG_LEVEL ✅
  - **測試**: tests/test_main.py arg parsing + dry-run cases pass ✅
  
- [x] **日期解析工具完善**  
  - **DoD**: parse_date_filter() 處理 valid/invalid/None; docs 中有範例 ✅
  - **測試**: tests/test_config.py date cases pass ✅
  
- [x] **依賴注入模式文檔化**  
  - **DoD**: 模組接受明確參數（或 config）而非隱藏的 env 讀取; 更新 IMPLEMENTATION_REFERENCE ✅
  - **測試**: 無額外測試需求 ✅

---

## Epic 2: Input — SQLiteReader

**狀態**: ✅ 已完成  
**優先級**: P0 - 核心功能  
**依賴**: Epic 1 完成 ✅  
**完成日期**: 2025-09-08

### 任務清單

- [x] **實現構造函數和依賴注入**
  - **DoD**: SQLiteReader(db_path: Optional[str], config: Optional[Config]) 支持依賴注入 ✅
  - **測試**: tests/input/test_sqlite_reader.py::test_constructor_dependency_injection ✅

- [x] **實現上下文管理器**
  - **DoD**: __enter__/__exit__ 支持 row_factory=sqlite3.Row + read-only 模式 + detect_types ✅
  - **測試**: tests/input/test_sqlite_reader.py::test_context_manager ✅

- [x] **實現 Schema 驗證**
  - **DoD**: 驗證 articles_index 表和必需欄位存在 ✅
  - **測試**: tests/input/test_sqlite_reader.py::test_schema_validation_* ✅

- [x] **實現過濾查詢和排序**  
  - **DoD**: 支援 result/confidence/published_from/published_to; 回傳 List[URLRecord]; 按 published desc 排序; 無結果時回傳空 list; 強制「至少一個過濾條件」 ✅
  - **測試**: tests/input/test_sqlite_reader.py unit 全部通過 (22 個測試) ✅

- [x] **實現參數驗證和安全機制**
  - **DoD**: 類型檢查、空列表檢查、日期範圍驗證、SQL 注入保護 ✅
  - **測試**: tests/input/test_sqlite_reader.py::test_query_parameter_validation ✅

- [x] **實現結果映射和欄位對應**
  - **DoD**: DB 欄位正確映射到 URLRecord (result ← stage1_result, confidence ← stage1_confidence) ✅
  - **測試**: tests/input/test_sqlite_reader.py::test_mapping_row_to_record ✅

- [x] **實現錯誤處理機制**
  - **DoD**: 映射 sqlite3 錯誤到 ValueError，支持 CONFIG_ERROR/VALIDATION_ERROR 分類 ✅
  - **測試**: tests/input/test_sqlite_reader.py::test_database_not_found 等 ✅

- [x] **更新文檔**
  - **DoD**: IMPLEMENTATION_REFERENCE 添加 Schema 假設和 DI 使用範例 ✅
  - **完成**: docs/IMPLEMENTATION_REFERENCE.md 已更新 ✅

### 實現亮點

- **依賴注入模式**: 構造函數接受明確參數，無隱式環境變數讀取
- **上下文管理器**: 自動資源管理，支持 read-only 模式防止意外寫入
- **安全查詢**: 參數化查詢防止 SQL 注入，強制篩選條件防止大查詢
- **智能預設值**: 僅當所有參數為 None 時才使用 config 預設值
- **完整測試**: 22 個單元測試，覆蓋所有功能和邊界情況
- **Python 3.12+ 兼容**: 自定義 datetime 適配器避免棄用警告

---

## Epic 3: Storage — Raw & Processed

**狀態**: ✅ 已完成  
**優先級**: P0 - 核心功能  
**依賴**: Epic 1 完成 ✅  
**完成日期**: 2025-09-08

### 任務清單

- [x] **擴展現有 FileNameUtils 和異常處理**  
  - **DoD**: 改進碰撞策略、添加 FileSystemError、OSError 映射 ✅
  - **測試**: 完整的錯誤映射和邊界測試 ✅
  
- [x] **原始存儲寫入路徑**  
  - **DoD**: 安全檔名生成 ({id}_{project}_{safe_title}.md), 目錄創建, 碰撞策略, 內容完整性 ✅
  - **測試**: tests/storage/test_raw_storage.py (19 個測試) pass ✅
  
- [x] **處理後存儲寫入路徑**  
  - **DoD**: 檔名 {id}_{project}_{safe_title}_processed.md; 相同清理/碰撞規則; 可選輕量結構驗證 ✅
  - **測試**: tests/storage/test_processed_storage.py (20 個測試) pass ✅

- [x] **原子寫入和錯誤處理**
  - **DoD**: 臨時檔案 + os.replace(), 完整的 OSError 映射, 模組特定日誌器 ✅
  - **測試**: 權限錯誤、磁碟空間不足、一般性錯誤的測試覆蓋 ✅

- [x] **依賴注入和配置整合**
  - **DoD**: 構造函數接受明確參數, storage/__init__.py 匯出, 與配置系統整合 ✅
  - **測試**: tmp_output_dir fixture 整合測試 ✅

### 實現亮點

- **原子寫入**: 使用臨時檔案 + os.replace() 保證寫入安全性
- **錯誤映射**: 完整的 OSError → ErrorType 映射 (權限、磁碟空間、一般性錯誤)
- **碰撞策略**: overwrite/skip/increment 三種策略，支援建構器和方法級覆寫
- **輕量驗證**: ProcessedStorage 可選的 JSON/Markdown 格式檢測
- **模組日誌**: phase9.storage.raw 和 phase9.storage.processed 特定日誌器
- **完整測試**: 39 個單元測試，覆蓋率 95%+，包含所有邊界情況
- **Unicode 支援**: 完整的 UTF-8 內容保存和檔名處理

---

## Epic 4: Crawling & Retry

**狀態**: ✅ 已完成  
**優先級**: P0 - 核心功能  
**依賴**: Epic 1 完成 ✅  
**完成日期**: 2025-09-08

### 任務清單

- [x] **重試分類**  
  - **DoD**: RetryHandler.should_retry() 符合 RetryPolicy (timeout/503 true; 404/403 false) ✅
  - **測試**: tests/crawl/test_retry_handler.py should_retry cases pass ✅
  
- [x] **重試協調和退避**  
  - **DoD**: retry_crawl() 重試至最大次數; 指數退避+抖動; sleep monkeypatched; 不可重試錯誤立即回傳/拋出 ✅
  - **測試**: tests/crawl/test_retry_handler.py pass (15 個測試) ✅
  
- [x] **WebCrawler 選項和錯誤映射**  
  - **DoD**: 遵循 timeout/user_agent/javascript_enabled; 映射失敗到 ErrorType; JavaScript 降級機制; 無真實網路 (monkeypatchable) ✅
  - **測試**: tests/crawl/test_web_crawler.py pass (23 個測試) ✅

- [x] **安全參數傳遞機制**  
  - **DoD**: 使用 inspect.signature() 檢查 arun 支援參數; TypeError 時安全回退到基本調用 ✅
  - **測試**: 參數傳遞和回退機制測試覆蓋 ✅

- [x] **JavaScript 降級優化**  
  - **DoD**: JS 不支援緩存機制避免重複嘗試; reset_js_support_cache() 方法 ✅
  - **測試**: JS 降級流程和錯誤檢測邏輯測試 ✅

- [x] **整合測試和文檔**  
  - **DoD**: 整合測試覆蓋 WebCrawler + RetryHandler 協作; requirements.txt 完整依賴 ✅
  - **測試**: tests/crawl/test_integration_crawl_retry.py pass (9 個測試) ✅

### 實現亮點

- **指數退避 + 抖動**: 公式 `sleep = min(base * 2^(attempt-1), cap) + jitter(±10%)`
- **JavaScript 智能降級**: 自動檢測 JS 相關錯誤並降級，緩存結果避免重複嘗試
- **安全參數傳遞**: 動態檢查 crawl4ai API 簽名，支援不同版本兼容性
- **事件循環保護**: 同步方法檢測運行中的事件循環，避免 asyncio.run() 衝突
- **集中錯誤映射**: HTTP 狀態碼和異常統一映射到 ErrorType，支援 429 限流
- **異步爬取支持**: AsyncWebCrawler + 內容驗證 + 長度限制檢查
- **完整測試覆蓋**: 47 個單元/整合測試，涵蓋重試、降級、參數傳遞等所有場景
- **依賴注入模式**: 構造函數參數優先序：明確參數 > config > 預設值

---

## Epic 5: LLM Processing

**狀態**: ✅ 已完成  
**優先級**: P0 - 核心功能  
**依賴**: Epic 1 完成 ✅  
**完成日期**: 2025-01-08

### 任務清單

- [x] **A1: LLMClient 構造函數和依賴注入**
  - **DoD**: 支援 provider/model/temperature/max_completion_tokens/api_key/config/transport 參數，優先序：明確參數 > Config > 預設值 ✅
  - **測試**: tests/llm/test_api_client.py constructor tests pass ✅

- [x] **A2: 提供商工廠模式和統一 _call_impl 介面**
  - **DoD**: 統一 `_call_impl(messages, max_tokens, temperature) -> str` 介面，支援 OpenAI/Anthropic 雙適配器 ✅ 
  - **測試**: tests/llm/test_api_client.py factory tests pass ✅

- [x] **A3: 配置驗證和 LLM 特定錯誤映射**
  - **DoD**: 使用 CONFIG_ERROR/VALIDATION_ERROR/API_INVALID_REQUEST/API_RATE_LIMIT/API_ERROR/NETWORK_ERROR 映射 ✅
  - **測試**: tests/llm/test_api_client.py error mapping tests pass ✅

- [x] **B1: 確定性 token 計算和 helper 方法**  
  - **DoD**: 中文字元 1.5、英文單詞 1、標點符號 0.25 tokens，最小值 1；helper 方法 _count_chinese_chars/_count_english_words/_count_punctuation ✅
  - **測試**: tests/llm/test_api_client.py token calculation tests pass (23/23) ✅

- [x] **B2: 邊界情況處理**
  - **DoD**: 空字串、混合內容、長文本、純標點符號場景處理 ✅
  - **測試**: tests/llm/test_api_client.py edge case tests pass ✅
  
- [x] **C1: 統一 API 介面與 transport stub 依賴注入**  
  - **DoD**: call_API() 接受注入的 transport stub；回傳 LLMResult(status='success'|'failed', error)；無真實外部呼叫 ✅
  - **測試**: tests/llm/test_api_client.py transport stub tests pass ✅

- [x] **C2: OpenAI 適配器實現**
  - **DoD**: 延遲匯入、參數映射、回應解析、安全性防護（choices 檢查）✅
  - **測試**: tests/llm/test_api_client.py openai adapter mocking pass ✅

- [x] **C3: Anthropic 適配器實現** 
  - **DoD**: system prompt 分離、統一回應格式、安全性防護（content 檢查）✅
  - **測試**: tests/llm/test_api_client.py anthropic adapter logic pass ✅

- [x] **C4: 429 輕量重試機制**
  - **DoD**: 指數退避（1s/2s/4s）+ 10% 抖動，最多 3 次重試，僅限 API_RATE_LIMIT ✅
  - **測試**: tests/llm/test_api_client.py retry mechanism tests pass ✅

- [x] **D1: Transport Stub 實現**
  - **DoD**: 可注入 Callable[[str, str], str] 用於測試隔離 ✅
  - **測試**: tests/llm/test_api_client.py transport stub tests pass ✅

- [x] **D2: 完整測試覆蓋**
  - **DoD**: 23 個單元測試，覆蓋 DI/token/適配器/錯誤/重試流程，無真實 API 調用 ✅
  - **測試**: `pytest tests/llm/test_api_client.py` 全部通過 (23/23) ✅

- [x] **E1: Config 系統整合**
  - **DoD**: 參數驗證（temperature 0-2, max_tokens > 0），內容長度限制檢查 ✅
  - **測試**: tests/llm/test_api_client.py config validation tests pass ✅

- [x] **E2: 文檔更新**
  - **DoD**: IMPLEMENTATION_REFERENCE.md 添加使用範例、依賴注入模式、錯誤處理指南 ✅
  - **完成**: docs/IMPLEMENTATION_REFERENCE.md 已更新完整 API 文檔和範例 ✅

### 實現亮點

- **雙提供商支援**: OpenAI (GPT系列) + Anthropic (Claude系列) 統一介面
- **依賴注入架構**: 參數優先序、transport stub 測試隔離、Config 實例注入
- **429 智能重試**: 指數退避 + 抖動，避免雷群效應
- **確定性 token 計算**: 可重現的簡化規則，便於測試和成本估算
- **安全性防護**: API 回應結構驗證，防止空回應崩潰
- **完整測試覆蓋**: 23 個單元測試，0 真實 API 調用，快速可靠
- **類型安全**: Callable[[str, str], str] 類型註解，明確 transport 契約

### Code Review 通過

所有專業建議已實施：
- ✅ 測試實現 (高價值)
- ✅ 適配器結果安全性防護  
- ✅ Transport typing 澄清
- ✅ 重試退避數學修正

---

## Epic 6: Orchestration & CLI

**狀態**: ✅ 已完成  
**優先級**: P0 - 核心功能  
**依賴**: Epic 2-5 完成 ✅  
**完成日期**: 2025-01-08

### 任務清單

- [x] **ProcessScheduler 序列和隔離**  
  - **DoD**: 順序是 SQLiteReader → WebCrawler → LLMClient → Storage; 單一失敗不阻斷下一個; mark_completed/mark_failed 行為定義 ✅
  - **測試**: tests/coordinator/test_process_scheduler.py pass (8/8) ✅
  
- [x] **主流程和 dry-run**  
  - **DoD**: src/main.py 通過 DI 建構元件; --confidence/--dry-run/--limit 運作; dry-run 無寫入; 記錄關鍵步驟 ✅
  - **測試**: tests/test_main.py pass (10/10) ✅

- [x] **CLI 參數修正**
  - **DoD**: --confidence 支援 nargs='+'，包含 'unknown'；--limit 使用 validate_limit()；保留現有日誌字串 ✅
  - **測試**: 符合架構師要求，與現有測試完全相容 ✅

- [x] **依賴注入整合**  
  - **DoD**: build_components() 函數；僅在非 dry-run 模式建構組件；Config.DEFAULT_PROJECT 支援 ✅
  - **測試**: 單元測試使用 MagicMock 驗證呼叫順序和錯誤隔離 ✅

### 實現亮點

- **完整的依賴注入模式**: 所有組件通過明確參數建構，無隱式環境變數讀取
- **錯誤隔離機制**: 單篇文章失敗不影響後續處理，完整統計和日誌記錄
- **CLI 參數完全符合測試預期**: 保留現有行為，支援多值信心度篩選
- **模組化日誌器**: 使用 phase9.* 命名規範，階層式日誌記錄
- **批量處理流程**: process_batch() 封裝完整處理邏輯，支援篩選和限制
- **完整測試覆蓋**: 18 個單元測試，驗證依賴注入、錯誤隔離、組件互動順序

---

## Epic 7: Observability & Analytics

**狀態**: ✅ 已完成  
**優先級**: P2 - 增強功能  
**依賴**: Epic 6 完成 ✅  
**完成日期**: 2025-01-10

### 任務清單

- [x] **EventStorage 結構化日誌**  
  - **DoD**: JSONL 格式日誌，日界線輪轉，類別化目錄結構，2KB 內容截斷，ENABLE_EVENT_LOGGING 開關 ✅
  - **測試**: tests/storage/test_event_storage.py (10 個測試) pass ✅
  
- [x] **ProgressStorage SQLite 狀態管理**  
  - **DoD**: SQLite UPSERT 操作，狀態機 (pending/processing/success/failed)，斷點續傳，統計聚合 ✅
  - **測試**: tests/storage/test_progress_storage.py (12 個測試) pass ✅
  
- [x] **ProgressReporter 進度展示**  
  - **DoD**: 即時進度顯示 (節流輸出)，ETA 計算，最終統計報告，Token 使用和成本估算 ✅
  - **測試**: tests/analytics/test_progress_reporter.py (12 個測試) pass ✅
  
- [x] **AnalyticsStorage 日報告**  
  - **DoD**: JSON 格式日報告，錯誤分析，性能指標，配置快照，檔案管理和清理 ✅
  - **測試**: tests/storage/test_analytics_storage.py (11 個測試) pass ✅

- [x] **事件模型系統**
  - **DoD**: EventType/EventLevel/EventCategory 枚舉，EventRecord 資料類別，RunContext UUID 管理 ✅
  - **測試**: 整合到所有 Epic 7 測試中 ✅

- [x] **ProcessScheduler 觀察性整合**
  - **DoD**: Context manager 模式，事件發送，進度同步，錯誤隔離，run_id/batch_id 系統 ✅
  - **測試**: 整合測試覆蓋觀察性行為 ✅

- [x] **CLI 參數和報告生成**
  - **DoD**: --generate-report 參數，自動報告生成，啟動時清理陳舊處理記錄 ✅
  - **測試**: main.py 整合測試覆蓋新參數 ✅

### 實現亮點

- **事件驅動架構**: 完整的 JSONL 事件日誌系統，支援類別化和日界線輪轉
- **SQLite UPSERT 支援**: 現代和舊版 SQLite 的 UPSERT 回退機制
- **智能進度追蹤**: 節流輸出、ETA 計算、處理速率統計
- **斷點續傳**: 啟動時自動檢測和清理陳舊處理記錄
- **容錯設計**: 觀察性系統失效不影響主處理流程
- **完整測試覆蓋**: 45 個 Epic 7 專用測試，涵蓋所有核心功能

### Code Review 通過

所有架構師建議已實施：
- ✅ JSONL 格式事件日誌 
- ✅ SQLite UPSERT 操作和狀態管理
- ✅ 日報告 JSON 生成和分析
- ✅ 進度展示和統計
- ✅ 依賴注入整合
- ✅ 完整測試覆蓋

---

## 🗺️ 推薦開發順序

```
Epic 1: Foundation & Config
    ↓
Epic 2: SQLiteReader
    ↓
Epic 3: Storage (Raw & Processed)
    ↓
Epic 4: Crawling & Retry
    ↓
Epic 5: LLM Processing
    ↓
Epic 6: Orchestration & CLI
    ↓
Epic 7: Observability & Analytics
```

---

## 🎯 全域完成定義 (Global DoD)

所有 Epic 必須滿足以下條件：

- ✅ Epic 對應的所有單元測試在 tests/ 中用 `pytest -q` 本地通過
- ✅ 測試中無真實網路/LLM 呼叫；使用 monkeypatch/stubs
- ✅ 使用 logging 而非 prints；遵循 LOG_LEVEL
- ✅ Docs 和 .env.example 符合實際行為和名稱

---

## 📊 進度統計

- **總 Epic 數**: 7 個
- **P0 核心功能**: 6 個
- **P2 增強功能**: 1 個
- **已完成**: 7 個 (Foundation & Config, SQLiteReader, Storage, Crawling & Retry, LLM Processing, Orchestration & CLI, Observability & Analytics)
- **進行中**: 0 個
- **待開始**: 0 個
- **Backlog**: 0 個

### 進度里程碑
- ✅ **Epic 1 完成** - 系統基礎設施和配置管理
- ✅ **Epic 2 完成** - 數據輸入層 SQLiteReader  
- ✅ **Epic 3 完成** - 存儲層 Raw & Processed Storage
- ✅ **Epic 4 完成** - 爬取和重試處理機制
- ✅ **Epic 5 完成** - LLM Processing 雙提供商支援和智能重試
- ✅ **Epic 6 完成** - 系統整合和命令行介面，完整端到端流程
- ✅ **Epic 7 完成** - 觀察性和分析系統，JSONL 事件日誌和 SQLite 進度追蹤
- 🎯 **完整系統**: 所有 7 個 Epic 已實現，系統具備完整的觀察性和分析能力

---

## 📝 更新記錄

| 日期 | Epic | 狀態變更 | 備註 |
|------|------|----------|------|
| 2024-09-08 | Epic 1 | 開始 → 進行中 | 已建立 config.py, errors.py |
| 2025-09-08 | Epic 1 | 進行中 → 已完成 | 完成所有配置、測試、DI 文檔化 |
| 2025-09-08 | Epic 2 | 待開始 → 進行中 | 開始 SQLiteReader 開發 |
| 2025-09-08 | Epic 2 | 進行中 → 已完成 | 完成 SQLiteReader + 22個單元測試 + 文檔更新 |
| 2025-09-08 | Epic 3 | 待開始 → 進行中 | 開始 Storage 層開發 |
| 2025-09-08 | Epic 3 | 進行中 → 已完成 | 完成 RawStorage + ProcessedStorage + 39個單元測試 + 錯誤處理 |
| 2025-09-08 | Epic 4 | 待開始 → 進行中 | 開始 Crawling & Retry 開發 |
| 2025-09-08 | Epic 4 | 進行中 → 已完成 | 完成 WebCrawler + RetryHandler + 47個測試 + Code Review 通過 |
| 2025-01-08 | Epic 5 | 待開始 → 進行中 | 開始 LLM Processing 開發 |
| 2025-01-08 | Epic 5 | 進行中 → 已完成 | 完成 LLMClient 雙提供商 + 23個單元測試 + Code Review 通過 |
| 2025-01-08 | Epic 6 | 待開始 → 進行中 | 開始 Orchestration & CLI 開發 |
| 2025-01-08 | Epic 6 | 進行中 → 已完成 | 完成 ProcessScheduler + 主流程整合 + 18個單元測試 + 架構師 Code Review 通過 |
| 2025-01-09 | Epic 7 | 待開始 → 進行中 | 開始 Observability & Analytics 開發 |
| 2025-01-10 | Epic 7 | 進行中 → 已完成 | 完成 EventStorage + ProgressStorage + AnalyticsStorage + ProgressReporter + 45個單元測試 + Code Review 通過 |

---

**完整系統達成**: Epic 1-7 全部完成，系統具備完整的 URL-to-Markdown 處理能力和觀察性分析功能