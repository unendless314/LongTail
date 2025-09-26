# Threads 自動排程發文系統

基於 Meta Threads Graph API v1.0 開發的自動排程發文工具，可將預先準備的內容按時間自動發布到 Threads 平台。

## 功能特點

- 📝 支援 CSV 和 JSON 兩種輸入格式
- 🖼️ 支援圖片上傳（JPG, PNG, GIF, WebP）
- ⏰ 支援定時發文或立即發文
- 🧵 支援連續發文（Thread 串接）
- 🔄 內建錯誤重試機制
- 📊 詳細的執行日誌和狀態追蹤
- ✅ 完整的測試覆蓋

## 系統要求

- Node.js >= 16.0.0
- npm >= 7.0.0
- 有效的 Threads API Token

## 安裝設置

### 1. 安裝依賴

```bash
npm install
```

### 2. 環境配置

複製環境變數範例檔案：

```bash
cp .env.example .env
```

編輯 `.env` 檔案，填入你的 Threads API 資訊：

```env
# Threads API Token（從 Meta 開發者平台獲取）
THREADS_ACCESS_TOKEN=你的_Token_這裡

# Token 有效期（秒數）
TOKEN_EXPIRES_IN=5102079

# Token 建立時間（ISO 8601 格式）
TOKEN_CREATED_AT=2025-09-26T01:23:57.982Z

# 系統環境
NODE_ENV=development

# 日誌等級
LOG_LEVEL=info
```

### 3. 目錄結構說明

```
phase21-threads-scheduler/
├── config.yaml         # 主要配置檔案
├── main.js             # 程式進入點
├── posts/              # 發文內容目錄
│   ├── csv/           # CSV 格式發文檔案
│   └── json/          # JSON 格式發文檔案
├── images/            # 圖片素材目錄
├── logs/              # 執行日誌目錄
├── processed/         # 已處理檔案備份
└── src/               # 核心程式碼
    ├── config.js      # 配置管理
    ├── fileParser.js  # 檔案解析
    ├── scheduler.js   # 發文排程器
    └── threadsClient.js # Threads API 客戶端
```

## 使用方法

### 準備發文內容

#### CSV 格式

在 `posts/csv/` 目錄下建立 CSV 檔案，格式如下：

```csv
content,image,time
"這是第一則發文內容","",""
"這是第二則發文，帶圖片","example.jpg",""
"這是定時發文","","2025-09-26 20:30:00"
```

#### JSON 格式

在 `posts/json/` 目錄下建立 JSON 檔案，格式如下：

```json
[
  {
    "content": "這是第一則發文內容",
    "image": "",
    "time": ""
  },
  {
    "content": "這是第二則發文，帶圖片",
    "image": "example.jpg",
    "time": ""
  },
  {
    "content": "這是定時發文",
    "image": "",
    "time": "2025-09-26 20:30:00"
  }
]
```

### 欄位說明

- **content**: 發文內容（必填）
  - 最大長度：500 字符
  - 支援 Threads 平台的文字格式

- **image**: 圖片檔名（選填）
  - 圖片需放在 `images/` 目錄下
  - 支援格式：JPG, JPEG, PNG, GIF, WebP
  - 最大檔案大小：10MB

- **time**: 發文時間（選填）
  - 空白表示立即發文
  - 格式：`YYYY-MM-DD HH:mm:ss`
  - 時區：Asia/Taipei（可在 config.yaml 中修改）

### 執行程式

#### 標準執行

```bash
npm start
```

#### 開發模式（自動重啟）

```bash
npm run dev
```

#### 測試執行

```bash
npm test
```

### 執行流程

1. **系統初始化** - 載入配置、驗證 Token
2. **檔案掃描** - 掃描 `posts/` 目錄下的 CSV/JSON 檔案
3. **內容解析** - 解析檔案內容，驗證格式
4. **排程執行** - 按時間順序執行發文
5. **結果記錄** - 記錄成功/失敗狀態，備份已處理檔案

### 連續發文（Thread）

同一檔案內的多個貼文會自動形成 Thread（串接發文）：

- 第一則貼文為主 Thread
- 後續貼文會回覆到前一則，形成對話串
- 貼文間會有間隔時間（可在 config.yaml 中設定）

## 配置選項

編輯 `config.yaml` 來自訂系統行為：

```yaml
# 輸入格式設定
input_format: both  # csv, json, 或 both

# 發文設定
posting:
  post_interval: 60      # Thread 內貼文間隔（秒）
  timezone: "Asia/Taipei"

# Threads API 設定
threads_api:
  retry_attempts: 3      # 失敗重試次數
  retry_delay: 60        # 重試間隔（秒）
  timeout: 30            # 請求超時（秒）

# 檔案處理
file_processing:
  delete_after_post: false    # 發文後是否刪除檔案
  backup_processed: true      # 是否備份已處理檔案

# 日誌設定
logging:
  level: info            # error, warn, info, debug
  retention_days: 7      # 日誌保留天數
```

## 日誌查看

執行日誌存放在 `logs/` 目錄：

```bash
# 查看最新日誌
tail -f logs/threads-scheduler-YYYY-MM-DD.log

# 查看所有日誌檔案
ls -la logs/
```

## 常見問題

### Q: Token 過期怎麼辦？

A: 系統會自動檢查 Token 有效期，並在過期前 7 天發出警告。需要到 Meta 開發者平台更新 Token。

### Q: 發文失敗會怎樣？

A: 系統會自動重試 3 次，如果仍失敗：
- 保留原檔案不刪除
- 記錄詳細錯誤日誌
- 繼續處理其他檔案

### Q: 圖片上傳失敗會怎樣？

A: 系統會自動降級為純文字發文，並記錄失敗原因。

### Q: 如何測試不實際發文？

A: 可以運行測試套件：
```bash
npm test
```

### Q: 如何修改時區？

A: 在 `config.yaml` 中修改 `posting.timezone` 設定。

## API 限制

- 每日發文限制：250 則
- 單則內容長度：500 字符
- 圖片最大大小：10MB
- 支援圖片格式：JPG, JPEG, PNG, GIF, WebP

## 開發資訊

### 專案結構

- `main.js` - 應用程式主入口
- `src/config.js` - 配置管理模組
- `src/fileParser.js` - 檔案解析模組
- `src/scheduler.js` - 發文排程模組
- `src/threadsClient.js` - Threads API 客戶端
- `tests/` - 測試檔案目錄

### 開發指令

```bash
# 安裝依賴
npm install

# 執行測試
npm test

# 測試監控模式
npm run test:watch

# 程式碼格式化
npm run format

# 檢查格式
npm run format:check
```

## 授權

MIT License

---

**注意事項**：
- 使用前請確保已獲得適當的 Threads API 權限
- 請遵守 Meta 平台的使用條款和 API 限制
- 建議先在測試環境驗證功能後再用於正式環境