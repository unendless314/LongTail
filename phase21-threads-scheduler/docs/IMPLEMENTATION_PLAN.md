# Phase 21 - Threads 自動排程發文系統 Implementation Plan

## 專案概述

基於完成的產品需求文檔 (PRD) 和技術規格 (TECH_SPEC)，本實施計劃將 Threads 自動排程發文系統分為 8 個開發階段，預估總開發時間為 **6.0 工作天**。

## 前置條件

### 已完成項目 ✅
- ✅ 產品需求文檔 (PRD.md) - 功能規範完整
- ✅ 技術規格文檔 (TECH_SPEC.md) - 模組設計明確
- ✅ 已知問題文檔 (KNOWN_ISSUES.md) - 風險評估完成
- ✅ 配置檔案 (config.yaml) - 參數設定就緒
- ✅ 環境變數範本 (.env.example) - Token 管理方案確定

### 外部依賴
- **Phase 20 Token**: 需要提供有效的環境變數格式 Token
  - `THREADS_ACCESS_TOKEN=THAAZA43eA...`
  - `TOKEN_EXPIRES_IN=5102079`
  - `TOKEN_CREATED_AT=2025-09-26T01:23:57.982Z`

## 開發階段規劃

### **Phase 1: 專案骨架確認與調整**
**時間估算**: 0.5 天
**負責模組**: 基礎設施

#### 主要任務
1. **Node.js 專案確認**
   - 檢查並調整現有 `package.json`
   - 安裝核心依賴：`axios`, `winston`, `csv-parser`, `js-yaml`, `dotenv`, `moment-timezone`

2. **資料夾結構確認**
   - 確認現有目錄結構完整性
   - 按需建立缺失的子目錄：
   ```
   phase21-threads-scheduler/
   ├── src/ (待建立)
   ├── posts/
   │   ├── csv/ (待建立)
   │   └── json/ (待建立)
   ├── images/
   ├── logs/
   └── processed/
   ```

3. **配置檔案確認**
   - 確認 `config.yaml` 內容完整 (已完成基礎版本)
   - 根據 `.env.example` 建立 `.env` 檔案
   - 檢查 `.gitignore` Token 安全設定

#### 完成標準
- [ ] 專案結構確認完整
- [ ] 所有依賴正確安裝
- [ ] 配置檔案準備就緒
- [ ] Git 安全設定確認

---

### **Phase 2: 配置管理模組**
**時間估算**: 0.5 天
**負責模組**: `src/config.js`

#### 主要任務
1. **環境變數載入**
   - 實作 `loadThreadsToken()` 方法
   - 支援 `THREADS_ACCESS_TOKEN`, `TOKEN_EXPIRES_IN`, `TOKEN_CREATED_AT`
   - Token 有效期計算和警告機制

2. **YAML 配置解析**
   - 實作 `loadYamlConfig()` 方法
   - 配置驗證和預設值處理

3. **設定驗證**
   - 實作 `validateConfig()` 方法
   - 檢查必要欄位和格式正確性

#### 技術規範
```javascript
class Config {
    constructor() {
        this.accessToken = this.loadThreadsToken();
        this.settings = this.loadYamlConfig();
        this.nodeEnv = process.env.NODE_ENV || 'development';
    }
    // 按照 TECH_SPEC.md 規範實作...
}
```

#### 完成標準
- [ ] Token 載入邏輯完成
- [ ] 配置驗證機制運作正常
- [ ] 過期警告功能測試通過

---

### **Phase 3: API 客戶端模組**
**時間估算**: 1 天
**負責模組**: `src/threadsClient.js`

#### 主要任務
1. **基礎 API 封裝**
   - 實作 `buildGraphAPIURL()` 方法
   - HTTP 請求錯誤處理和重試機制
   - API 用量統計 (`sessionApiCalls`)

2. **Threads 發文流程**
   - 實作 `postSingleThread(content, imagePath, replyToId)` 方法
   - 兩步驟流程：`createContainer` → `publishContainer`
   - 支援連續發文的 `reply_to_id` 參數

