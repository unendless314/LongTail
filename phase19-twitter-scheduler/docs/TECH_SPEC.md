# 技術規格文檔 - Twitter 自動排程發文系統

## 專案架構

### 資料夾結構
```
phase19-twitter-scheduler/
├── README.md                 # 技術文檔
├── PRD.md                   # 產品需求文檔
├── example.md               # 完整代碼範例
├── .env.example             # 環境變數範本
├── .env                     # 實際環境變數 (git ignore)
├── .gitignore              # Git 忽略檔案
├── requirements.txt         # Python 依賴套件
├── config.yaml             # 系統配置檔案
├── main.py                 # 主程式入口
├── src/                    # 核心程式碼
│   ├── __init__.py
│   ├── config.py           # 配置管理
│   ├── twitter_client.py   # Twitter API 客戶端
│   ├── file_parser.py      # CSV/JSON 檔案解析
│   └── scheduler.py        # 排程邏輯
├── posts/                  # 發文內容檔案
│   ├── csv/
│   │   ├── crypto_news.csv
│   │   └── market_update.csv
│   └── json/
│       ├── project_update.json
│       └── analysis.json
├── images/                 # 圖片資源
├── logs/                   # 執行日誌 (按日期分檔，自動清理)
│   ├── 2024-01-01.log
│   ├── 2024-01-02.log
│   └── ... (僅保留最近7天)
├── processed/              # 已處理檔案備份 (可選，混合存放)
└── tests/                  # 測試檔案 (未來)
    ├── __init__.py
    ├── test_parser.py
    └── test_client.py
```

## 核心模組設計

### 1. config.py - 配置管理
**職責**: 環境變數載入、API 憑證管理
```python
class Config:
    def __init__(self):
        self.client_id = os.getenv('CLIENT_ID')
        self.client_secret = os.getenv('CLIENT_SECRET')
        self.access_token = os.getenv('ACCESS_TOKEN')
        self.refresh_token = os.getenv('REFRESH_TOKEN')
        # ...

    def validate_credentials(self):
        # 檢查必要 OAuth 2.0 憑證是否存在
```

### 2. twitter_client.py - API 客戶端
**職責**: Twitter API 操作、圖片上傳、Thread 發文、用量統計
**技術選擇**: 混合架構 - tweepy.Client (v2 推文) + requests (v2 媒體上傳)
```python
class TwitterClient:
    def __init__(self, config):
        # 初始化 OAuth 2.0 認證
        self.client = tweepy.Client(oauth2_config)  # v2 推文發布
        self.session = requests.Session()  # v2 媒體上傳 REST API
        self.session_api_calls = 0  # Session 級別用量統計

    def post_single_tweet(self, content, image_path=None):
        # 單則推文發布，使用 tweepy.Client.create_tweet
        # 成功後更新 self.session_api_calls += 1

    def post_thread(self, tweet_data_list):
        # Thread 連續發文，使用 tweepy.Client
        # 每則推文成功後更新計數器

    def upload_media(self, image_path):
        # 使用 requests 直接呼叫 /2/media/upload REST API
        # 返回 media_id 供推文使用

    def get_session_usage(self):
        # 返回本次執行的 API 用量統計
        # 包含已用次數和預估剩餘配額
```

### 3. file_parser.py - 檔案解析
**職責**: CSV/JSON 檔案讀取、格式驗證、資料轉換
```python
class FileParser:
    def parse_csv(self, file_path):
        # CSV 檔案解析
        # 返回統一格式的資料結構

    def parse_json(self, file_path):
        # JSON 檔案解析
        # 返回統一格式的資料結構

    def validate_data(self, data):
        # 資料格式驗證
```

### 4. scheduler.py - 發文執行邏輯
**職責**: 時間管理、檔案排序、順序發文、錯誤重試、用戶體驗
```python
class PostExecutor:
    def __init__(self, twitter_client):
        self.client = twitter_client

    def execute_file_plans(self, file_plans_dict):
        # 按檔案分組執行所有發文計劃
        # 排序邏輯：所有檔案統一按執行時間排序（無時間視為立即執行）

    def execute_single_file_plan(self, file_path, posts_list):
        # 執行單個檔案的發文計劃

    def sort_files_by_priority(self, file_plans_dict):
        # 檔案排序：統一按執行時間排序
        # 無時間檔案視為「立即執行」(當前時間)，按檔名排在最前面

    def check_time_validity(self, target_time):
        # 檢查指定時間是否已過期，返回狀態和警告訊息

    def display_execution_summary(self, file_plans_dict):
        # 顯示執行計劃摘要：檔案數、時間安排、預期等待

    def wait_for_scheduled_time(self, target_time):
        # 等待到指定時間，顯示倒數計時進度 (每分鐘更新)

    def wait_for_interval(self, seconds):
        # 等待發文間隔

    def retry_failed_post(self, post_item):
        # 失敗重試機制
```

### 5. main.py - 主程式
**職責**: 程式入口、流程協調、錯誤處理、用量統計
```python
def main():
    # 1. 載入配置
    # 2. 初始化客戶端
    # 3. 掃描 posts/ 目錄
    # 4. 解析檔案（保持檔案分組）
    # 5. 檢查時間有效性，標記過期檔案
    # 6. 顯示執行計劃摘要
    # 7. 檔案排序（有時間按時間，無時間按檔名字母順序）
    # 8. 按檔案順序執行發文（含等待進度顯示）
    # 9. 顯示 Session API 用量統計
    # 10. 處理已發文檔案
    # 11. 記錄日誌
    # 12. 程式結束
```

