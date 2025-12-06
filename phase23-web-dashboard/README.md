# Phase 23 - Web Dashboard

## 專案目標

提供一個輕量級的網頁儀表板，用於審核和發布 LongTail Pipeline 收集的內容。

**核心價值：** 將命令行互動流程轉換為視覺化操作介面，提升內容審核和發布的效率與體驗。

---

## 解決的問題

### 當前痛點
- Phase 22 需要在命令行手動輸入文章編號
- 無法預覽文章內容和摘要
- 執行進度不透明
- 需要記住執行命令

### Phase 23 解決方案
- ✅ 視覺化文章列表（卡片式）
- ✅ 勾選框直觀選擇
- ✅ 一鍵發布按鈕
- ✅ 即時執行進度顯示
- ✅ 瀏覽器分頁常駐，隨時可用

---

## 核心功能

### 1. 內容審核介面
- 顯示 Phase 13 產出的文章總覽
- 每篇文章顯示：
  - 文章 ID
  - 標題
  - 摘要
  - 關鍵字
  - 開啟原始檔案按鈕（用系統編輯器開啟 markdown）
- 支援全選/反選

### 2. AI 加工與發布準備
**階段 1：AI 內容加工**
- 點擊「送出 AI 加工」執行：
  - 清空並搬移選中的文章到 Phase 18
  - Phase 18: 調用 LLM API 潤飾內容
  - JSON 抽取工具: 解析生成的內容
  - 搬移結果到 Phase 21
- 即時顯示執行進度和日誌
- 顯示成功/失敗統計

**階段 2：添加時間戳與發布**
- 點擊「添加時間戳記」執行 Node.js 腳本
- 顯示 Terminal 命令提示，引導用戶完成發布

### 3. 狀態監控
- 顯示最新收集時間
- 顯示可用文章數量
- 顯示歷史發布記錄
- 提供「📊 查看 Overview 報告」按鈕，用編輯器開啟 LLM 評價報告

---

## 系統架構

### 整體流程

```
┌─────────────────────────────────────────────────┐
│  Cron 定時任務 (每天 9:00)                        │
│  執行 Phase 22 collect.py                        │
│  Phase 16 → 17 → 15 → 13                         │
└─────────────────┬───────────────────────────────┘
                  │
                  ↓ 產出文章總覽 JSON
┌─────────────────────────────────────────────────┐
│  Phase 23 Web Dashboard (常駐服務)               │
│  - 讀取最新文章總覽                               │
│  - 提供網頁介面審核                               │
│  - 執行發布流程                                   │
└─────────────────┬───────────────────────────────┘
                  │
                  ↓ 用戶選擇文章
┌─────────────────────────────────────────────────┐
│  自動執行發布流程                                 │
│  Phase 18 → JSON 抽取 → Phase 21                 │
└─────────────────────────────────────────────────┘
```

### 技術架構

**後端：Flask**
- 輕量、簡單、Python 原生
- RESTful API 設計
- 背景任務執行發布流程

**前端：純 HTML + JavaScript**
- 無需 Node.js 建置
- 使用 Fetch API 與後端通訊
- 簡潔的響應式設計

**通訊：Server-Sent Events (SSE)**
- 即時推送執行進度
- 比 WebSocket 更簡單
- 瀏覽器原生支援

---

## 目錄結構

```
phase23-web-dashboard/
├── README.md                 # 本文件
├── REQUIREMENTS.md           # 詳細需求規格
├── app.py                    # Flask 應用主程式
├── config.py                 # 配置管理
├── publisher.py              # 發布流程邏輯（調用 Phase 18/21）
├── templates/
│   └── index.html            # 主頁面
├── static/
│   ├── css/
│   │   └── style.css         # 樣式
│   └── js/
│       └── main.js           # 前端邏輯
├── logs/
│   ├── stdout.log            # 服務輸出日誌
│   └── stderr.log            # 錯誤日誌
├── scripts/
│   └── setup_launchd.sh      # LaunchAgent 安裝腳本
└── launchd/
    └── com.longtail.dashboard.plist  # LaunchAgent 配置
```

---

## 使用流程

### 第一次設置

```bash
# 1. 安裝依賴
cd phase23-web-dashboard
pip3 install -r requirements.txt

# 2. 設置開機自動啟動
bash scripts/setup_launchd.sh

# 3. 手動啟動服務（或重啟電腦自動啟動）
launchctl load ~/Library/LaunchAgents/com.longtail.dashboard.plist

# 4. 瀏覽器開啟
open http://localhost:8000
```

### 日常使用

**完整工作流程：**