3. **圖片處理邏輯**
   - 實作 `uploadMedia(imagePath)` 方法
   - 降級處理：返回明確錯誤和 `fallbackToText: true`
   - 檔案存在性和格式驗證

4. **Token 管理**
   - 實作 `validateToken()` 方法
   - Token 有效性檢查
   - 剩餘有效期計算

#### 技術規範
```javascript
class ThreadsClient {
    constructor(config) {
        this.accessToken = config.accessToken;
        this.baseUrl = 'https://graph.threads.net/v1.0';
        this.sessionApiCalls = 0;
    }
    // 按照 TECH_SPEC.md 規範實作...
}
```

#### 完成標準
- [ ] 發文流程完整實作
- [ ] 圖片降級處理正確運作
- [ ] 重試機制和錯誤處理完善
- [ ] API 用量統計準確

---

### **Phase 4: 檔案解析模組**
**時間估算**: 0.5 天
**負責模組**: `src/fileParser.js`

#### 主要任務
1. **CSV 檔案解析**
   - 實作 `parseCsv(filePath)` 方法
   - 使用 `csv-parser` 處理 CSV 格式
   - 支援 `content, image, time` 欄位

2. **JSON 檔案解析**
   - 實作 `parseJson(filePath)` 方法
   - JSON 格式驗證和錯誤處理

3. **資料格式統一**
   - 實作 `validateData(data)` 方法
   - 統一資料結構：`{ content, image, time }`
   - 必要欄位檢查和內容驗證

#### 技術規範
```javascript
class FileParser {
    async parseCsv(filePath) { /* CSV 解析邏輯 */ }
    async parseJson(filePath) { /* JSON 解析邏輯 */ }
    validateData(data) { /* 資料驗證邏輯 */ }
}
```

#### 完成標準
- [ ] CSV 和 JSON 解析功能正常
- [ ] 資料格式驗證完整
- [ ] 錯誤處理和日誌記錄完善

---

### **Phase 5: 排程邏輯模組** ⚠️
**時間估算**: 1.5 天 (複雜度最高)
**負責模組**: `src/scheduler.js`

#### 主要任務
1. **檔案排序邏輯**
   - 實作 `sortFilesByPriority()` 檔案排序邏輯
   - 處理檔案優先順序計算

2. **時間排程處理**
   - 實作 `checkTimeValidity()` 時間檢查
   - 過期時間警告但不阻止執行
   - 跨日發文檢測和提醒

3. **連續發文邏輯**
   - 實作 `executeSingleFilePlan()` 單檔執行
   - Thread 串接：第一則正常發文，後續使用 `reply_to_id`
   - 錯誤容錯：失敗時改為獨立發文

4. **邊界情況處理**
   - 第一則無時間，後續有時間
   - 全部有時間但跨日
   - 混合過期時間處理

5. **用戶體驗**
   - 實作 `displayExecutionSummary()` 執行摘要
   - 實作 `waitForScheduledTime()` 等待進度顯示
   - 每分鐘更新倒數時間

#### 技術規範
```javascript
class PostExecutor {
    constructor(threadsClient) {
        this.client = threadsClient;
        this.logger = winston.createLogger(/* 配置 */);
    }
    // 按照 TECH_SPEC.md 詳細規範實作...
}
```

#### 完成標準
- [ ] 檔案排序邏輯正確
- [ ] 時間排程各種情況處理完善
- [ ] 連續發文串接功能正常
- [ ] 邊界情況測試通過
- [ ] 用戶體驗良好（進度提示）

---

### **Phase 6: 主程式協調**
**時間估算**: 0.5 天
**負責模組**: `main.js`

#### 主要任務
1. **流程協調**
   - 整合所有模組
   - 實作檔案掃描邏輯 (掃描 `posts/csv/` 和 `posts/json/` 目錄)
   - 實作完整的執行流程 (15 步驟，參考 TECH_SPEC.md)

