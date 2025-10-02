# Phase 2: Telegram 頻道監控系統 - PRD

## 1. 產品概述

### 1.1 背景
失業期間需要高效率地追蹤各類工作機會，Telegram 上有許多職缺發布頻道，但需要手動瀏覽多個頻道效率低下。需要一個自動化系統來監控、抓取、儲存並分析這些職缺訊息。

### 1.2 目標
建立一個本地執行的 Telegram 頻道監控系統，自動抓取指定頻道的訊息，提取職缺相關資訊，並儲存到本地以便後續分析和查詢。

### 1.3 使用者
- **主要使用者**：求職者（開發者本人）
- **使用場景**：定期執行程式抓取新職缺，本地查看和分析

---

## 2. 核心功能需求

### 2.1 頻道監控
- **目標頻道類型**：
  - Web3/加密貨幣相關職缺頻道
  - 科技/工程師職缺頻道
  - 遠端工作職缺頻道
  - 特定地區（台灣、亞洲）職缺頻道

- **監控方式**：
  - 支援多個頻道同時監控
  - 可設定每個頻道的抓取數量（每個頻道可獨立設定 limit，未設定則使用全域預設值）
  - 增量抓取（僅抓取新訊息，避免重複）

### 2.2 訊息抓取
- **抓取內容**：
  - 訊息 ID、發送時間、頻道名稱
  - 訊息文字內容（職位、公司、薪資、要求等）
  - 互動數據（觀看數）
  - 網址連結

### 2.3 資料儲存
- **儲存格式**：SQLite 資料庫（長期追蹤和查詢）

- **資料庫結構**：
  ```sql
  CREATE TABLE messages (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      channel TEXT NOT NULL,              -- 頻道名稱 @example_jobs
      message_id INTEGER NOT NULL,        -- Telegram 訊息 ID
      date TIMESTAMP NOT NULL,            -- 發送時間
      text TEXT,                          -- 訊息文字內容
      urls TEXT,                          -- JSON 陣列 ["url1", "url2"]
      views INTEGER DEFAULT 0,            -- 觀看數
      collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

      -- 內容去重欄位（預留給 Phase 2.5+ 使用）
      content_hash TEXT,                  -- 內容雜湊值，用於偵測重複職缺

      -- LLM 評估欄位（預留給後續 AI 分析使用）
      relevancy TEXT CHECK(relevancy IN ('high','medium','low','uncertain') OR relevancy IS NULL),
      job_category TEXT,                  -- 職位分類 (backend/frontend/web3/defi 等)
      location TEXT,                      -- 工作地點 (remote/onsite/hybrid 或城市)
      salary TEXT,                        -- 薪資資訊

      UNIQUE(channel, message_id)         -- 防止重複（同頻道同訊息ID）
  );
  ```

- **欄位說明**：
  - **基礎欄位**：channel, message_id, date, text, urls, views, collected_at
  - **去重欄位**（MVP 不使用，預留給 Phase 2.5+）：
    - `content_hash`: 內容雜湊值，用於偵測相同職缺的重複發布（例如 HR 每週重發同一職缺）
  - **LLM 欄位**（初期為 NULL，後續可用 AI 批次填入）：
    - `relevancy`: 相關性評分 (high=優先申請 / medium=可考慮 / low=不適合 / uncertain=需人工確認)
    - `job_category`: 職位類型（需讀內文才能判斷）
    - `location`: 工作地點（remote 優先）
    - `salary`: 薪資範圍（重要決策依據）

- **重複職缺處理**：
  - MVP 階段：相同內容但不同 message_id 的職缺會被儲存為獨立記錄
  - Phase 2.5+：可使用 content_hash 實作智能去重，合併相同職缺的多次發布

- **檔案結構**：
  ```
  data/
  └── telegram.db
  logs/
  └── telegram_monitor.log
  ```

### 2.4 資料處理
- **去重機制**：根據 message_id 和 channel 組合去重
- **關鍵字搜尋**（Web UI 功能）：
  - 在 Web UI 提供搜尋框，支援多關鍵字搜尋（如 "Community Management, Frontend"）
  - 查詢時即時篩選，不在抓取時過濾（避免遺漏相關職缺）
  - 搜尋範圍：訊息文字內容
- **內容清洗**：
  - 移除不必要的格式符號
  - 提取結構化資訊（職位、公司、薪資範圍等）

---

## 3. 技術需求

### 3.1 技術棧
- **語言**：Python 3.10+（需要 PEP 604 union 語法支援）
- **Telegram 函式庫**：Telethon
- **資料儲存**：SQLite（使用內建 sqlite3，同步操作）
- **Web 框架**：Flask（Web UI）
- **環境管理**：python-dotenv（讀取 .env）
- **依賴套件**：telethon, python-dotenv, flask, pyyaml

### 3.2 API 配置
- API credentials 存放在 `.env` 檔案
- Session 檔案自動生成（首次需要手機驗證）
- 支援多個 Telegram 帳號（如需要）

### 3.3 執行方式
- **資料抓取**：`python main.py` - 手動執行或定時執行
- **Web UI 查看**：`python web.py` - 啟動網頁介面（http://localhost:5000）

### 3.4 Web UI 功能
- **訊息瀏覽**：
  - 列表顯示抓取的訊息
  - 按時間排序（最新優先）
  - 分頁顯示
  - **預設只顯示最近 30 天**（避免舊職缺干擾，提升查詢效能）

