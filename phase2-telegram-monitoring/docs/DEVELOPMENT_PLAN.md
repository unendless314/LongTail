# Phase 2 - Telegram 頻道監控系統開發計劃

## 專案概述

**目標**：建立本地執行的 Telegram 頻道監控系統，自動抓取職缺訊息並提供 Web UI 查詢

**技術棧**：Python 3.10+ / Telethon / SQLite / Flask

**預估工時**：8-10 天（MVP 完成）

---

## 開發階段規劃

### Phase 2.1：環境設定與基礎框架（2 天）

**目標**：建立專案結構、資料庫初始化、Telegram API 連接測試

#### Task 2.1.1：專案初始化 ✅ **優先級：P0**
- [ ] 建立目錄結構（lib/, scripts/, templates/, tests/, data/, logs/）
- [ ] 建立 `.gitignore`（排除 .env, *.session, data/, logs/）
- [ ] 建立 `requirements.txt`
- [ ] 建立 `.env.example` 模板
- [ ] 初始化 git repository

**驗收標準**：
- 目錄結構符合 TECH_SPEC.md 定義
- `pip install -r requirements.txt` 無錯誤
- `.env.example` 包含所有必要欄位

**預估工時**：0.5 天

---

#### Task 2.1.2：資料庫設計與初始化 ✅ **優先級：P0**
- [ ] 建立 `scripts/schema.sql`（完整 schema 定義）
- [ ] 建立 `scripts/init_db.py`（執行 schema.sql 初始化資料庫）
- [ ] 建立 `lib/db.py`（資料庫操作封裝）
  - [ ] `init_database()` - 初始化資料庫
  - [ ] `insert_message()` - 插入訊息（處理 UNIQUE 衝突）
  - [ ] `insert_message_with_retry()` - 帶重試的插入（處理資料庫鎖定）
  - [ ] `query_messages()` - 查詢訊息（支援日期範圍、頻道、關鍵字篩選）
  - [ ] `get_all_channels()` - 取得所有頻道列表

**錯誤處理**：
- `sqlite3.OperationalError: database is locked` - 自動重試 3 次（指數退避）
- `sqlite3.IntegrityError` (UNIQUE 衝突) - 跳過並記錄為 DEBUG（預期行為）

**驗收標準**：
- 執行 `python scripts/init_db.py` 產生 `data/telegram.db`
- 資料庫包含 messages 表和所有索引
- `lib/db.py` 通過基礎單元測試（Task 2.2.3）
- 資料庫鎖定重試機制運作正常

**預估工時**：1 天

---

#### Task 2.1.3：配置管理模組 ✅ **優先級：P0**
- [ ] 建立 `config.yaml`（頻道列表和設定）
- [ ] 建立 `lib/config.py`
  - [ ] `load_config(config_path: Optional[str] = None)` - 載入配置
  - [ ] 支援 per-channel limit 覆寫
  - [ ] 驗證必要欄位（API_ID, API_HASH, PHONE）

**驗收標準**：
- `load_config()` 返回正確格式的 dict
- 支援 per-channel limit（有設定用自訂值，無設定用 default_fetch_limit）
- 缺少必要環境變數時拋出清晰錯誤

**預估工時**：0.5 天

---

### Phase 2.2：Telegram 訊息抓取功能（3 天）

**目標**：實作 Telegram API 連接、訊息抓取、URL 提取

#### Task 2.2.1：Telegram 認證與連接 ✅ **優先級：P0**
- [ ] 建立 `lib/fetcher.py`
- [ ] 實作 `init_client()` - 初始化 Telethon client
- [ ] 實作首次認證流程（手機驗證碼輸入）
- [ ] Session 檔案持久化測試

**驗收標準**：
- 執行後產生 `*.session` 檔案
- 再次執行時自動載入 session（無需重新驗證）
- 錯誤處理：網路異常、無效手機號碼

**預估工時**：0.5 天

---

#### Task 2.2.2：訊息抓取核心邏輯 ✅ **優先級：P0**
- [ ] 實作 `fetch_channel_messages(channel_config: dict)` - 單頻道抓取
  - [ ] 從 `channel_config['limit']` 讀取抓取數量
  - [ ] 從 `channel_config['username']` 讀取頻道名稱
  - [ ] 提取：message_id, date, text, views
  - [ ] 調用 `extract_urls()` 提取 URL
