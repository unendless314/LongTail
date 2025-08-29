## TODO


## BLOCKED
- [ ] 20250825-模块化重构建议-中期目标 — [STORY]模块化重构建议-中期目标 (owner: ai:claude) [due: 2024-09-30] [blocked: Backlog; review: 2026-08-28]
- [ ] 20250825-測試框架標準化建議 — [DOC]測試框架標準化建議 (owner: ai:claude) [due: 2024-09-20] [blocked: Backlog; review: 2026-08-28]
- [ ] 20250825-epic-phase1-數據驅動策略優化 — [EPIC]Phase1-數據驅動策略優化 (owner: ai:claude) [due: 2024-09-30] [blocked: Backlog; review: 2026-08-28]
- [ ] 20250825-epic-phase2-生產級部署優化 — [EPIC]Phase2-生產級部署優化 (owner: ai:claude) [due: 2024-11-30] [blocked: Backlog; review: 2026-08-28]
- [ ] 20250825-epic-phase3-智能混合系統 — [EPIC]Phase3-智能混合系統 (owner: ai:claude) [due: 2025-02-28] [blocked: Backlog; review: 2026-08-28]
- [ ] 20250825-story-策略a-b測試自動化 — [STORY]策略A/B測試自動化 (owner: ai:claude) [due: 2024-09-25] [blocked: Backlog; review: 2026-08-28]

