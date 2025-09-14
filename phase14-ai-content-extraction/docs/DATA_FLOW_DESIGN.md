# Phase 14 資料處理流程設計

## 1. 整體資料流程

```mermaid
graph TD
    A[Database] --> B[URL Loader]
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
    K -->|No| M[Low Quality Logger]
    L --> N[Metadata Writer]
    N --> O[Success Logger]
    F --> P[Output Results]
    M --> P
    O --> P
```

## 2. 核心資料流程詳解

### 2.1 輸入階段
**主要資料來源**:
- **Database**: SQLite 資料庫中已篩選的相關 URL 清單

**處理邏輯**:
1. 從資料庫讀取 URL 記錄（包含標題、域名、相關性分數）
2. 驗證 URL 格式有效性
3. 檢查 URL 可訪問性（HTTP 狀態碼）
4. 過濾重複或無效的 URL

### 2.2 處理階段
**AI 內容抓取**:
1. **Gemini API 調用**: 使用 2.5 Flash 模型進行網頁內容抓取
2. **智能清洗**: AI 自動識別主要內容，移除廣告、導航等雜訊
3. **結構化輸出**: 要求 AI 產生 YAML frontmatter（摘要、關鍵詞等）+ Markdown 正文
4. **未來擴展**: 可增加「關聯主題」、「延伸思考」等更多元資料欄位

**品質評估**:
1. **內容有效性**: 檢查是否成功提取到主要內容（不以字數為準）
2. **結構完整性**: 檢查是否包含標題等基本結構
3. **雜訊比例**: 評估是否成功移除廣告、導航等無關內容
4. **格式正確性**: 驗證 YAML frontmatter + Markdown 格式正確

### 2.3 輸出階段
**檔案輸出**:
- **成功**: 產生結構化 Markdown 檔案（YAML frontmatter + 清洗後內容）
- **失敗**: CLI 顯示錯誤訊息 + 寫入月度錯誤日誌，不產生 Markdown 檔案

**錯誤日誌格式**:
```
2025-01-15T14:30:22Z | URL_ID:1247 | API_TIMEOUT | https://example.com/article | Gemini API request timeout after 120s
2025-01-15T14:31:05Z | URL_ID:1248 | INVALID_RESPONSE | https://another.com/news | AI response missing YAML frontmatter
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
    result: str                      # AI 分類結果：relevant、irrelevant、uncertain 或 error
    confidence: str                  # AI 分類置信度：high、medium、low 或 unknown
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
- **API 技術錯誤**: 網路超時、認證失敗、限制達到 → **值得重試**
- **內容品質問題**: AI 回覆品質差、格式錯誤 → **不重試，記錄為低品質結果**
- **URL 問題**: 無法訪問、404 錯誤 → **不重試，記錄為失敗**

### 4.2 重試策略（僅限技術錯誤）
```python
# 僅對以下錯誤進行重試
RETRY_WORTHY_ERRORS = [
    "API_RATE_LIMIT",     # 頻率限制
    "NETWORK_TIMEOUT",    # 網路超時
    "AUTH_FAILURE",       # 認證失敗
    "SERVER_ERROR_5XX"    # 服務器錯誤
]

# 不重試的情況
NO_RETRY_ERRORS = [
    "CONTENT_QUALITY_LOW",  # 內容品質差
    "INVALID_RESPONSE",     # 回覆格式錯誤
    "URL_INACCESSIBLE",     # URL 無法訪問
    "CONTENT_EXTRACTION_FAILED"  # AI 無法提取有效內容
]
```

### 4.3 成本控制原則
- **技術錯誤重試**: 最多 3 次，指數退避
- **品質問題不重試**: 記錄為低品質結果，避免燒錢
- **失敗分析**: 詳細記錄失敗類型，用於優化提示詞而非重試

## 5. 批量處理設計

### 5.1 並行處理
- **並行度控制**: 避免超出 API 頻率限制
- **資源管理**: 控制記憶體使用和網路連線數
- **進度追蹤**: 實時顯示處理進度和剩餘時間

### 5.2 檢查點機制
- **進度保存**: 定期保存處理進度，支援中斷恢復
- **增量處理**: 跳過已成功處理的 URL
- **結果累積**: 分批輸出結果，避免資料丟失

## 6. 品質監控流程

### 6.1 即時監控
- **處理速度**: 每秒處理的 URL 數量
- **成功率**: 即時計算成功處理的比例
- **API 使用**: 監控 API 調用次數和 token 消耗量

### 6.2 品質指標
- **內容完整性**: 抓取內容的完整程度
- **清洗效果**: 雜訊移除的效果評估
- **格式正確性**: Markdown 格式的正確性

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

**邏輯**: 成功就有檔案，失敗就 CLI 顯示錯誤 + 寫入月度日誌。

## 8. 效能考量

### 8.1 處理效能
- **目標速度**: 平均 30 秒/URL
- **併發限制**: 最多 5 個並行請求
- **記憶體限制**: 單次批量處理 < 500MB

### 8.2 成本控制
- **API 成本**: 監控 API 調用次數和 token 消耗量
- **頻率限制**: 遵守 Gemini API 的頻率限制
- **資源最佳化**: 快取常用配置，減少重複請求