- [ ] 實作 URL 提取函數
  - [ ] `extract_urls_from_text(text: str | None) -> list[str]` - 正則提取
  - [ ] `extract_urls(message) -> list[str]` - 處理 Telethon entities + 文字
- [ ] 錯誤處理
  - [ ] FloodWaitError - 自動休眠
  - [ ] ChannelPrivateError - 跳過並記錄
  - [ ] 其他異常 - 記錄並繼續

**驗收標準**：
- 能從單一頻道抓取指定數量訊息
- URL 提取正確（entities + regex）
- 遇到 rate limit 自動等待後繼續

**預估工時**：1.5 天

---

#### Task 2.2.3：單元測試（資料庫與 URL 提取） 📋 **優先級：P1**
- [ ] 建立 `tests/test_db.py`
  - [ ] `test_insert_message()` - 基本插入
  - [ ] `test_unique_constraint()` - 去重測試
  - [ ] `test_query_by_date_range()` - 日期範圍查詢
- [ ] 建立 `tests/test_fetcher.py`
  - [ ] `test_extract_urls_basic()` - 基本 URL 提取
  - [ ] `test_extract_urls_empty()` - 無 URL 處理
  - [ ] `test_extract_urls_none()` - None 輸入處理
  - [ ] `test_extract_urls_duplicate()` - URL 去重
- [ ] 建立 `tests/test_config.py`
  - [ ] `test_load_config_valid()` - 正常配置載入
  - [ ] `test_load_config_missing_file()` - 缺少檔案處理
- [ ] 建立測試 fixtures（`tests/fixtures/valid_config.yaml`, `sample_messages.json`）

**驗收標準**：
- 所有測試通過：`pytest tests/ -v`
- 測試覆蓋率 ≥ 30%（核心功能）

**預估工時**：1 天

---

#### Task 2.2.4：主程式整合（main.py） ✅ **優先級：P0**
- [ ] 建立 `main.py`
  - [ ] 載入配置
  - [ ] 初始化資料庫連接
  - [ ] 初始化 Telegram client
  - [ ] 迭代所有頻道，調用 `fetch_channel_messages(channel_config)`
  - [ ] 將訊息插入資料庫（使用 `db.insert_message_with_retry()`）⚠️ 使用帶重試的版本
  - [ ] 記錄執行摘要（總抓取數、新增數、錯誤數）
- [ ] 建立 `lib/logging_config.py`（日誌配置）
  - [ ] Console handler（INFO level）
  - [ ] File handler（RotatingFileHandler, 10MB × 5）

**實作注意事項**：
- **必須使用 `insert_message_with_retry()`** 而非 `insert_message()`
- 這樣才能啟用資料庫鎖定重試機制（Task 2.1.2 實作的功能）
- `IntegrityError`（重複訊息）應記錄為 DEBUG level（預期行為）

**驗收標準**：
- 執行 `python main.py` 成功抓取訊息
- 訊息正確存入資料庫
- 日誌記錄完整（`logs/telegram_monitor.log`）
- 執行兩次，第二次正確跳過已存在訊息（去重生效）
- 資料庫鎖定時自動重試（可透過同時執行 main.py + web.py 測試）

**預估工時**：1 天（含整合測試）

---

### Phase 2.3：Web UI 開發（2-3 天）

**目標**：實作 Flask Web UI，提供訊息瀏覽、篩選、分頁功能

#### Task 2.3.1：Flask 基礎路由 ✅ **優先級：P0**
- [ ] 建立 `web.py`
  - [ ] Flask app 初始化
  - [ ] 路由 `/` - 訊息列表（預設最近 30 天，分頁 20 筆）
  - [ ] 路由 `/filter` - 篩選功能
    - [ ] 日期範圍篩選（7/30/90/all days）
    - [ ] 頻道篩選
    - [ ] 關鍵字搜尋（多關鍵字，逗號分隔，OR 邏輯）
- [ ] 傳遞 `channels` 列表給 template（從 config 提取 username）

**驗收標準**：
- `python web.py` 啟動成功（http://localhost:5000）
- `/` 顯示訊息列表
- `/filter` 正確處理所有篩選參數

**預估工時**：0.5 天