## DONE
- [x] 20250827-task-回歸驗證與腳本相容性 — [TASK]回歸驗證：現有測試與scripts/cli行為不變 (owner: ai:claude) [due: 2024-09-28] [completed: 2025-08-27] (testing: All tests passed - fetcher (13/13), storage (15/15), analysis (8/8), CLI tools working, web module imports successfully, backward compatibility validated)
- [x] 20250827-task-清理舊引用與import路徑 — [TASK]清理無用代碼並確保導入路徑相容 (owner: ai:claude) [due: 2024-09-26] [completed: 2025-08-27] (code: Cleaned unused imports from main.py (feedparser, BeautifulSoup, re, datetime), validated all module import paths, syntax check passed)
- [x] 20250827-task-文檔更新-架構與開發指南 — [TASK]更新SYSTEM_OVERVIEW與README模組化章節 (owner: ai:claude) [due: 2024-09-26] [completed: 2025-08-27] (docs: Updated SYSTEM_OVERVIEW.md and README.md for modular architecture v3.0, updated DEV_COMMANDS.md testing guide)
- [x] 20250827-task-單元測試storage — [TASK]添加storage單測（DRY_RUN/去重/潛在項目寫入） (owner: ai:claude) [due: 2024-09-24] [completed: 2025-08-27]
- [x] 20250827-task-單元測試fetcher — [TASK]添加fetcher單測（整合路徑/304/錯誤詳情） (owner: ai:claude) [due: 2024-09-24] [completed: 2025-08-27]
- [x] 20250827-task-瘦身main為管線協調層 — [TASK]main.py瘦身：移除直接DB操作與存儲細節 (owner: ai:claude) [due: 2024-09-22] [completed: 2025-08-27]
- [x] 20250827-task-移動update-source-check-time至storage層 — [TASK]移動update_source_check_time到storage層並提供API (owner: ai:claude) [due: 2024-09-20] [completed: 2025-08-27]
- [x] 20250827-task-抽離storage模組-文章保存與潛在項目持久化 — [TASK]抽離storage模組：文章保存/去重整合/潛在項目寫入 (owner: ai:claude) [due: 2024-09-20] [completed: 2025-08-27]
- [x] 20250827-task-main遷移到fetcher接口-保留兼容包裝 — [TASK]main遷移至fetcher接口並保留兼容包裝方法 (owner: ai:claude) [due: 2024-09-18] [completed: 2025-08-27]
- [x] 20250827-task-抽離fetcher模組-整合etag與重試 — [TASK]抽離fetcher模組：整合ETag與重試並統一返回語義 (owner: ai:claude) [due: 2024-09-15] [completed: 2025-08-27]
- [x] 20250826-task-補充類型註解 — [TASK]補充類型註解 (owner: ai:claude) [due: 2024-09-25] [completed: 2025-08-27] (code: 已為main.py、health_utils.py、analysis.py等核心模組的公開方法添加完整類型註解，包含返回類型和參數類型定義，提升代碼可讀性和IDE支援)
- [x] 20250826-task-環境變量標準化 — [TASK]環境變量標準化 (owner: ai:claude) [due: 2024-09-20] [completed: 2025-08-27] (code: 已完成RSS_TIMEOUT、MAX_ARTICLES_PER_SOURCE、SLEEP_BETWEEN_SOURCES、USER_AGENT等參數的環境變數支援，包含重試機制參數標準化)
- [x] 20250827-task-外移大型常量列表 — [TASK]外移大型常量列表 (owner: ai:claude) [due: 2024-09-15] [completed: 2025-08-27] (code: 將PROJECT_NAME_PATTERNS和EXCLUDED_WORDS移至strategies/外部文件，支援JSON和TXT格式配置，添加載入函數和錯誤處理，通過全部測試驗證)
- [x] 20250827-task-統一db連線邏輯 — [TASK]統一db連線邏輯 (owner: ai:claude) [due: 2024-08-30] [completed: 2025-08-27] (code: 創建db.py統一數據庫連線管理，支援上下文管理器和直接連線，更新所有模組使用統一API，通過全部測試驗證)
- [x] 20250827-task-修復html重複清洗 — [TASK]修復html重複清洗 (owner: ai:claude) [due: 2024-08-30] [completed: 2025-08-27] (code: 修復save_article中clean_html_content重複調用，HTML清理只執行一次並複用結果，提升處理效率)
- [x] 20250827-task-合併fetch-feed邏輯 — [TASK]合併fetch-feed邏輯 (owner: ai:claude) [due: 2024-09-02] [completed: 2025-08-27] (code: 統一fetch_feed和fetch_feed_with_error_info為單一方法，支援include_error_details參數，消除重複代碼並維持向後相容)
- [x] 20250827-task-抽出analysis模組 — [TASK]抽出analysis模組 (owner: ai:claude) [due: 2024-09-10] [completed: 2025-08-27] (code: 將關鍵字檢測、負面詞檢查、項目名提取邏輯移至analysis.py，降低main.py耦合度，支援模組級正則緩存優化)
- [x] 20250827-task-創建html-utils模組 — [TASK]創建html-utils模組 (owner: ai:claude) [due: 2024-09-10] [completed: 2025-08-27] (code: 創建html_utils.py統一HTML清洗邏輯，main.py委派調用維持API相容性，集中化HTML處理功能)
- [x] 20250825-story-csv評估框架建立 — [STORY]CSV評估框架建立 (owner: ai:claude) [due: 2024-09-15] [completed: 2025-08-26] (system: 完整CSV評估框架已建立，包含基準數據集導出、分層抽樣、自動化報告生成，當前運行正常)
- [x] 20250826-task-添加錯誤詳情記錄到日誌 — [TASK]添加錯誤詳情記錄到fetch_logs表 (owner: ai:claude) [due: 2024-09-20] [completed: 2025-08-26] (code: 新增error_details欄位到fetch_logs表，支持智能錯誤分類，通過6個測試驗證)
- [x] 20250826-task-改善非etag路徑錯誤捕獲 — [TASK]改善非ETag路徑的錯誤分類捕獲 (owner: ai:claude) [due: 2024-09-15] [completed: 2025-08-26] (code: 修復非ETag路徑錯誤詳情捕獲，添加retry_rss_fetch_with_error_details函數，通過4個測試驗證)
- [x] 20250826-task-統一prune腳本使用智能分類 — [TASK]統一prune腳本使用智能分類策略 (owner: ai:claude) [due: 2024-09-12] [completed: 2025-08-26] (code: 重寫prune腳本使用health_utils智能分類，支持永久/臨時錯誤差異化處理，添加dry-run模式)
- [x] 20250826-task-修復健康面板ui錯誤過濾遺漏 — [TASK]修復UI過濾遺漏：健康面板顯示所有錯誤類型 (owner: ai:claude) [due: 2024-09-10] [completed: 2025-08-26] (code: 修復web.py和健康面板模板，顯示所有錯誤類型(perm/temp/auth)，添加差異化顏色和圖標)
- [x] 20250826-task-修復智能錯誤分類禁用邏輯bug — [TASK]修復禁用邏輯錯誤：永久錯誤計數條件修正 (owner: ai:claude) [due: 2024-09-09] [completed: 2025-08-26] (code: 修復health_utils禁用邏輯bug，永久錯誤計數條件從>0改為>=閾值，包含3個測試用例驗證修復)
- [x] 20250826-task-智能錯誤分類系統實施 — [TASK]實施智能錯誤分類系統：區分臨時性與永久性錯誤 (owner: ai:claude) [due: 2024-09-08] [completed: 2025-08-26] (code: 實施4類錯誤分類(perm/temp/auth/generic)，永久錯誤3天2次快速禁用，臨時錯誤14天5次觀察，包含12個測試用例全通過)
- [x] 20250826-task-etag真實帶寬計算優化 — [TASK]ETag真實帶寬計算優化 (owner: ai:claude) [due: 2024-09-07] [completed: 2025-08-26] (code: 使用Content-Length標頭計算真實帶寬節省，替代固定50KB估算值)
- [x] 20250826-task-改善測試ux-添加明確成功失敗摘要 — [TASK]改善測試UX：添加明確成功失敗摘要 (owner: ai:claude) [due: 2024-09-06] [completed: 2025-08-26] (code: 測試結果顯示詳細統計數據，失敗時提供具體錯誤信息)
- [x] 20250826-task-實施log-level環境變量支持 — [TASK]實施LOG_LEVEL環境變量支持 (owner: ai:claude) [due: 2024-09-05] [completed: 2025-08-26] (code: LOG_LEVEL支持環境變量，可通過export LOG_LEVEL=DEBUG動態調整)
- [x] 20250825-task-實現精準度召回率指標 — [TASK]實現精準度召回率指標 (owner: ai:claude) [due: 2024-09-12] [completed: 2025-08-26] (code: 完整的精準度召回率計算框架，包含測試驗證)
- [x] 20250825-task-建立基準數據集 — [TASK]建立基準數據集 (owner: ai:claude) [due: 2024-09-10] [completed: 2025-08-26] (data: 632個檢測結果的基準數據集，45個分層標注樣本)
