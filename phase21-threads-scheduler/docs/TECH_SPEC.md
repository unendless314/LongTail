# 技術規格文檔 - Threads 自動排程發文系統

## 專案架構

### 資料夾結構
```
phase21-threads-scheduler/
├── README.md                    # 使用說明
├── package.json                 # Node.js 依賴套件
├── config.yaml                  # 系統配置檔案
├── .env.example                 # 環境變數範本
├── .env                         # 實際環境變數 (git ignore)
├── .gitignore                   # Git 忽略檔案
├── main.js                      # 主程式入口
├── src/                         # 核心程式碼
│   ├── config.js               # 配置管理
│   ├── threadsClient.js        # Threads API 客戶端
│   ├── fileParser.js           # CSV/JSON 檔案解析
│   ├── scheduler.js            # 排程邏輯
│   └── utils.js                # 工具函數
├── posts/                       # 發文內容檔案
│   ├── csv/                    # CSV 格式檔案
│   │   ├── crypto_news.csv
│   │   └── market_update.csv
│   └── json/                   # JSON 格式檔案
│       ├── project_update.json
│       └── analysis.json
├── images/                      # 圖片資源
├── logs/                        # 執行日誌 (按日期分檔，自動清理)
│   ├── 2024-01-01.log
│   ├── 2024-01-02.log
│   └── ... (僅保留最近7天)
├── processed/                   # 已處理檔案備份
├── docs/                        # 完整技術文檔
│   ├── README.md               # 文檔導航
│   ├── PRD.md                  # 產品需求文檔
│   ├── TECH_SPEC.md            # 技術規格文檔 (本文件)
│   ├── KNOWN_ISSUES.md         # 已知問題和限制
│   └── API_GUIDE.md            # API 使用指南 (未來)
├── references/                  # Meta 官方範例代碼 (開發參考用)
│   ├── README.md               # 參考說明
│   └── src/index.js            # 官方完整範例
└── tests/                       # 測試檔案
    ├── parser.test.js
    ├── client.test.js
    └── scheduler.test.js
```

## 核心模組設計

### 1. config.js - 配置管理
**職責**: 環境變數載入、Threads API Token 管理、YAML 配置處理
```javascript
class Config {
    constructor() {
        this.accessToken = this.loadThreadsToken();
        this.settings = this.loadYamlConfig();
        this.nodeEnv = process.env.NODE_ENV || 'development';
    }

    loadThreadsToken() {
        // 僅從環境變數讀取
        // THREADS_ACCESS_TOKEN: Token 字串
        // TOKEN_EXPIRES_IN: 有效期 (秒數)
        // TOKEN_CREATED_AT: 建立時間 (ISO 8601)
        // 返回格式: { token: string, expiresIn: number, createdAt: string }
    }

    loadYamlConfig() {
        // 載入 config.yaml 系統設定
    }

    validateConfig() {
        // 檢查必要配置是否存在
        // 檢查配置格式正確性
        // Token 基本格式驗證（不包含 API 有效性檢查）
    }
}
```

### 2. threadsClient.js - API 客戶端
**職責**: Threads API 操作、圖片上傳、發文處理、用量統計
**技術選擇**: axios + Threads Graph API v1.0
```javascript
class ThreadsClient {
    constructor(config) {
        this.accessToken = config.accessToken;
        this.baseUrl = 'https://graph.threads.net/v1.0';
        this.sessionApiCalls = 0; // Session 級別用量統計
    }

    async postSingleThread(content, imagePath = null, replyToId = null) {
        // 基於 Phase 20 驗證的兩步驟流程：
        // 1. createContainer - 建立貼文容器 (支援 reply_to_id 參數)
        // 2. publishContainer - 發布貼文
        // 成功後更新 this.sessionApiCalls += 2
        // 返回: { threadId, containerId, success }
    }

    async uploadMedia(imagePath) {
        // MVP 階段圖片處理策略：
        // 1. 檢查本地檔案是否存在
        // 2. 驗證檔案格式和大小
        // 3. 返回失敗狀態和原因說明
        // 參數：imagePath - 本地圖片檔案路徑
        // 返回：{ success: false, error: "Threads API 需要公開 URL，本地圖片上傳功能待開發", fallbackToText: true }
        //
        // 未來版本可擴展支援：
        // - AWS S3 上傳服務
        // - Cloudinary 圖片處理
        // - 其他第三方儲存服務
    }

    async validateToken() {
        // API 呼叫檢查 Token 有效性
        // 解析 expires_in 和 created_at
        // 返回 Token 狀態和剩餘有效期
    }

    checkTokenExpiry() {
        // 檢查是否接近60天期限
        // 返回剩餘天數和警告狀態
        // 用於 CLI 介面顯示和用戶提醒
    }

    buildGraphAPIURL(endpoint, params = {}) {
        // 基於 Phase 20 的 URL 建構邏輯
        // 自動添加 access_token 參數
    }

    getSessionUsage() {
        // 返回本次執行的 API 用量統計
    }
}
```

