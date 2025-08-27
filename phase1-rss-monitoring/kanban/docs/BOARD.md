## TODO
- [ ] 20250826-task-補充類型註解 — [TASK]補充類型註解 (owner: ai:claude) [due: 2024-09-25]
- [ ] 20250826-task-環境變量標準化 — [TASK]環境變量標準化 (owner: ai:claude) [due: 2024-09-20]
- [ ] 20250826-epic-主要文件模組化重構-將main-py拆分為fetcher-analysis-storage — [EPIC]主要文件模組化重構：將main.py拆分為fetcher/analysis/storage等模組 (owner: ai:claude) [due: 2024-12-31]
- [ ] 20250825-story-策略a-b測試自動化 — [STORY]策略A/B測試自動化 (owner: ai:claude) [due: 2024-09-25]
- [ ] 20250825-epic-phase3-智能混合系統 — [EPIC]Phase3-智能混合系統 (owner: ai:claude) [due: 2025-02-28]
- [ ] 20250825-epic-phase2-生產級部署優化 — [EPIC]Phase2-生產級部署優化 (owner: ai:claude) [due: 2024-11-30]
- [ ] 20250825-epic-phase1-數據驅動策略優化 — [EPIC]Phase1-數據驅動策略優化 (owner: ai:claude) [due: 2024-09-30]
- [ ] 20250825-測試框架標準化建議 — [DOC]測試框架標準化建議 (owner: ai:claude) [due: 2024-09-20]
- [ ] 20250825-模块化重构建议-中期目标 — [STORY]模块化重构建议-中期目标 (owner: ai:claude) [due: 2024-09-30]


## BLOCKED

