# Phase 23 - 詳細需求規格

## 專案概述

**名稱：** Web Dashboard for LongTail Pipeline
**版本：** v1.0.0
**開發週期：** 預計 1-2 天
**狀態：** 需求定義階段

---

## 核心需求

### FR-1: 文章列表顯示

**需求描述：**
系統應自動讀取 Phase 13 最新產出的文章總覽 JSON，並以卡片式排列顯示。

**驗收標準：**
- ✅ 自動偵測 `phase13-news-overview/data/output/*_overview.json`
- ✅ 選取最新的 JSON 檔案（按檔名排序）
- ✅ 顯示每篇文章的以下資訊：
  - 文章 ID
  - 標題（粗體顯示）
  - 摘要（最多 3 行，超過顯示省略號）
  - 關鍵字（標籤形式）
  - 開啟檔案按鈕（📄 圖示）
- ✅ 每篇文章有勾選框
- ✅ 點擊「📄」按鈕用系統預設編輯器開啟 markdown 原始檔案
- ✅ 文章卡片響應式排列（桌面：2 欄，平板：1 欄）

**資料來源範例：**
```json
{
  "generated_at": "2025-01-15T09:30:00",
  "articles": [
    {
      "id": "173320",
      "title": "新興加密項目獲得千萬美元融資",
      "summary": "一個專注於 DeFi 的新項目...",
      "keywords": ["DeFi", "融資", "區塊鏈"],
      "metadata": {
        "reflection_question": "反思問題..."
      }
    }
  ]
}
```

---

### FR-2: 文章選擇功能

**需求描述：**
用戶可透過勾選框選擇要發布的文章。

**驗收標準：**
- ✅ 每篇文章有獨立勾選框
- ✅ 提供「全選」按鈕
- ✅ 提供「反選」按鈕
- ✅ 提供「清除」按鈕
- ✅ 顯示已選擇數量（例如：「已選擇 3 / 7 篇」）
- ✅ 已選擇的文章卡片有視覺高亮

**互動設計：**
- 勾選框位於卡片右上角
- 選擇數量顯示在頁面頂部
- 未選擇任何文章時，Publish 按鈕禁用

---

### FR-3: AI 加工流程

**需求描述：**
用戶點擊「送出 AI 加工」按鈕後，系統自動執行 LLM 內容加工流程。

**驗收標準：**
- ✅ 點擊按鈕後彈出確認對話框
- ✅ 確認後開始執行 AI 加工流程
- ✅ 自動執行以下步驟：
  1. 清空 Phase 18 輸入資料夾
  2. 搬移選中文章的 markdown 檔案到 Phase 18
  3. 清空 Phase 18 輸出資料夾
  4. 執行 Phase 18 main.py（LLM API 內容潤飾）
  5. 執行 Phase 18 extract_json.py（JSON 抽取）
  6. 清空 Phase 21 posts/json 資料夾
  7. 搬移 LinkedIn JSON 到 Phase 21
- ✅ 每個步驟的輸出即時顯示
- ✅ 顯示每篇文章的處理狀態（成功/失敗）
- ✅ 錯誤不中斷流程，繼續處理其他文章
- ✅ 完成後顯示統計（成功 X/Y 篇）

**流程圖：**
```
[用戶點擊「送出 AI 加工」]
  ↓
[確認對話框]
  ↓ (Yes)
[前端發送 POST /api/process-articles]
  ↓
[後端建立處理任務]
  ↓
[前端連接 SSE /api/progress/:task_id]
  ↓
[即時接收處理日誌]
  ↓
[完成 - 顯示成功/失敗統計]
```

---

### FR-4: 即時 AI 加工進度

**需求描述：**
AI 加工流程執行時，網頁應即時顯示當前執行階段和日誌輸出。

**驗收標準：**
- ✅ 使用 Server-Sent Events (SSE) 推送進度
- ✅ 顯示當前執行的階段（清理、搬移、Phase 18、JSON 抽取）
- ✅ 顯示每篇文章的處理狀態（處理中、成功、失敗）
- ✅ 顯示即時日誌輸出（滾動顯示）
- ✅ 顯示進度百分比或進度條
- ✅ 完成時顯示成功/失敗統計
- ✅ 執行期間禁用「送出 AI 加工」按鈕

**進度事件格式：**
```json
{
  "stage": "phase18",
  "status": "running",
  "message": "處理 173320...",
  "article_id": "173320",
  "progress": 50,
  "timestamp": "2025-01-15T10:00:00"
}
```

---

### FR-5: 狀態監控

**需求描述：**
頁面頂部顯示系統當前狀態。