### 3. fileParser.js - 檔案解析
**職責**: CSV/JSON 檔案讀取、格式驗證、資料轉換
```javascript
class FileParser {
    async parseCsv(filePath) {
        // CSV 檔案解析 (使用 csv-parser)
        // 返回統一格式的資料結構
    }

    async parseJson(filePath) {
        // JSON 檔案解析
        // 返回統一格式的資料結構
    }

    validateData(data) {
        // 資料格式驗證
        // 檢查必要欄位：content, image, time
        // 檢查內容長度、圖片存在性、時間格式等
    }
}
```

### 4. scheduler.js - 發文執行邏輯
**職責**: 時間管理、檔案排序、順序發文、錯誤重試、用戶體驗
```javascript
class PostExecutor {
    constructor(threadsClient) {
        this.client = threadsClient;
        this.logger = winston.createLogger(/* 配置 */);
    }

    async executeFilePlans(filePlansDict) {
        // 按檔案分組執行所有發文計劃
        // 排序邏輯：所有檔案統一按執行時間排序（無時間視為立即執行）
    }

    async executeSingleFilePlan(filePath, postsList) {
        // 執行單個檔案的發文計劃
        //
        // 時間排程邏輯：
        // 1. 檢查第一則貼文時間，決定開始時間
        // 2. 遍歷所有貼文，處理時間排程
        //    - 有時間：等待到指定時間
        //    - 無時間：使用 post_interval 間隔
        //    - 過期時間：警告但立即執行
        // 3. 跨日檢測：同檔案跨日時記錄警告
        //
        // 連續發文串聯：
        // - 第一則貼文：正常發文，記錄返回的 threadId
        // - 第二則貼文起：使用前一則的 threadId 作為 reply_to_id 參數
        // - 錯誤處理：如果某則失敗，後續貼文改為獨立發文避免中斷
        //
        // 邊界情況處理：
        // - 第一則無時間，後續有時間：立即發第一則，後續按時間等待
        // - 全部有時間但跨日：警告但按時間序執行
        // - 混合過期時間：過期則立即執行，未來時間正常等待
    }

    sortFilesByPriority(filePlansDict) {
        // 檔案排序邏輯：
        // 1. 取得每個檔案的「第一則貼文時間」作為檔案執行時間
        // 2. 無時間檔案視為「立即執行」，優先度最高
        // 3. 有時間檔案按時間早晚排序
        // 4. 同時間檔案按檔名字母排序（確保執行順序一致）
        //
        // 排序結果範例：
        // - immediate_post.csv (無時間)
        // - morning_news.csv (2024-01-01T09:00:00)
        // - evening_update.csv (2024-01-01T18:00:00)
        // - tomorrow_plan.json (2024-01-02T10:00:00)
    }

    checkTimeValidity(targetTime) {
        // 時間有效性檢查：
        // 1. 比較目標時間與當前時間
        // 2. 過期時間返回警告但不阻止執行
        // 3. 跨日時間記錄提醒
        // 4. 返回：{ isExpired: boolean, message: string, shouldWarn: boolean }
        //
        // 處理策略：
        // - 過期 < 1小時：警告「輕微過期，立即執行」
        // - 過期 > 1小時：警告「嚴重過期，請檢查時間設定」
        // - 跨日發文：提醒「跨日發文，請確認是否符合預期」
    }

    displayExecutionSummary(filePlansDict) {
        // 顯示執行計劃摘要：檔案數、時間安排、預期等待
    }

    async waitForScheduledTime(targetTime) {
        // 等待到指定時間，顯示倒數計時進度 (每分鐘更新)
    }

    async waitForInterval(seconds) {
        // 等待發文間隔
    }

    async retryFailedPost(postItem) {
        // 失敗重試機制
    }
}
```