---

#### Task 2.3.2：HTML 模板開發 ✅ **優先級：P0**
- [ ] 建立 `templates/base.html`（基礎佈局）
- [ ] 建立 `templates/index.html`
  - [ ] 篩選表單（date range, channel dropdown, keyword input）
  - [ ] 訊息卡片（channel, date, text preview, URLs, views）
  - [ ] 分頁按鈕（prev/next）
- [ ] 簡單 CSS 樣式（可選：使用 Tailwind CDN 或 Bootstrap）

**驗收標準**：
- 訊息列表可讀性良好
- 篩選表單功能完整
- URLs 可點擊跳轉

**預估工時**：1 天

---

#### Task 2.3.3：分頁功能實作 📋 **優先級：P1**
- [ ] 實作分頁邏輯（每頁 20 筆）
- [ ] 顯示當前頁碼 / 總頁數
- [ ] 上一頁/下一頁按鈕

**驗收標準**：
- 分頁導航正常運作
- 超過 20 筆訊息時正確顯示多頁

**預估工時**：0.5 天

---

#### Task 2.3.4：Web UI 整合測試 📋 **優先級：P1**
- [ ] 手動測試所有篩選組合（channel + keyword + date range）
- [ ] 測試分頁在不同資料量下的行為（10/100/1000 筆）
- [ ] 測試 edge cases（無資料、特殊字元搜尋、過長文字）

**驗收標準**：
- 所有篩選組合正常運作
- 無 JavaScript 錯誤
- 無 template rendering 錯誤

**預估工時**：1 天

---

### Phase 2.4：優化、測試與文檔（1-2 天）

**目標**：效能優化、完整測試、補充文檔

#### Task 2.4.1：效能優化 📋 **優先級：P2**
- [ ] 資料庫查詢優化（EXPLAIN QUERY PLAN 分析）
- [ ] 確認索引生效（idx_messages_date, idx_messages_channel）
- [ ] 測試大資料量場景（10000+ 筆訊息）

**驗收標準**：
- 索引欄位查詢（date, channel）< 200ms（10000+ 筆）
- LIKE 關鍵字查詢 < 1 秒（10000+ 筆）
- EXPLAIN 顯示正確使用索引（WHERE date/channel 條件）

**效能說明**：
- `LIKE '%keyword%'` 無法使用索引（全表掃描），1 秒內完成已屬合理
- 如速度仍不滿意，Phase 2.6 可改用 SQLite FTS5 全文檢索

**預估工時**：0.5 天

---

#### Task 2.4.2：完整功能測試 ✅ **優先級：P0**
- [ ] 端到端測試
  - [ ] 首次執行（認證 → 抓取 → 存儲 → Web UI 顯示）
  - [ ] 二次執行（session 復用 → 增量抓取 → 去重生效）
- [ ] 錯誤場景測試
  - [ ] 無網路連接
  - [ ] 頻道不存在
  - [ ] API rate limit
  - [ ] 資料庫鎖定

**驗收標準**：
- 所有正常流程通過
- 錯誤處理得當（有清晰錯誤訊息，不崩潰）

**預估工時**：0.5 天

---

#### Task 2.4.3：維護腳本與文檔 📋 **優先級：P2**
- [ ] 建立 `scripts/cleanup_old_messages.py`（清理 90 天前訊息）
- [ ] 建立 `README.md`（使用說明）
  - [ ] 安裝步驟
  - [ ] 配置說明
  - [ ] 執行方式
  - [ ] 常見問題排除
- [ ] 建立 `docs/DEV_COMMANDS.md`（開發者常用指令）

**驗收標準**：
- 清理腳本正常運作
- README 足夠讓新使用者快速上手

**預估工時**：0.5 天

---

## 優先級說明

- **P0（阻塞）**：必須完成才能進行下一階段
- **P1（重要）**：影響核心功能，應盡快完成
- **P2（優化）**：改善體驗但非必要，可在 MVP 後補充

---

## 進度追蹤檢查點

### Checkpoint 1：Phase 2.1 完成（Day 2）
- ✅ 專案結構建立
- ✅ 資料庫初始化成功
- ✅ 配置載入正常

**驗收方式**：執行 `python scripts/init_db.py && python -c "from lib.config import load_config; print(load_config())"`

