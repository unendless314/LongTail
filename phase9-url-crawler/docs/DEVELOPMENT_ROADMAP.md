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

**狀態**: ⏳ 待開始  
**優先級**: P0 - 核心功能  
**依賴**: Epic 1 完成

### 任務清單

- [ ] **重試分類**  
  - **DoD**: RetryHandler.should_retry() 符合 RetryPolicy (timeout/503 true; 404/403 false)
  - **測試**: tests/crawl/test_retry_handler.py should_retry cases pass
  
- [ ] **重試協調和退避**  
  - **DoD**: retry_crawl() 重試至最大次數; 遵循 retry_interval; sleep monkeypatched; 不可重試錯誤立即回傳/拋出
  - **測試**: tests/crawl/test_retry_handler.py pass
  
- [ ] **WebCrawler 選項和錯誤映射**  
  - **DoD**: 遵循 timeout/user_agent/javascript_enabled; 映射失敗到 ErrorType; 無真實網路 (monkeypatchable)
  - **測試**: tests/crawl/test_web_crawler.py pass

---

## Epic 5: LLM Processing

**狀態**: ⏳ 待開始  
**優先級**: P0 - 核心功能  
**依賴**: Epic 1 完成

### 任務清單

- [ ] **確定性 token 計算**  
  - **DoD**: LLMClient.get_token_usage() 遵循簡化、文檔化規則; 處理空和邊界情況
  - **測試**: tests/llm/test_api_client.py token tests pass
  
- [ ] **API 介面與 stub**  
  - **DoD**: call_API() 接受注入的 transport/stub; 回傳 LLMResult(status='success'|'failed', error); 映射錯誤到 ErrorType; 無外部呼叫
  - **測試**: tests/llm/test_api_client.py pass

---

## Epic 6: Orchestration & CLI

**狀態**: ⏳ 待開始  
**優先級**: P0 - 核心功能  
**依賴**: Epic 2-5 完成

### 任務清單

- [ ] **ProcessScheduler 序列和隔離**  
  - **DoD**: 順序是 SQLiteReader → WebCrawler → LLMClient → Storage; 單一失敗不阻斷下一個; mark_completed/mark_failed 行為定義
  - **測試**: tests/coordinator/test_process_scheduler.py pass
  
- [ ] **主流程和 dry-run**  
  - **DoD**: src/main.py 通過 DI 建構元件; --confidence/--dry-run/--limit 運作; dry-run 無寫入; 記錄關鍵步驟
  - **測試**: tests/test_main.py pass

---

## Epic 7: Observability & Analytics (Backlog)

**狀態**: 📋 Backlog  
**優先級**: P2 - 增強功能  
**依賴**: Epic 6 完成

### 任務清單

- [ ] **EventStorage 最小日誌**  
  - **DoD**: 結構化事件與類型; 檔案或 stdout handler; 文檔範例
  
- [ ] **ProgressStorage + ProgressReporter**  
  - **DoD**: 狀態更新 + 簡單進度輸出; 稍後接入 main
  
- [ ] **AnalyticsStorage 日報告**  
  - **DoD**: 格式和寫入合約; 整合延後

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
Epic 7: Observability (Backlog)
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
- **已完成**: 3 個 (Foundation & Config, SQLiteReader, Storage)
- **進行中**: 0 個
- **待開始**: 3 個
- **Backlog**: 1 個

### 進度里程碑
- ✅ **Epic 1 完成** - 系統基礎設施和配置管理
- ✅ **Epic 2 完成** - 數據輸入層 SQLiteReader
- ✅ **Epic 3 完成** - 存儲層 Raw & Processed Storage
- 🔄 **下階段重點**: Epic 4 (Crawling & Retry) 或 Epic 5 (LLM Processing)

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

---

**下次更新**: 當任何 Epic 狀態改變時更新此文檔