- **篩選功能**：
  - **時間範圍**：7 天 / 30 天（預設）/ 90 天 / 全部
  - 按頻道篩選
  - 關鍵字搜尋（支援多關鍵字，逗號分隔）
  - **LLM 篩選（Phase 2.5+ 才啟用）**：按 relevancy、job_category、location 篩選（MVP 階段這些欄位為空，暫不顯示）

- **訊息詳情**：
  - 顯示完整文字內容
  - 顯示 URLs（可點擊）
  - 顯示觀看數
  - 顯示 LLM 分析結果（如有）

- **設計理念**：
  - 職缺時效性強，超過 30 天的職缺大多已截止
  - 限制查詢範圍可確保即使資料庫增長到數萬筆，查詢仍保持快速
  - 使用者如需查看更早的職缺，可手動調整時間範圍

---

## 4. 非功能需求

### 4.1 效能
- 單次執行時間 < 5 分鐘（視頻道數量）
- 支援批次處理多個頻道
- 避免觸發 Telegram API 速率限制
- Web UI 查詢速度快速（預設查詢 30 天，即使資料庫達到 100MB+ 也能保持快速響應）
- SQLite 快取優化（20MB cache_size 足以應付 1-2 個月的資料量）

### 4.2 穩定性
- 錯誤處理：網路異常、API 限流、頻道不存在、資料庫鎖定等
- 日誌記錄：記錄執行狀態、錯誤訊息
- 重試機制：
  - Telegram API 限流（FloodWait）：自動等待後重試
  - 資料庫鎖定（OperationalError）：指數退避重試（3 次）
  - 網路異常：自動重試（最多 3 次）

### 4.3 安全性
- API credentials 不能 commit 到 git（使用 .gitignore）
- Session 檔案使用檔案權限保護（chmod 600，gitignore）
- 本地執行，不對外暴露（僅 localhost 訪問）

### 4.4 可維護性
- 清晰的程式碼結構
- 完整的文檔說明
- 設定檔與程式碼分離

### 4.5 資料管理
- **舊資料清理**：定期刪除 90 天前的職缺訊息
  - 理由：超過 90 天的職缺大多已截止，保留無意義
  - 方式：手動執行清理腳本或設定 cron job 自動清理
  - 頻率：每月一次
- **資料庫大小控制**：透過定期清理，確保資料庫保持在 20MB 以下
- **備份策略**：定期備份資料庫檔案（可選）

---

## 5. 使用流程

### 5.1 首次使用
1. 安裝依賴：`pip install -r requirements.txt`
2. 設定 API credentials（`.env`）
3. 設定監控頻道清單（`channels.txt` 或程式碼中）
4. 執行程式：`python main.py`
5. 首次執行需要手機驗證碼登入

### 5.2 日常使用
1. 執行 `python main.py` 抓取最新訊息
2. 執行 `python web.py` 啟動 Web UI
3. 瀏覽器開啟 http://localhost:5000 查看職缺
4. 使用篩選功能找到適合的職缺
5. 點擊 URL 查看詳情或申請

---

## 6. 後續擴展（Optional）

### 6.1 短期擴展
- [ ] LLM 自動評估職缺相關性
- [ ] 關鍵字即時通知（Telegram Bot 或 Email）
- [ ] 資料匯出功能（Excel、PDF）
- [ ] Web UI 標記已申請狀態

### 6.2 長期擴展
- [ ] 自動分類職缺（前端、後端、全端等）
- [ ] 薪資範圍提取和統計
- [ ] 與其他求職平台整合（LinkedIn、104 等）
- [ ] 職缺推薦系統（基於個人技能）

---

## 7. 成功指標

### 7.1 MVP 階段
- ✅ 成功抓取至少 3 個頻道的訊息
- ✅ 資料正確儲存到本地
- ✅ 去重機制運作正常
- ✅ 程式可穩定執行不中斷

### 7.2 完整版本
- ✅ 支援 10+ 個頻道監控
- ✅ Web UI 可正常瀏覽和篩選
- ✅ 每日自動執行無需人工介入
- ✅ 資料可快速查詢和分析

---

## 8. 時程規劃

### Phase 2.1：基礎框架（2-3 天）
- 環境設定和 API 連接
- 基礎抓取功能實作
- SQLite 資料儲存
- 資料庫 schema 建立

### Phase 2.2：功能完善（2-3 天）
- 多頻道支援
- 去重機制
- 錯誤處理和日誌
- URL 提取功能

### Phase 2.3：Web UI 開發（2-3 天）
- Flask 基礎框架
- 訊息列表顯示
- 篩選功能實作
- 分頁功能

### Phase 2.4：優化和測試（1-2 天）
- 效能優化
- 完整測試
- 文檔撰寫

---

## 9. 風險和應對

### 9.1 API 限流風險
- **風險**：頻繁請求導致被 Telegram 限流
- **應對**：加入請求間隔、分批處理頻道

### 9.2 頻道權限問題
- **風險**：部分頻道可能是私密或需要加入
- **應對**：檢查頻道權限、提供錯誤提示

### 9.3 資料量過大
- **風險**：長期累積資料佔用大量空間
- **應對**：定期清理舊資料、壓縮儲存

---

## 10. 附錄

### 10.1 參考資源
- Telegram API 文檔：https://core.telegram.org/api
- Telethon 文檔：https://docs.telethon.dev/
- 申請 API：https://my.telegram.org