**驗收標準：**
- ✅ 顯示最新收集時間（從 JSON 的 `generated_at` 讀取）
- ✅ 顯示可用文章數量
- ✅ 顯示服務器運行狀態（運行中 / 停止）
- ✅ 提供「重新載入」按鈕手動刷新文章列表
- ✅ 提供「📊 查看 Overview 報告」按鈕，用編輯器開啟 LLM 評價報告

**顯示範例：**
```
🟢 服務運行中
📅 最新更新: 2025-01-15 09:30
📊 可用文章: 7 篇
[🔄 重新載入] [📊 查看 Overview 報告]
```

---

### FR-6: 添加時間戳與發布準備

**需求描述：**
AI 加工完成後，提供添加時間戳和發布準備功能。

**驗收標準：**
- ✅ AI 加工完成後顯示「添加時間戳記」按鈕
- ✅ 點擊按鈕執行 `node scripts/add-timestamps.js`
- ✅ 顯示執行結果（成功/失敗）
- ✅ 完成後顯示 Terminal 命令提示：
  ```
  cd phase21-threads-scheduler
  npm start
  ```
- ✅ 提供說明文字，引導用戶到 Terminal 完成發布
- ✅ 執行失敗時提供錯誤訊息和除錯建議

**顯示範例：**
```
✅ AI 加工完成（成功 2/3 篇）
[⏰ 添加發布時間戳記]

---點擊後---

✅ 時間戳記已添加

📤 準備發布
請在 Terminal 執行以下命令：
┌────────────────────────────────┐
│ cd phase21-threads-scheduler   │
│ npm start                      │
└────────────────────────────────┘

💡 如遇到問題（如字數超限），可手動編輯 JSON 檔案後重新執行
```

---

## 非功能需求

### NFR-1: 效能要求

**要求：**
- 頁面載入時間 < 2 秒
- API 回應時間 < 500ms
- SSE 延遲 < 100ms
- 支援最多 50 篇文章同時顯示

---

### NFR-2: 可用性要求

**要求：**
- 介面簡潔直觀，無需說明即可使用
- 支援鍵盤操作（Space 勾選，Enter 發布）
- 響應式設計，支援 1920x1080 到 1280x720 解析度
- 錯誤訊息清晰易懂

---

### NFR-3: 可靠性要求

**要求：**
- 服務崩潰後自動重啟（LaunchAgent）
- 執行失敗時不影響原始檔案
- 日誌完整記錄執行過程
- 提供備用方案（Phase 22 命令行）

---

### NFR-4: 可維護性要求

**要求：**
- 程式碼結構清晰，模組化設計
- 關鍵函數有註解說明
- 配置集中管理（config.py）
- 遵循 PEP 8 編碼規範

---

## 技術規格

### 後端技術棧

**框架：Flask 3.0+**
- 輕量、簡單、易維護
- Python 原生，無需學習新語言
- 豐富的擴展生態

**依賴套件：**
```txt
Flask==3.0.0
Flask-CORS==4.0.0  # 開發時 CORS 支援
```

**核心模組：**
- `app.py` - Flask 應用主程式，定義路由
- `publisher.py` - 發布流程邏輯，封裝 Phase 18/21 調用
- `config.py` - 配置管理，路徑定義

---

### 前端技術棧

**純 HTML + CSS + JavaScript**
- 無建置流程，直接運行
- 使用 Fetch API 與後端通訊
- 使用 EventSource API 接收 SSE

**CSS 框架：** 無（自訂簡潔樣式）
- 使用 Flexbox 佈局
- CSS Grid 卡片排列
- 基本動畫效果

**JavaScript 庫：** 無外部依賴
- 原生 DOM 操作
- 原生 Fetch API
- 原生 EventSource

---

### API 規格

#### 1. GET `/api/articles`

**描述：** 取得最新文章列表

**請求參數：** 無

**回應格式：**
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
      "keywords": ["關鍵字1", "關鍵字2"],
      "markdown_file": "173320_article.md"
    }
  ]
}
```

**錯誤回應：**
```json
{
  "success": false,
  "error": "找不到文章總覽 JSON 檔案"
}
```

---

#### 2. GET `/api/article/:article_id/open`

**描述：** 用系統預設編輯器開啟文章的 markdown 原始檔案

**請求參數：**
- `article_id`: 文章 ID（路徑參數）

**回應格式：**
```json
{
  "success": true,
  "message": "已開啟檔案: 173320_article.md"
}
```

**錯誤回應：**
```json
{
  "success": false,
  "error": "找不到文章檔案"
}
```

**實作方式：**
```python
# macOS
subprocess.run(['open', markdown_file_path])
```

---

#### 3. GET `/api/overview/open`

**描述：** 用系統預設編輯器開啟最新的 LLM Overview 評價報告

**請求參數：** 無

**回應格式：**
```json
{
  "success": true,
  "message": "已開啟 Overview 報告: 20251030_report.md"
}
```

**錯誤回應：**
```json
{
  "success": false,
  "error": "找不到 Overview 報告檔案"
}
```

**實作方式：**
```python
# 找到最新的 *_report.md 檔案
report_files = sorted(Path(output_dir).glob("*_report.md"))
latest_report = report_files[-1]