### 5. main.js - 主程式
**職責**: 程式入口、流程協調、錯誤處理、用量統計
```javascript
async function main() {
    // 1. 載入配置
    // 2. 基礎配置驗證 (config.validateConfig())
    // 3. 初始化客戶端
    // 4. Token 有效性檢查和狀態顯示
    // 5. 顯示 CLI 啟動資訊（Token 剩餘天數等）
    // 6. 掃描 posts/ 目錄
    // 7. 解析檔案（保持檔案分組）
    // 8. 檢查時間有效性，標記過期檔案
    // 9. 顯示執行計劃摘要
    // 10. 檔案排序（有時間按時間，無時間按檔名字母順序）
    // 11. 按檔案順序執行發文（含等待進度顯示）
    // 12. 顯示 Session API 用量統計
    // 13. 處理已發文檔案
    // 14. 記錄日誌
    // 15. 程式結束
}
```

### 執行模式設計
**按需執行**: 每次運行 `node main.js` 處理當前所有檔案後結束
- **無狀態恢復**: 每次執行都是全新開始，無需處理中斷恢復
- **無重複發文**: 檔案處理策略確保同一檔案不會重複執行
- **簡化錯誤處理**: 失敗重試在單次執行內完成，無跨執行狀態問題

## 技術架構說明

### Node.js + Threads API 架構選擇理由

**背景**: 基於 Phase 20 成功驗證的 Threads API 整合經驗

**技術棧選擇**:
1. **Node.js**: 與 Phase 20 技術棧一致，Meta 官方範例支援
2. **axios**: HTTP 請求處理，替代 Python requests
3. **Threads Graph API v1.0**: 使用 Phase 20 驗證的兩步驟發文流程
4. **winston**: 日誌系統，提供結構化日誌記錄

**架構優勢**:
1. **技術連續性**: 直接繼承 Phase 20 的 Token 和 API 使用經驗
2. **生態系統**: Node.js 豐富的 CSV/JSON 處理庫
3. **維護性**: 與 Phase 20 同技術棧，降低維護複雜度
4. **擴展性**: 易於整合其他 Meta 平台 API

## 資料流程

### 輸入處理流程
```
檔案掃描 → 格式判斷 → 資料解析 → 格式驗證 → 統一資料結構
```

### 發文執行流程
```
時間檢查 → 圖片上傳 → 建立容器 → 發布內容 → 狀態記錄 → 錯誤處理
```

### Threads API 發文流程

#### 單則貼文流程
```
第一步：createContainer (建立貼文容器) →
第二步：publishContainer (發布貼文) →
獲取 Thread ID → 完成記錄
```

#### 連續發文流程 (自動串接)
```
檔案內容解析 → 識別多則貼文 →

第一則貼文：
createContainer (正常參數) → publishContainer → 獲取 threadId_1 →

第二則貼文：
createContainer (加入 reply_to_id: threadId_1) → publishContainer → 獲取 threadId_2 →

第三則貼文：
createContainer (加入 reply_to_id: threadId_2) → publishContainer → 獲取 threadId_3 →
...依此類推

串接邏輯：
- 系統自動判斷：一個檔案多筆資料 = 連續發文
- 用戶無需填寫額外欄位，系統自動處理 reply_to_id 參數
- 錯誤容錯：中間某則失敗時，後續改為獨立發文避免整串中斷
```

## 技術規範

### 依賴套件 (package.json)
```json
{
  "dependencies": {
    "axios": "^1.6.0",           // HTTP 請求客戶端
    "csv-parser": "^3.0.0",      // CSV 檔案解析
    "js-yaml": "^4.1.0",         // YAML 配置檔案處理
    "moment-timezone": "^0.5.0", // 時區和時間處理
    "dotenv": "^16.0.0",         // 環境變數管理
    "winston": "^3.10.0",        // 結構化日誌系統
    "form-data": "^4.0.0",       // 圖片上傳用多部分表單資料
    "mime-types": "^2.1.0"       // 圖片類型檢測
  },
  "devDependencies": {
    "jest": "^29.0.0",           // 單元測試框架
    "nodemon": "^3.0.0",         // 開發時自動重啟
    "prettier": "^3.0.0"         // 代碼格式化
  },
  "optionalDependencies": {
    "aws-sdk": "^2.1400.0",      // AWS S3 上傳服務 (可選)
    "cloudinary": "^1.40.0"      // Cloudinary 上傳服務 (可選)
  }
}
```

### 配置檔案
詳細配置請參考根目錄的 [`config.yaml`](../config.yaml)，主要包含：
- **輸入格式**: CSV/JSON 選擇和檔案路徑設定
- **發文參數**: 發文間隔、時區設定
- **API 設定**: Threads API 端點、重試機制
- **日誌管理**: 等級設定、檔案保留策略
- **檔案處理**: 發文後處理和備份策略
- **內容限制**: 圖片大小、支援格式、字符限制

