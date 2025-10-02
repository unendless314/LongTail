# Phase 2 - Telegram Channel Monitoring System

自動化 Telegram 頻道職缺監控系統，支援多頻道訂閱、訊息抓取、資料儲存與 Web UI 查詢。

## 快速開始

### 1. 安裝依賴

```bash
pip install -r requirements.txt
```

### 2. 配置 Telegram API

1. 前往 https://my.telegram.org 申請 API credentials
2. 複製 `.env.example` 為 `.env`
3. 填入你的 API credentials：

```bash
cp .env.example .env
# 編輯 .env 填入：
# TELEGRAM_API_ID=你的API_ID
# TELEGRAM_API_HASH=你的API_HASH
# TELEGRAM_PHONE=+886912345678
```

### 3. 配置監控頻道

編輯 `config.yaml`，添加你想監控的頻道：

```yaml
channels:
  - username: "@your_channel1"
    limit: 50                    # 可選：每個頻道抓取數量
  - username: "@your_channel2"
    # 未設定 limit 則使用 default_fetch_limit

settings:
  default_fetch_limit: 100       # 預設抓取數量
  log_level: INFO
  db_path: data/telegram.db
```

### 4. 初始化資料庫

```bash
python3 scripts/init_db.py
```

### 5. 抓取訊息

```bash
python3 main.py
```

首次執行需要手機驗證碼登入，之後會自動使用 session 檔案。

### 6. 啟動 Web UI

```bash
python3 web.py
```

瀏覽器開啟：http://localhost:5000

## 功能特色

### 訊息抓取
- ✅ 支援多頻道同時監控
- ✅ Per-channel limit 個別設定抓取數量
- ✅ 自動去重（channel + message_id）
- ✅ URL 自動提取（entities + regex）
- ✅ 自動處理 Telegram API 限流（FloodWait）
- ✅ 資料庫鎖定自動重試（3 次指數退避）

### Web UI
- ✅ 訊息列表瀏覽（預設最近 30 天）
- ✅ 時間範圍篩選（7/30/90 天或全部）
- ✅ 頻道篩選
- ✅ 關鍵字搜尋（多關鍵字，逗號分隔，OR 邏輯）
- ✅ 分頁功能（每頁 20 筆）
- ✅ 響應式設計

### 資料管理
- ✅ SQLite 資料庫（WAL 模式）
- ✅ 自動建立索引（channel, date, relevancy）
- ✅ LLM 評估欄位預留（Phase 2.5+）
- ✅ 日誌記錄（檔案 + Console，10MB 輪替）

## 專案結構

```
phase2-telegram-monitoring/
├── main.py                 # 主程式（訊息抓取）
├── web.py                  # Flask Web UI
├── config.yaml             # 頻道配置
├── .env                    # API credentials（gitignored）
├── requirements.txt        # Python 依賴
├── lib/                    # 核心模組
│   ├── config.py           # 配置載入
│   ├── db.py               # 資料庫操作
│   ├── fetcher.py          # Telegram 抓取
│   └── logging_config.py   # 日誌設定
├── scripts/                # 工具腳本
│   ├── schema.sql          # 資料庫 schema
│   └── init_db.py          # 資料庫初始化
├── templates/              # HTML 模板
│   ├── base.html
│   └── index.html
├── tests/                  # 單元測試
│   ├── test_db.py
│   ├── test_fetcher.py
│   └── test_config.py
├── data/                   # 資料庫檔案（gitignored）
└── logs/                   # 日誌檔案（gitignored）
```

## 測試

執行單元測試：

```bash
# 安裝測試依賴
pip install pytest pytest-cov

# 執行所有測試
pytest tests/ -v

# 測試覆蓋率報告
pytest tests/ --cov=lib --cov-report=term-missing
```

## 維護操作

### 清理舊資料

定期清理 90 天以上的舊職缺訊息，保持資料庫大小：

```bash
# 清理 90 天前的訊息（預設）
python3 scripts/cleanup_old_messages.py

# 自訂清理天數（例如 60 天）
python3 scripts/cleanup_old_messages.py data/telegram.db 60

# 設定 crontab 每月自動清理
# 0 0 1 * * cd /path/to/phase2 && python3 scripts/cleanup_old_messages.py
```

清理腳本會：
- 刪除指定天數之前的訊息
- 執行 VACUUM 回收磁碟空間
- 顯示清理前後的資料庫大小

## 常見問題

### Q: 執行 main.py 時提示 "database is locked"
A: 這是正常的並發存取保護，程式會自動重試 3 次（指數退避：0.5s, 1s, 1.5s）。如果持續發生，請確認沒有同時執行多個 `main.py` 實例。

### Q: 網路錯誤導致抓取失敗
A: 程式會自動重試 3 次（指數退避：1s, 2s, 4s）。FloodWait 錯誤會等待 Telegram 指定的時間後繼續。永久性錯誤（如頻道不存在）不會重試。

### Q: 首次執行需要驗證碼，但沒有收到 SMS
A: 檢查 `.env` 中的 `TELEGRAM_PHONE` 格式是否正確（必須是國際格式，如 `+886912345678`）

### Q: 頻道訊息抓取失敗
A: 常見原因：
- 頻道是私密頻道（需要加入頻道）
- 頻道名稱錯誤（確認有 `@` 前綴）
- API 限流（程式會自動等待並重試）

### Q: Web UI 顯示 "Message not found" 或 TemplateNotFound
A: 確認 `templates/message_detail.html` 存在。此檔案在 Code Review 後已添加。

### Q: Web UI 搜尋找不到訊息
A: 檢查：
- 時間範圍是否包含該訊息（預設只顯示 30 天內）
- 關鍵字大小寫（目前是 case-sensitive，未來可改為 COLLATE NOCASE）

## 後續擴展計劃

### Phase 2.5：LLM 自動評估（未排程）
- 批次處理訊息，調用 LLM API 評估 relevancy
- 填充 job_category, location, salary 欄位
- Web UI 啟用 LLM 篩選器

### Phase 2.6：進階搜尋（未排程）
- SQLite FTS5 全文檢索
- 薪資範圍篩選
- 匯出功能（CSV, Excel）

## 技術規格

- Python: 3.10+（需要 PEP 604 union 語法）
- Database: SQLite 3（WAL 模式，20MB cache）
- API: Telethon（Telegram Client）
- Web: Flask 3.0+
- 測試: pytest 7.4+

## 授權

MIT License

## 聯絡方式

如有問題或建議，請開 Issue 或聯繫開發者。