2. **日誌系統**
   - Winston 日誌初始化
   - 按日期分檔和自動清理
   - 日誌等級和格式設定

3. **全域錯誤處理**
   - 未捕獲異常處理
   - 優雅退出機制
   - 執行統計輸出

#### 執行流程
```javascript
async function main() {
    // 1. 載入配置
    // 2. 基礎配置驗證
    // 3. 初始化客戶端
    // 4. Token 有效性檢查
    // 5. 顯示 CLI 啟動資訊
    // 6-15. 按照 TECH_SPEC.md 規範...
}
```

#### 完成標準
- [ ] 所有模組整合成功
- [ ] 執行流程完整實作
- [ ] 日誌系統正常運作
- [ ] 錯誤處理機制完善

---

### **Phase 7: 整合測試**
**時間估算**: 1 天
**負責模組**: 系統整體驗證

#### 主要任務
1. **Jest 單元測試實作** (按照 TECH_SPEC.md 要求)
   - 撰寫 `tests/parser.test.js` - 檔案解析模組測試
   - 撰寫 `tests/client.test.js` - API 客戶端模組測試
   - 撰寫 `tests/scheduler.test.js` - 排程邏輯模組測試
   - Mock Threads API 回應進行單元測試
   - 確保各模組獨立測試覆蓋率

2. **測試資料準備**
   - 建立各種測試用 CSV/JSON 檔案
   - 準備測試圖片檔案
   - 設定測試環境變數

3. **整合測試**
   - 單則貼文測試
   - 連續發文 Thread 測試
   - 時間排程功能測試
   - 過期時間處理測試

4. **邊界情況驗證**
   - 第一則無時間，後續有時間
   - 全部有時間但跨日
   - 混合過期時間
   - 圖片降級處理

5. **錯誤處理驗證**
   - API 錯誤重試機制
   - 檔案格式錯誤處理
   - Token 過期處理
   - 網路中斷恢復

6. **日誌檢查**
   - 日誌格式正確性
   - 日誌等級適當性
   - 敏感資訊遮罩檢查

#### 測試用例範例
```csv
# test_immediate.csv - 立即執行
content,image,time
"立即發文測試","",""

# test_scheduled.csv - 排程測試
content,image,time
"排程發文第一則","test1.jpg","2025-01-01T14:00:00"
"排程發文第二則","","2025-01-01T14:05:00"

# test_mixed.csv - 混合情況
content,image,time
"立即發文","",""
"5分鐘後發文","test2.jpg","2025-01-01T14:05:00"
```

#### 完成標準
- [ ] Jest 單元測試全部撰寫完成且通過
- [ ] 各模組測試覆蓋率達到要求
- [ ] Mock API 測試驗證正確
- [ ] 所有核心功能整合測試通過
- [ ] 邊界情況處理正確
- [ ] 錯誤處理機制驗證完成
- [ ] 日誌輸出符合規範
- [ ] 效能表現符合預期

---

### **Phase 8: 文檔完善**
**時間估算**: 0.5 天
**負責模組**: 使用者文檔

#### 主要任務
1. **README.md 撰寫**
   - 專案介紹和功能概述
   - 安裝步驟和依賴說明
   - 快速開始指南

2. **使用指南**
   - 環境變數設定步驟
   - CSV/JSON 檔案格式說明
   - 常見使用情境範例

3. **疑難排解**
   - 常見錯誤和解決方案
   - Token 相關問題處理
   - 日誌檢查指南

4. **範例檔案**
   - 提供完整的使用範例
   - 不同情境的 CSV/JSON 範本

#### 文檔結構
```markdown
# README.md
- 專案介紹
- 快速開始
- 安裝說明
- 使用方法
- 檔案格式
- 疑難排解
- 貢獻指南
```

#### 完成標準
- [ ] README.md 完整且易懂
- [ ] 使用範例清楚明確
- [ ] 疑難排解涵蓋常見問題
- [ ] 範例檔案實用且正確