# macOS
subprocess.run(['open', latest_report])
```

---

#### 4. POST `/api/process-articles`

**描述：** 送出選中的文章進行 AI 加工處理

**請求格式：**
```json
{
  "article_ids": ["173320", "173507", "173519"]
}
```

**回應格式：**
```json
{
  "success": true,
  "task_id": "proc_20250115_100530",
  "message": "AI 加工任務已開始"
}
```

**錯誤回應：**
```json
{
  "success": false,
  "error": "未選擇任何文章"
}
```

**處理流程：**
1. 清空 Phase 18 input 資料夾
2. 搬移選中的 markdown 檔案到 Phase 18 input
3. 清空 Phase 18 output 資料夾
4. 執行 `python3 phase18/main.py` (LLM API)
5. 執行 `python3 phase18/extract_json.py`
6. 清空 Phase 21 posts/json 資料夾
7. 搬移 *_LinkedIn.json 到 Phase 21 posts/json

---

#### 5. GET `/api/progress/:task_id` (SSE)

**描述：** 即時接收 AI 加工執行進度

**回應格式：** Server-Sent Events 流

**事件範例：**
```
event: progress
data: {"stage": "clean", "status": "running", "message": "清空 Phase 18 資料夾...", "progress": 0}

event: progress
data: {"stage": "move", "status": "running", "message": "搬移 3 個檔案...", "progress": 10}

event: progress
data: {"stage": "phase18", "status": "running", "message": "執行 Phase 18 AI 加工...", "progress": 20}

event: progress
data: {"stage": "phase18", "status": "running", "message": "處理 173320...", "article_id": "173320", "progress": 30}

event: progress
data: {"stage": "phase18", "status": "success", "message": "173320 處理成功", "article_id": "173320", "progress": 40}

event: progress
data: {"stage": "phase18", "status": "error", "message": "173507 API 失敗", "article_id": "173507", "progress": 50}

event: progress
data: {"stage": "extract", "status": "running", "message": "執行 JSON 抽取...", "progress": 80}

event: done
data: {"status": "success", "message": "處理完成！成功 2/3 篇", "success_count": 2, "total_count": 3, "progress": 100}

