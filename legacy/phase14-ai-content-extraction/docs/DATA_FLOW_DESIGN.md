# Phase 14 資料處理流程設計

## 1. 整體資料流程

```mermaid
graph TD
    Start[程式啟動] --> Config[Config Manager]
    Config --> Logging[統一日誌初始化]
    Logging --> A[Database]
    A --> B[URL Loader]
    B --> C[URL Validator]
    C --> D{URL Valid?}
    D -->|Yes| E[Gemini Client]
    D -->|No| F[Error Logger]
    E --> G{API Success?}
    G -->|No| H[Retry Logic]
    H --> E
    G -->|Yes| I[AI Content Extraction]
    I --> J[Quality Assessor]
    J --> K{Quality OK?}
    K -->|Yes| L[Markdown Writer]
    K -->|No| F
    L --> M[Output Results]
    F --> M

    Logging -.->|日誌輸出| N[Console/File Logs]
    B -.->|載入日誌| N
    E -.->|API 日誌| N
    F -.->|錯誤日誌| N
    L -.->|成功日誌| N
```

## 2. 核心資料流程詳解

### 2.1 系統初始化階段
**初始化順序**:
1. **配置載入**: ConfigManager 載入 .env 和 YAML 配置
2. **日誌初始化**: 統一設置所有模組的日誌配置
3. **模組初始化**: 各功能模組在統一日誌環境下啟動

**日誌配置特色**:
- **模組級日誌等級**: 不同模組可設定不同的日誌詳細程度
- **雙重輸出**: 同時支援控制台和檔案日誌輸出
- **配置化管理**: 透過 YAML 檔案統一管理日誌設定

### 2.2 輸入階段
**主要資料來源**:
- **Database**: SQLite 資料庫中已篩選的相關 URL 清單

**處理邏輯**:
1. **一次性查詢**：從資料庫讀取所有符合條件的 URL 記錄
2. **記憶體載入**：將 URL 列表載入記憶體（支援進度追蹤）
3. **基本驗證**：過濾明顯無效的 URL（格式錯誤等）
4. **去重處理**：移除重複的 URL（如果存在）

**日誌記錄**:
- 資料庫連接狀態和載入統計
- URL 驗證過程和過濾結果
- 載入進度和最終統計資料

### 2.3 處理階段
**AI 內容抓取**:
1. **Gemini API 調用**: 使用 2.5 Flash 模型進行網頁內容抓取
2. **智能清洗**: AI 自動識別主要內容，移除廣告、導航等雜訊
3. **結構化輸出**: 要求 AI 產生 YAML frontmatter（摘要、關鍵詞等）+ Markdown 正文
4. **未來擴展**: 可增加「關聯主題」、「延伸思考」等更多元資料欄位

**日誌記錄**:
- API 調用的成功/失敗狀態和響應時間
- 內容抓取的進度和結果品質
- 重試機制的觸發和結果記錄
- token 消耗和 API 成本統計

**品質評估（簡化）**:
1. **格式正確性**: 驗證 YAML frontmatter + Markdown 格式正確
2. **內容長度**: 基本內容長度檢查（> 100 字元）
3. **處理成功**: 能夠成功生成 Markdown 檔案

**進階品質分析（v1.2）**:
- 雜訊比例評估、結構完整性分析、內容語義分析等延後至未來版本

### 2.4 輸出階段
**檔案輸出**:
- **成功**: 產生結構化 Markdown 檔案（YAML frontmatter + 清洗後內容）
- **失敗**: CLI 顯示錯誤訊息 + 寫入月度錯誤日誌，不產生 Markdown 檔案

**日誌輸出**:
- 成功處理的檔案路徑和內容統計
- 失敗情況的詳細錯誤訊息
- 整體處理統計（成功率、平均時間等）

**錯誤日誌格式**:
```
2025-01-15T14:30:22Z | URL_ID:1247 | API_TIMEOUT | https://example.com/article | Gemini API request timeout after 120s
2025-01-15T14:31:05Z | URL_ID:1248 | INVALID_RESPONSE | https://another.com/news | AI response missing YAML frontmatter
2025-01-15T14:32:15Z | URL_ID:1249 | UNSUPPORTED_FILE_TYPE | https://podcast.com/episode.mp3 | Unsupported file type: .mp3
```

**輸出格式範例**:
```yaml
---
summary: "Bitcoin 突破歷史新高，達到 100,000 美元"
keywords: ["Bitcoin", "BTC", "100K", "歷史新高"]
related_topics: ["加密貨幣市場", "機構採用", "ETF 需求"]
---

# Bitcoin 達到歷史新高 $100,000

比特幣今日突破重要心理關卡，首次觸及 100,000 美元...

## 市場分析

機構投資者持續湧入...
```

## 3. 資料結構設計