---

## 時程總覽

| 階段 | 任務 | 預估時間 | 累計時間 |
|------|------|----------|----------|
| Phase 1 | 專案骨架確認與調整 | 0.5 天 | 0.5 天 |
| Phase 2 | 配置管理模組 | 0.5 天 | 1.0 天 |
| Phase 3 | API 客戶端模組 | 1.0 天 | 2.0 天 |
| Phase 4 | 檔案解析模組 | 0.5 天 | 2.5 天 |
| Phase 5 | 排程邏輯模組 ⚠️ | 1.5 天 | 4.0 天 |
| Phase 6 | 主程式協調 | 0.5 天 | 4.5 天 |
| Phase 7 | 整合測試 | 1.0 天 | 5.5 天 |
| Phase 8 | 文檔完善 | 0.5 天 | 6.0 天 |

**總開發時間**: 6.0 天 (含測試和文檔)
**核心功能開發**: 4.5 天 (Phase 1-6)

## 建議執行策略

### **第一週 (Phase 1-4)**: 基礎模組開發
**時間**: 2.5 天
**目標**: 建立穩固的基礎架構
- 優先建立可測試的基礎模組
- 確保 Token 管理和 API 客戶端穩定
- 為複雜的排程邏輯做準備

### **第二週前半 (Phase 5-6)**: 核心邏輯實作
**時間**: 2 天
**目標**: 實現完整的排程發文功能
- 專注於排程邏輯的各種邊界情況
- 確保連續發文串接功能正確
- 整合所有模組形成完整系統

### **第二週後半 (Phase 7-8)**: 測試和完善
**時間**: 1.5 天
**目標**: 確保系統穩定可用
- 全面測試各種使用情境
- 完善文檔和使用指南
- 為產品發布做準備

## 風險評估和緩解

### **高風險項目**
1. **Phase 5 排程邏輯複雜度** ⚠️
   - **風險**: 邊界情況處理可能超出時間估算
   - **緩解**: 先實作基本情況，再逐步增加複雜處理
   - **應急**: 如超時可先發布基礎版本，複雜情況後續迭代

### **中風險項目**
2. **API 整合穩定性**
   - **風險**: Threads API 可能有未預期行為
   - **緩解**: 參考 Phase 20 驗證的 API 使用方式
   - **應急**: 加強錯誤處理和重試機制

3. **Token 管理相容性**
   - **風險**: 與 Phase 20 的 Token 格式整合問題
   - **緩解**: 嚴格按照實際 token.json 格式設計
   - **應急**: 提供手動 Token 轉換工具

### **依賴項目**
1. **Phase 20 Token 提供** (外部依賴)
   - 需要確保 Phase 20 能提供正確格式的環境變數
   - 建議提前協調 Token 導出功能

2. **開發環境設定**
   - 確保開發機器有穩定的網路連線
   - 準備有效的 Threads API 測試帳號

## 成功標準

### **技術成功標準**
- [ ] 所有模組按照 TECH_SPEC.md 規範實作完成
- [ ] 核心功能測試通過率 100%
- [ ] 邊界情況處理驗證完成
- [ ] 日誌系統符合 PRD.md 規範
- [ ] 錯誤處理機制健全

### **業務成功標準**
- [ ] 能夠成功發布單則貼文
- [ ] 連續發文自動串聯為 Thread
- [ ] 時間排程功能準確
- [ ] 圖片降級處理用戶體驗良好
- [ ] 過期時間處理符合預期

### **交付標準**
- [ ] 完整的可執行程式
- [ ] 清晰的使用文檔
- [ ] 測試用例和範例檔案
- [ ] 部署和設定指南

---

**備註**: 本實施計劃基於已完成的 PRD、TECH_SPEC 和 KNOWN_ISSUES 文檔制定，所有技術規範和功能需求均有明確定義，可直接進入開發階段。如需調整時程或優先順序，請與 PM 協調確認。