### 執行模式設計
**按需執行**: 每次運行 `python3 main.py` 處理當前所有檔案後結束
- **無狀態恢復**: 每次執行都是全新開始，無需處理中斷恢復
- **無重複發文**: 檔案處理策略確保同一檔案不會重複執行
- **簡化錯誤處理**: 失敗重試在單次執行內完成，無跨執行狀態問題

## 技術架構說明

### 混合 API 架構選擇理由

**背景**: 2025年3月 Twitter v1.1 媒體端點已淘汰，但 tweepy 4.14 尚未提供原生 v2 媒體上傳支援

**解決方案**: tweepy.Client (v2 推文) + requests 直接呼叫 (v2 媒體 REST API)

**選擇理由**:
1. **技術現實**: tweepy 4.14 無 `Client.media_upload()` 方法
2. **功能完整**: 保持媒體上傳功能，避免功能缺失
3. **架構統一**: 全面使用 OAuth 2.0 + v2 API 端點
4. **維護性**: requests 庫穩定，直接 REST API 呼叫可控

## 資料流程

### 輸入處理流程
```
檔案掃描 → 格式判斷 → 資料解析 → 格式驗證 → 統一資料結構
```

### 發文執行流程
```
時間檢查 → 圖片上傳 → 推文發布 → 狀態記錄 → 錯誤處理
```

### Thread 處理流程
```
第一則推文 → 獲取 Tweet ID → 回覆發文 → 鏈接建立 → 完成記錄
```

## 技術規範

### 依賴套件
```txt
tweepy>=4.14.0       # v2 推文發布
requests>=2.31.0     # v2 媒體上傳 REST API
python-dotenv>=1.0.0 # 環境變數管理
pandas>=2.0.0        # CSV 處理
PyYAML>=6.0.0        # 配置檔案處理
pytz>=2023.3         # 時區處理
```

### 配置檔案
詳細配置請參考 `config.yaml.example`，主要包含：

- **輸入格式**: CSV/JSON 選擇
- **路徑設定**: 各目錄位置可配置
- **發文參數**: 推文間隔、時區設定
- **API 設定**: 重試機制、超時設定
- **日誌管理**: 等級、按日期分檔、自動清理
- **檔案處理**: 發文後處理策略

### 環境變數
```env
# X API OAuth 2.0 憑證
CLIENT_ID=your_client_id_here
CLIENT_SECRET=your_client_secret_here
ACCESS_TOKEN=your_oauth2_access_token_here
REFRESH_TOKEN=your_refresh_token_here
```

### 日誌格式
```
[YYYY-MM-DD HH:MM:SS] [LEVEL] [模組] 訊息內容
[2024-01-01 10:00:01] [INFO] [main] 掃描到 3 個檔案待處理
[2024-01-01 10:00:02] [WARNING] [scheduler] file1.csv 時間已過期 (09:00)，立即執行
[2024-01-01 10:00:03] [INFO] [scheduler] file2.csv 等待至 11:00 發文 (還需 59分57秒)
[2024-01-01 10:01:03] [INFO] [scheduler] file2.csv 等待進度更新 (還需 58分57秒)
[2024-01-01 10:00:04] [INFO] [twitter_client] 推文 API 回應成功: ID 1234567890
[2024-01-01 10:00:05] [ERROR] [twitter_client] API 錯誤 429: 速率限制
[2024-01-01 10:05:00] [INFO] [main] Session API 用量: 15 calls
```

**日誌等級說明**:
- `INFO`: 正常操作、API 成功回應、用量統計、等待進度更新
- `WARNING`: 可恢復問題（如圖片失敗改純文字、時間過期但繼續執行）
- `ERROR`: API 錯誤和重試操作

## 錯誤處理策略

### API 錯誤處理
- **429 速率限制**: 等待後重試
- **401 認證錯誤**: 停止執行，要求檢查憑證
- **403 權限錯誤**: 記錄錯誤，跳過該項目
- **500 伺服器錯誤**: 重試 3 次後放棄

### 檔案處理錯誤
- **檔案不存在**: 記錄錯誤，繼續處理其他檔案
- **格式錯誤**: 詳細錯誤日誌，跳過該檔案
- **資料驗證失敗**: 記錄具體錯誤位置

### 圖片處理錯誤
- **檔案不存在**: 以純文字方式發文
- **格式不支援**: 記錄警告，忽略圖片
- **上傳失敗**: 重試 2 次後以純文字發文

## 效能考量

### 記憶體使用
- 逐檔案處理，避免大量檔案同時載入
- 圖片檔案即時上傳後釋放記憶體

### API 配額管理
- 遵循 Twitter API 速率限制
- API 錯誤時適當重試和等待

### 並發處理
- MVP 階段採用序列處理
- 不考慮非同步處理（Rate Limit 限制問題）

## 測試策略

### 單元測試
- 各模組獨立測試
- Mock Twitter API 回應
- 邊界條件測試

### 整合測試
- 端到端流程測試
- 實際 API 呼叫測試 (使用測試帳號)
- 錯誤情境模擬

### 手動測試
- 不同檔案格式驗證
- 排程時間準確性
- 日誌記錄完整性

---

**備註**: 此技術規格會隨開發過程調整和完善，保持文檔與實作同步更新。