### 3.1 輸入資料（來自 Phase 8 SQLite）
```python
class URLRecord:
    id: int
    url: str
    title: str
    published: Optional[datetime]    # 文章的發布時間
    result: str                      # AI 分類結果：relevant、irrelevant、uncertain、error
    confidence: str                  # AI 分類置信度：high、medium、low、unknown
```

### 3.2 輸出資料
```python
class ContentResult:
    url_id: int              # 對應 Phase 8 記錄 ID
    success: bool            # 處理是否成功
    content: str             # YAML frontmatter + Markdown 內容
    error_message: str       # 失敗時的錯誤訊息（可選）
```

## 4. 錯誤處理流程

### 4.1 錯誤分類
- **API 技術錯誤**: 網路超時、頻率限制、伺服器錯誤 → **值得重試**
- **內容品質問題**: AI 回覆品質差、格式錯誤 → **不重試，記錄為低品質結果**
- **URL 問題**: 無法訪問、404 錯誤 → **不重試，記錄為失敗**
- **認證問題**: API Key 錯誤、認證失敗 → **不重試，需人工介入**
- **檔案類型問題**: 音檔、視頻、壓縮檔等無法解析的檔案 → **不重試，記錄為 UNSUPPORTED_FILE_TYPE**

### 4.2 重試策略（僅限技術錯誤）
```python
# 僅對以下錯誤進行重試
RETRY_WORTHY_ERRORS = [
    "API_RATE_LIMIT",     # 頻率限制
    "NETWORK_TIMEOUT",    # 網路超時
    "SERVER_ERROR_5XX"    # 服務器錯誤
]

# 不重試的情況
NO_RETRY_ERRORS = [
    "CONTENT_QUALITY_LOW",       # 內容品質差
    "INVALID_RESPONSE",          # 回覆格式錯誤
    "URL_INACCESSIBLE",          # URL 無法訪問
    "UNSUPPORTED_FILE_TYPE",     # 不支援的檔案類型（音檔、視頻等）
    "CONTENT_EXTRACTION_FAILED"  # AI 無法提取有效內容
]
```

### 4.3 成本控制原則
- **技術錯誤重試**: 最多 3 次，指數退避
- **品質問題不重試**: 記錄為低品質結果，避免燒錢
- **失敗分析**: 詳細記錄失敗類型，用於優化提示詞而非重試

## 5. 批量處理設計

### 5.1 順序處理
- **簡化架構**: 逐一處理 URL，避免並行複雜度
- **API 安全**: 避免超出 Gemini API 頻率限制
- **進度追蹤**: CLI 即時顯示處理進度（X/Y 已完成）

### 5.2 統計和日誌
- **CLI 統計**: 處理完成後顯示成功率、總時間、平均時間等
- **錯誤日誌**: 單一月度錯誤日誌 `YYYY-MM-errors.log`
- **檢查點**: 跳過已存在的輸出檔案，支援中斷恢復

## 6. 品質監控流程

### 6.1 即時監控
- **處理進度**: CLI 顯示當前處理的 URL 編號和總數
- **成功率**: 即時計算成功處理的比例
- **API 使用**: 監控 API 調用次數

### 6.2 品質指標（簡化）
- **格式正確性**: YAML frontmatter 格式正確性（使用 python-frontmatter 驗證）
- **內容長度**: 基本的內容長度檢查（> 100 字元）
- **處理成功**: 能夠成功生成 Markdown 檔案

## 7. 檔案組織結構

### 7.1 輸出目錄結構
```
data/output/
├── markdown/           # 清洗後的 Markdown 檔案
│   ├── 001_Bitcoin_breaks_100K_milestone.md
│   ├── 002_New_DeFi_protocol_launches.md
│   └── ...
└── logs/              # 錯誤日誌（按月存儲）
    ├── 2025-01-errors.log
    ├── 2025-02-errors.log
    └── ...
```

### 7.2 檔案命名規則
- **Markdown 檔案**: `{url_id}_{title}.md`（ID + Phase 8 資料庫中的原始標題）
- **錯誤日誌**: `{YYYY-MM}-errors.log`（按月累計）

**標題處理**: 直接使用 Phase 8 資料庫的 `title` 欄位，僅處理檔案系統不允許的字元（/, \, :, *, ?, ", <, >, |）替換為底線。

**處理邏輯**: 成功就產生檔案，失敗就 CLI 顯示錯誤 + 寫入月度日誌。

## 8. 效能考量

### 8.1 處理效能
- **目標速度**: 平均 < 2 分鐘/URL（包含 API 調用和重試時間）
- **處理方式**: 順序處理，避免並行複雜度
- **記憶體使用**: 單次處理一個 URL，記憶體使用最小化

### 8.2 成本控制
- **API 成本**: 監控 API 調用次數和 token 消耗量
- **頻率限制**: 遵守 Gemini API 的頻率限制
- **資源最佳化**: 快取常用配置，減少重複請求