### 環境變數
環境變數設定請參考根目錄的 [`.env.example`](../.env.example)，主要包含：
- **API Token**: Threads API 認證憑證設定
- **系統環境**: 運行環境和日誌等級設定
- **檔案路徑**: Token 檔案路徑等可選配置

### Token 檔案格式規範 (Phase 20 相容性)
Phase 20 產出的 `token.json` 檔案格式：
```json
{
  "access_token": "THAAZA43eA...",    // 必要欄位: Threads API 存取憑證
  "token_type": "bearer",             // Token 類型
  "expires_in": 5102079,              // 必要欄位: Token 有效期 (秒)
  "created_at": "2025-09-26T01:23:57.982Z",  // 必要欄位: 建立時間 (ISO 8601)
  "scopes": [                         // API 權限範圍
    "threads_basic",
    "threads_content_publish",
    "threads_delete",
    // ... 其他權限
  ]
}
```

**Token 載入邏輯**:
1. **THREADS_ACCESS_TOKEN**: Threads API 存取憑證
2. **TOKEN_EXPIRES_IN**: Token 有效期 (秒數)
3. **TOKEN_CREATED_AT**: Token 建立時間 (ISO 8601 格式)

**驗證流程**:
1. **環境變數檢查**: 確認必要環境變數存在
2. **有效期計算**: `created_at + expires_in 秒 = 過期時間`
3. **過期警告**: 剩餘天數少於 config.yaml 設定值時發出警告

### 日誌格式 (winston - 基於 Phase 19 格式)
```
[2024-01-01 12:00:01] [INFO] [main] 掃描到 3 個檔案待處理
[2024-01-01 12:00:02] [INFO] [main] Token 剩餘有效期：45 天
[2024-01-01 12:00:03] [WARN] [scheduler] crypto_news.csv 時間已過期，立即執行
[2024-01-01 12:00:05] [INFO] [threadsClient] 貼文發布成功 - Thread ID: 17841400027244616
[2024-01-01 12:05:00] [INFO] [main] Session API 用量: 15 calls
```

**日誌等級說明**:
- `info`: 正常操作、API 成功回應、用量統計、等待進度更新
- `warn`: 可恢復問題（如圖片失敗改純文字、時間過期但繼續執行）
- `error`: API 錯誤和重試操作

## 錯誤處理策略

### API 錯誤處理
- **Rate Limit**: 遵循 Threads API 限制，適當重試
- **401 認證錯誤**: 停止執行，檢查 Token 有效性
- **400 請求錯誤**: 記錄詳細錯誤，跳過該項目
- **500 伺服器錯誤**: 重試 3 次後放棄

### 檔案處理錯誤
- **檔案不存在**: 記錄錯誤，繼續處理其他檔案
- **格式錯誤**: 詳細錯誤日誌，跳過該檔案
- **資料驗證失敗**: 記錄具體錯誤位置和內容

### 圖片處理錯誤
- **檔案不存在**: 以純文字方式發文
- **格式不支援**: 記錄警告，忽略圖片
- **上傳失敗**: 重試 2 次後以純文字發文

## 效能考量

### 記憶體使用
- 逐檔案處理，避免大量檔案同時載入記憶體
- 圖片檔案處理後立即釋放緩存

### API 配額管理
- 遵循 Threads API Rate Limiting
- 實施指數退避重試策略
- 監控和記錄 API 使用量

### 並發處理
- MVP 階段採用序列處理
- 不考慮非同步處理（Rate Limit 限制問題）

## 測試策略

### 單元測試 (Jest)
- 各模組獨立測試
- Mock Threads API 回應
- 邊界條件和錯誤情境測試

### 整合測試
- 端到端流程測試
- 實際 API 呼叫測試 (使用測試 Token)
- 檔案處理流程驗證

### 手動測試
- 不同檔案格式驗證
- 排程時間準確性測試
- 日誌記錄完整性檢查
- 錯誤恢復機制驗證

## 安全性考量

### Token 安全
- Token 檔案權限控制 (600)
- 環境變數優先於檔案存儲
- 生產環境禁用 Token 檔案記錄

### 輸入驗證
- 嚴格驗證檔案格式和內容
- 圖片檔案類型和大小限制
- 檔案路徑基本檢查（防止明顯錯誤路徑）

### 日誌安全
- 避免記錄敏感信息 (Token, 完整錯誤詳情)
- 日誌檔案權限控制
- 定期清理舊日誌檔案

---

**備註**: 此技術規格基於 Phase 19 架構思路並適配 Node.js + Threads API，會隨開發過程調整和完善。