## DONE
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
- [x] 20250825-task-建立基準數據集和評估指標系統 — [TASK]建立基準數據集和評估指標系統 (owner: ai:claude) [due: 2024-09-12] [completed: 2025-08-26] (system: 完整評估框架含precision/recall/F1計算，CSV導出，自動化報告，10個測試全通過)
- [x] 20250826-task-代碼清理-移除未使用import-修復backup-sh-移動臨時文件 — [TASK]代碼清理：移除未使用import，修復backup.sh，移動臨時文件 (owner: ai:claude) [due: 2024-09-12] [completed: 2025-08-26] (code: 移除5個未使用導入語句，確認backup.sh正常，移動臨時文件到temp/目錄)
- [x] 20250826-task-整理測試腳本-移動實驗性腳本到scripts目錄-更新文檔說明 — [TASK]整理測試腳本：移動實驗性腳本到scripts目錄，更新文檔說明 (owner: ai:claude) [due: 2024-09-10] [completed: 2025-08-26] (code: 移動test_*.py到scripts/tests/，修復導入路徑，更新所有文檔引用)
- [x] 20250826-task-修復dry-run模式在去重路徑中仍寫入數據庫的問題 — [TASK]修復DRY_RUN模式在去重路徑中仍寫入數據庫的問題 (owner: ai:claude) [due: 2024-09-05] [completed: 2025-08-26] (code: 在dedup_utils.py和main.py中添加DRY_RUN檢查，防止數據庫寫入)
- [x] 20250826-task-添加數據庫遷移腳本到setup-py確保新功能正常運作 — [TASK]添加數據庫遷移腳本到setup.py確保新功能正常運作 (owner: ai:claude) [due: 2024-09-05] [completed: 2025-08-26]
- [x] 20250826-task-修復ticker類型項目名提取被排除詞阻擋問題 — [TASK]修復ticker類型項目名提取被排除詞阻擋問題 (owner: ai:claude) [due: 2024-09-03] [completed: 2025-08-26]
- [x] 20250825-优化项目名提取 — [TASK]优化项目名提取算法准确性 (owner: ai:claude) [due: 2024-09-20] [completed: 2025-08-26]
- [x] 20250825-添加内容去重机制 — [TASK]添加内容去重机制（GUID/hash） (owner: ai:claude) [due: 2024-09-15]   [completed: 2025-08-26] (commit:content-deduplication-mechanism)
- [x] 20250825-实现etag条件抓取优化 — [TASK]实现ETag条件抓取优化 (owner: ai:claude) [due: 2024-09-15] [completed: 2025-08-26] (commit:etag-conditional-fetching)
- [x] 20250825-实现重试机制 — [TASK]实现网络请求重试和backoff机制 (owner: ai:claude) [due: 2024-09-15] [completed: 2025-08-26] (commit:retry-mechanism-implementation)
- [x] 20250825-flask生产环境配置 — [TASK]添加安全头、关闭debug模式等生产环境配置 (owner: ai:claude) [due: 2024-09-10] [completed: 2025-08-26] (commit:security-config-prod)
- [x] 20250824-测试中文字符支持-3 — [TASK]测试中文字符支持 (owner: ai:auditor) [due: 2025-08-30] [completed: 2025-08-26] (commit:xyz123)
- [x] 20250824-mac-mini部署配置 — [TASK]Mac mini部署配置 (owner: ai:claude) [due: 2024-09-01] [completed: 2025-08-26] (commit:xyz123)
- [x] 20250825-task-web模板xss安全檢查 — [TASK]Web模板XSS安全檢查 (owner: ai:claude) [due: 2024-09-12] [completed: 2025-08-25] (security: 修復templates/中的XSS漏洞，使用|e轉義和data屬性替代直接JS嵌入，影響projects.html和project_detail.html)
- [x] 20250825-task-改進subprocess調用安全性 — [TASK]改進subprocess調用安全性 (owner: ai:claude) [due: 2024-09-10] [completed: 2025-08-25] (code: 將switch_strategy.py中的os.system替換為subprocess.run，添加錯誤處理、超時和安全性改進)
- [x] 20250825-task-修復sqlite外鍵檢查 — [TASK]修復SQLite外鍵檢查 (owner: ai:claude) [due: 2024-09-08] [completed: 2025-08-25] (code: 在所有SQLite連線中添加 PRAGMA foreign_keys = ON，修改main.py, setup.py, web.py)
- [x] 20250825-task-補充node-js版本要求 — [TASK]補充Node.js版本要求 (owner: ai:claude) [due: 2024-09-05] [completed: 2025-08-25] (docs: 添加Node.js 18+和Python 3.8+版本要求到DEV_COMMANDS.md)
- [x] 20250825-CSV配置系统实现 — 实现CSV策略配置系统，支持多策略切换 (owner: ai:claude) [due: 2024-09-15] [completed: 2025-08-25] (strategies/ 目录建立，switch_strategy.py 工具完成)
- [x] 20250825-添加数据库索引优化 — 为 detected_at 字段添加索引提升排序性能 (owner: ai:claude) [due: 2024-09-10] [completed: 2025-08-25] (已完成: 添加 idx_projects_detected_at 和 idx_articles_source_id 索引，提升查询性能)
- [x] 20250825-修复外部链接安全性 — 添加 rel="noopener noreferrer" 到所有外部链接 (owner: ai:claude) [due: 2024-09-05] [completed: 2025-08-25] (已完成: 修复所有模板中的 target='_blank' 安全问题，添加 rel='noopener noreferrer')
- [x] 20250824-创建flask查看界面 — 创建Flask查看界面 (owner: ai:claude) [due: 2024-08-31] [completed: 2025-08-25] (web.py + 5 HTML templates completed - Flask interface ready with stats, projects, sources pages)
- [x] 20250824-开发rss抓取核心功能 — 开发RSS抓取核心功能 (owner: ai:claude) [due: 2024-08-29] [completed: 2025-08-25] (main.py + config.py completed - RSS fetching works, detected 191 potential projects)
- [x] 20250824-创建sqlite数据库设计 — 创建SQLite数据库设计 (owner: ai:claude) [due: 2024-08-27] [completed: 2025-08-25] (setup.py created and tested - 611 RSS sources imported)
- [x] 20250824-测试中文字符支持-2 — 测试中文字符支持 (owner: ai:auditor) [due: 2025-08-30] [completed: 2025-08-24] (commit:abc123)
- [x] 20250824-测试中文字符支持 — 测试中文字符支持 (owner: ai:claude) [due: 2025-08-30] [completed: 2025-08-24] (commit:test123)
- [x] 20250824-分析raw-opml档案结构 — 分析RAW.opml档案结构 (owner: ai:claude) [due: 2024-08-26] [completed: 2025-08-24] (完成kanban系统调试)
- [x] 20250824-test-task-completion — Test task completion (owner: ai:claude) [due: 2024-08-25] [completed: 2025-08-24] (英文任务测试)