---

### Checkpoint 2：Phase 2.2 完成（Day 5）
- ✅ 可從真實頻道抓取訊息
- ✅ 訊息正確存入資料庫
- ✅ 單元測試通過（30%+ 覆蓋率）

**驗收方式**：
1. 執行 `python main.py`（應抓取訊息並記錄日誌）
2. 執行 `pytest tests/ --cov=lib --cov-report=term-missing`（測試通過）
3. 檢查 `data/telegram.db`（應包含訊息記錄）

---

### Checkpoint 3：Phase 2.3 完成（Day 8）
- ✅ Web UI 可正常瀏覽訊息
- ✅ 所有篩選功能運作正常
- ✅ 分頁功能正常

**驗收方式**：
1. 執行 `python web.py`
2. 瀏覽器開啟 http://localhost:5000
3. 測試所有篩選組合（channel, keyword, date range）

---

### Checkpoint 4：Phase 2.4 完成（Day 10）
- ✅ MVP 所有功能完成
- ✅ 效能符合目標（< 5 分鐘執行，< 1 秒查詢）
- ✅ 文檔完整

**驗收方式**：對照 TECH_SPEC.md 的 Success Criteria 逐項檢查

---

## 成功驗收標準（MVP）

根據 TECH_SPEC.md 定義：

1. ✅ Successfully authenticate with Telegram API and fetch messages from configured channels
2. ✅ SQLite database contains deduplicated messages with proper schema
3. ✅ Web UI displays messages with functional filtering (date range, channel, keyword search)
4. ✅ System runs stably without crashes on network errors or API rate limits
5. ✅ Complete execution cycle < 5 minutes for 10 channels
6. ✅ Per-channel fetch limits work correctly (individual limit overrides default)

---

## 風險與應對

### 風險 1：Telegram API 限流
- **機率**：中
- **影響**：抓取速度變慢
- **應對**：已實作 FloodWaitError 處理，自動等待後重試

### 風險 2：首次認證失敗
- **機率**：低
- **影響**：無法抓取訊息
- **應對**：詳細錯誤提示，README 提供 troubleshooting 步驟

### 風險 3：資料量過大導致查詢變慢
- **機率**：低（短期內）
- **影響**：Web UI 回應變慢
- **應對**：
  - 預設查詢範圍限制 30 天
  - 建立適當索引
  - 提供清理腳本（90 天以上資料）

---

## 開發順序建議

**Week 1（Day 1-5）**：
- Day 1-2: Phase 2.1（環境設定）
- Day 3-5: Phase 2.2（Telegram 抓取）

**Week 2（Day 6-10）**：
- Day 6-8: Phase 2.3（Web UI）
- Day 9-10: Phase 2.4（優化與測試）

---

## 後續擴展計劃（Phase 2.5+，非 MVP 範圍）

### Phase 2.5：LLM 自動評估（未排程）
- 批次處理訊息，調用 LLM API 評估 relevancy
- 填充 job_category, location, salary 欄位
- Web UI 啟用 LLM 篩選器

### Phase 2.6：進階搜尋（未排程）
- SQLite FTS5 全文檢索
- 薪資範圍篩選
- 匯出功能（CSV, Excel）

### Phase 2.7：通知功能（未排程）
- 高相關性職缺即時通知（Telegram Bot / Email）
- 自定義通知規則

---

## 附錄：開發環境設定

### 必要軟體
- Python 3.10+
- pip
- git

### 開發工具（建議）
- VS Code / PyCharm
- SQLite Browser（查看資料庫）
- Postman / curl（測試 API，可選）

### 環境變數設定
```bash
# 複製範例檔案
cp .env.example .env

# 編輯 .env，填入 Telegram API credentials
# 取得方式：https://my.telegram.org
TELEGRAM_API_ID=your_api_id
TELEGRAM_API_HASH=your_api_hash
TELEGRAM_PHONE=+886912345678
```

### 快速啟動
```bash
# 安裝依賴
pip install -r requirements.txt

# 初始化資料庫
python scripts/init_db.py

# 首次執行（需手機驗證）
python main.py

# 啟動 Web UI
python web.py
```

---

**文檔版本**：v1.0
**最後更新**：2025-10-02
**對應 TECH_SPEC**：Phase 2 MVP