1. **瀏覽器**：保持分頁開啟 `localhost:8000`
2. **自動收集**：每天 Cron 自動執行內容收集（Phase 16-13）
3. **重新整理**：有空時刷新頁面查看新文章
4. **審核文章**：
   - 點擊 📊 查看 Overview 報告（LLM 評價）
   - 點擊 📄 開啟單篇文章詳細內容
   - 勾選要發布的文章
5. **送出加工**：點擊「送出 AI 加工」按鈕
6. **觀看進度**：查看 AI 處理進度和成功/失敗統計
7. **添加時間戳**：點擊「添加時間戳記」按鈕
8. **Terminal 發布**：
   ```bash
   cd phase21-threads-scheduler
   npm start
   ```
9. **處理問題**（如需要）：
   - 手動編輯 JSON 檔案（如分段、修改內容）
   - 重新執行步驟 7-8

---

## 與其他 Phase 的關係

### 上游依賴
- **Phase 13** → 提供文章總覽 JSON
- **Phase 22** → Cron 定時執行內容收集

### 下游調用
- **Phase 18** → 社交平台內容生成
- **Phase 21** → Threads 自動發布

### 備用方案
- **Phase 22 main.py** → 網頁掛掉時的命令行備用方案

---

## API 設計

### GET `/api/articles`
取得最新文章列表

**回應：**
```json
{
  "success": true,
  "timestamp": "2025-01-15T09:30:00",
  "count": 7,
  "articles": [
    {
      "id": "173320",
      "title": "文章標題",
      "summary": "文章摘要...",
      "keywords": ["關鍵字1", "關鍵字2"]
    }
  ]
}
```

### GET `/api/article/:article_id/open`
用系統預設編輯器開啟文章的 markdown 原始檔案

**回應：**
```json
{
  "success": true,
  "message": "已開啟檔案"
}
```

### GET `/api/overview/open`
用系統預設編輯器開啟最新的 LLM Overview 評價報告

**回應：**
```json
{
  "success": true,
  "message": "已開啟 Overview 報告"
}
```

### POST `/api/process-articles`
送出選中的文章進行 AI 加工

**請求：**
```json
{
  "article_ids": ["173320", "173507"]
}
```

**回應：**
```json
{
  "success": true,
  "task_id": "proc_20250115_093000"
}
```

### GET `/api/progress/:task_id` (SSE)
即時接收 AI 加工執行進度

**事件流：**
```
data: {"stage": "clean", "status": "running", "message": "清空 Phase 18 資料夾..."}
data: {"stage": "move", "status": "running", "message": "搬移文章檔案..."}
data: {"stage": "phase18", "status": "running", "message": "執行 Phase 18 AI 加工..."}
data: {"stage": "phase18", "status": "running", "message": "處理 173320..."}
data: {"stage": "phase18", "status": "success", "message": "173320 處理成功"}
data: {"stage": "phase18", "status": "error", "message": "173507 API 失敗"}
data: {"stage": "extract", "status": "running", "message": "執行 JSON 抽取..."}
data: {"stage": "done", "status": "completed", "message": "處理完成！成功 1/2"}
```

### POST `/api/add-timestamps`
執行添加時間戳記腳本

**回應：**
```json
{
  "success": true,
  "message": "時間戳記已添加"
}
```

---

## 部署方式

### 開發模式
```bash
python3 app.py
# 或
flask run --debug
```

### 生產模式（推薦）
使用 LaunchAgent 自動保活：
- 開機自動啟動
- 崩潰自動重啟
- 背景靜默運行

---

## 安全考量

### 本地服務設計
- 僅監聽 `127.0.0.1`（localhost）
- 不對外網開放
- 無需身份驗證（本地單用戶）

### 資料安全
- 不儲存敏感資訊
- 所有配置讀取自環境變數或配置檔
- 日誌不包含 API Key

---

## 未來擴展

### Phase 23.1 可能功能
- 文章搜尋和篩選
- 自訂發布時間
- 支援 Twitter 平台選擇
- 歷史發布記錄查看
- 手動編輯文章內容

### Phase 23.2 可能功能
- 多用戶支援
- 遠端存取（需加入身份驗證）
- Telegram Bot 整合
- 郵件通知

---

## 狀態標記

**Phase 23** 🚧 - 開發中

### 開發計劃
1. ✅ 設計文檔撰寫
2. ⏳ 核心功能實作
3. ⏳ 前端介面開發
4. ⏳ LaunchAgent 配置
5. ⏳ 測試和調優

---

## 參考資料

- Flask 官方文檔: https://flask.palletsprojects.com/
- Server-Sent Events: https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events
- macOS LaunchAgent: https://developer.apple.com/library/archive/documentation/MacOSX/Conceptual/BPSystemStartup/