event: error
data: {"status": "error", "message": "處理流程異常中斷", "error": "..."}
```

---

#### 6. POST `/api/add-timestamps`

**描述：** 執行添加時間戳記腳本

**請求參數：** 無

**回應格式：**
```json
{
  "success": true,
  "message": "時間戳記已添加"
}
```

**錯誤回應：**
```json
{
  "success": false,
  "error": "add-timestamps.js 執行失敗",
  "details": "..."
}
```

**實作方式：**
```python
# 執行 Node.js 腳本
result = subprocess.run(
    ["node", "scripts/add-timestamps.js"],
    cwd=phase21_dir,
    capture_output=True,
    text=True
)
```

---

#### 7. GET `/api/status`

**描述：** 取得服務器狀態

**回應格式：**
```json
{
  "success": true,
  "status": "running",
  "uptime": "3h 25m",
  "last_collection": "2025-01-15T09:30:00",
  "last_publish": "2025-01-15T10:05:30"
}
```

---

## 介面設計

### 主頁面佈局

```
┌──────────────────────────────────────────────────┐
│  LongTail Dashboard                              │
│  🟢 運行中 | 📅 更新: 09:30 | 📊 7 篇文章          │
│  [🔄 重新載入] [📊 查看 Overview 報告]            │
├──────────────────────────────────────────────────┤
│  [全選] [反選] [清除]          已選擇: 3 / 7 篇   │
├──────────────────────────────────────────────────┤
│  ┌────────────────┐  ┌────────────────┐         │
│  │ ☑ [173320]  📄 │  │ □ [173507]  📄 │         │
│  │ 文章標題 1      │  │ 文章標題 2      │         │
│  │ 摘要內容...     │  │ 摘要內容...     │         │
│  │ #標籤1 #標籤2   │  │ #標籤1 #標籤2   │         │
│  └────────────────┘  └────────────────┘         │
│  ┌────────────────┐  ┌────────────────┐         │
│  │ ☑ [173519]  📄 │  │ □ [173542]  📄 │         │
│  │ ...            │  │ ...            │         │
│  └────────────────┘  └────────────────┘         │
├──────────────────────────────────────────────────┤
│                    [🚀 Publish]                  │
└──────────────────────────────────────────────────┘
```

### 發布執行介面

```
┌──────────────────────────────────────────────────┐
│  正在發布...                               [50%]  │
├──────────────────────────────────────────────────┤
│  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░                 │
├──────────────────────────────────────────────────┤
│  執行日誌：                                       │
│  ✅ 清空 Phase 18 輸入資料夾                      │
│  ✅ 搬移 3 個 markdown 檔案                       │
│  ⏳ 執行 Phase 18 內容生成...                     │
│  │  - 正在處理: 173320_article.md                │
│  │  - API 呼叫中...                              │
└──────────────────────────────────────────────────┘
```

---

## 檔案路徑配置

### 讀取路徑
- Phase 13 輸出：`../phase13-news-overview/data/output/*_overview.json`
- Phase 13 輸入：`../phase13-news-overview/data/input/*.md`

### 寫入路徑
- Phase 18 輸入：`../phase18-social-automation/data/input/`
- Phase 21 posts：`../phase21-threads-scheduler/posts/json/`

### 執行路徑
- Phase 18 目錄：`../phase18-social-automation/`
- Phase 21 目錄：`../phase21-threads-scheduler/`

---

## 開發計劃

### 階段 1：核心功能（4-6 小時）
- [x] 文檔撰寫
- [ ] Flask 應用骨架建立
- [ ] API 端點實作（`/api/articles`）
- [ ] 基本前端頁面（文章列表）
- [ ] 文章選擇功能

### 階段 2：發布流程（4-6 小時）
- [ ] `publisher.py` 模組實作
- [ ] POST `/api/publish` 實作
- [ ] SSE 進度推送實作
- [ ] 前端進度顯示

### 階段 3：優化與測試（2-4 小時）
- [ ] 錯誤處理完善
- [ ] 介面美化
- [ ] 測試各種情境
- [ ] 撰寫使用文檔

### 階段 4：部署配置（1-2 小時）
- [ ] LaunchAgent 配置檔
- [ ] 安裝腳本編寫
- [ ] 測試自動啟動

---

## 測試計劃

### 單元測試
- `publisher.py` 各函數測試
- 檔案搬移邏輯測試
- JSON 解析測試

### 整合測試
- 完整發布流程端到端測試
- 模擬 Phase 18/21 執行
- 錯誤情境測試（檔案不存在、執行失敗）

### 手動測試清單
- [ ] 瀏覽器開啟 localhost:8000 正常顯示
- [ ] 文章列表正確載入
- [ ] 勾選/全選/反選功能正常
- [ ] Publish 按鈕觸發流程
- [ ] 進度即時更新
- [ ] 完成後顯示成功訊息
- [ ] 錯誤時顯示錯誤訊息
- [ ] 重新載入文章列表
- [ ] LaunchAgent 開機自動啟動
- [ ] 服務崩潰後自動重啟

---

## 風險與對策

### 風險 1：Phase 18/21 執行失敗
**對策：**
- 完整的錯誤捕捉和日誌記錄
- 失敗時不刪除原始檔案
- 提供詳細錯誤訊息供除錯

### 風險 2：SSE 連線中斷
**對策：**
- 前端自動重連機制
- 後端保留任務狀態
- 提供手動刷新按鈕

### 風險 3：端口佔用衝突
**對策：**
- 檢查端口佔用
- 提供配置檔修改端口
- 錯誤訊息提示解決方法

### 風險 4：LaunchAgent 設置失敗
**對策：**
- 提供自動化安裝腳本
- 詳細的安裝文檔
- 保留手動啟動方式

---

## 成功標準

### 功能完整性
- ✅ 所有核心功能正常運作
- ✅ 錯誤情境處理完善
- ✅ 與 Phase 22 功能對等

### 使用體驗
- ✅ 介面直觀易用
- ✅ 執行反饋清晰
- ✅ 比命令行更高效

### 穩定性
- ✅ 連續運行 24 小時無崩潰
- ✅ 崩潰後自動恢復
- ✅ 錯誤不影響原始資料

### 維護性
- ✅ 程式碼清晰易懂
- ✅ 文檔完整準確
- ✅ 易於擴展新功能

---

## 附錄

### A. 依賴版本
```txt
Python >= 3.9
Flask >= 3.0.0
macOS >= 11.0 (Big Sur)
```

### B. 參考資料
- Flask 快速入門: https://flask.palletsprojects.com/quickstart/
- SSE 規範: https://html.spec.whatwg.org/multipage/server-sent-events.html
- LaunchAgent 教學: https://www.launchd.info/

### C. 開發環境
```bash
# 建立虛擬環境
python3 -m venv venv
source venv/bin/activate

# 安裝依賴
pip3 install Flask

# 開發模式運行
export FLASK_ENV=development
flask run --debug
```
