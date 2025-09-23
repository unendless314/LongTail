# Twitter 自動排程發文系統 - 代碼實作計畫

## 📋 專案概述

基於 TECH_SPEC.md、PRD.md、config.yaml、.env.example 和 example.md 文檔分析，制定完整的代碼實作計畫。

**執行模式**: 按需執行 (`python3 main.py` 處理所有檔案後結束)
**資料流程**: 檔案掃描 → 格式解析 → 時間排序 → 順序發文 → 檔案處理

## 🎯 核心架構設計

### 目錄結構
```
phase19-twitter-scheduler/
├── README.md                 # 技術文檔
├── PRD.md                   # 產品需求文檔
├── TECH_SPEC.md             # 技術規格文檔
├── IMPLEMENTATION_PLAN.md   # 代碼實作計畫 (本檔案)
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
│   └── json/
├── images/                 # 圖片資源
├── logs/                   # 執行日誌 (按日期分檔，自動清理)
├── processed/              # 已處理檔案備份
└── tests/                  # 測試檔案
    ├── __init__.py
    ├── test_parser.py
    └── test_client.py
```

## 📋 模組實作優先序

### Phase 1: 基礎架構 (1-2天)

#### 1.1 建立專案結構
- [ ] 創建所有必要目錄
- [ ] 設置 `.gitignore` 排除 `.env`, `logs/`, `processed/`
- [ ] 創建 `requirements.txt`

#### 1.2 config.py - 配置管理模組
```python
class Config:
    def __init__(self):
        # 載入 YAML 配置
        # 載入環境變數
        # 設置預設值

    def validate_credentials(self):
        # 檢查 Twitter API 憑證完整性

    def get_paths(self):
        # 返回所有路徑配置
```

**功能需求**:
- 載入 `config.yaml` 配置檔案 (包含 input_format 設定)
- 讀取環境變數 (CLIENT_ID, CLIENT_SECRET, ACCESS_TOKEN, REFRESH_TOKEN)
- 驗證必要憑證存在
- 提供路徑管理和格式過濾介面

### Phase 2: 檔案處理核心 (2-3天)

#### 2.1 file_parser.py - 檔案解析模組
```python
class FileParser:
    def parse_csv(self, file_path):
        # CSV 檔案解析，返回該檔案的推文列表

    def parse_json(self, file_path):
        # JSON 檔案解析，返回該檔案的推文列表

    def validate_data(self, data):
        # 驗證 content, image, time 欄位

    def scan_and_parse_all(self):
        # 掃描並解析所有檔案，依據 config.yaml 的 input_format 過濾檔案類型
        # 返回檔案分組結構
```

**檔案分組資料結構** (修正架構錯誤):
```python
{
    "file1.csv": [
        {
            "content": "推文內容1",
            "image": "圖片檔案路徑或空字串",
            "time": "ISO 8601 時間或空字串"
        },
        {
            "content": "推文內容2 (Thread)",
            "image": "",
            "time": ""
        }
    ],
    "file2.json": [
        {
            "content": "單則推文",
            "image": "image.jpg",
            "time": "2024-01-01T10:00:00"
        }
    ]
}
```

#### 2.2 scheduler.py - 時間管理邏輯 (修正檔案分組處理)
```python
class PostExecutor:
    def __init__(self, twitter_client, config):
        # 初始化執行器

    def execute_file_plans(self, file_plans_dict):
        # 按檔案分組執行，保持每個檔案的 Thread 完整性
        # 檔案間排序：統一按時間排序，無時間檔案視為「立即執行」排在最前面

    def execute_single_file_plan(self, file_path, posts_list):
        # 執行單個檔案的發文計劃 (可能是單則或 Thread)

    def is_thread(self, posts_list):
        # 判斷是否為 Thread (多則推文)

    def wait_for_scheduled_time(self, target_time):
        # 等待到指定時間，顯示倒數計時進度
        # 處理 config.yaml 的 posting.timezone 時區設定

    def check_time_validity(self, target_time):
        # 檢查指定時間是否已過期，考慮時區設定

    def display_execution_summary(self, file_plans_dict):
        # 顯示所有檔案的執行計劃摘要

    def wait_for_interval(self, seconds):
        # Thread 內推文間隔等待

    def retry_failed_post(self, post_item, max_retries=3):
        # 失敗重試機制
```

### Phase 3: Twitter API 整合 (3-4天)

#### 3.1 twitter_client.py - API 客戶端 (新增用量統計)
```python
class TwitterClient:
    def __init__(self, config):
        # 初始化 OAuth 2.0 認證 (含 media.write 範圍)
        # 設置 tweepy.Client (v2 統一接口)
        self.session_api_calls = 0  # Session 級別用量統計

    def post_single_tweet(self, content, image_path=None):
        # 單則推文發布，使用 v2 create_tweet
        # 成功後 self.session_api_calls += 1

    def post_thread(self, tweet_data_list):
        # Thread 連續發文，處理回覆鏈
        # 每則推文成功後更新計數器

    def upload_media(self, image_path):
        # 使用 requests 直接呼叫 /2/media/upload REST API，返回 media_id

    def get_session_usage(self):
        # 返回本次執行用量統計

    def validate_connection(self):
        # 測試 API 連接和憑證有效性
```

**關鍵技術點**:
- 混合架構：`tweepy.Client` (推文發布) + `requests` (媒體上傳 REST API)
- OAuth 2.0 認證，需要 `media.write` 範圍權限
- 媒體上傳使用 v2 端點：`/2/media/upload`，直接 REST API 呼叫
- Thread 實作：第一則推文獲取 ID，後續推文設置 `in_reply_to_tweet_id`
- 錯誤處理：429 (速率限制), 401 (認證), 403 (權限), 500 (伺服器)

### Phase 4: 主程式整合 (1-2天)

#### 4.1 main.py - 程式入口 (新增用戶體驗改進)
```python
def main():
    # 1. 載入配置和驗證憑證
    # 2. 初始化所有模組
    # 3. 掃描並解析所有檔案 (保持檔案分組)
    # 4. 檢查時間有效性，標記過期檔案
    # 5. 顯示執行計劃摘要 (檔案數量、時間安排、預期等待)
    # 6. 按檔案第一則推文時間排序檔案執行順序
    # 7. 按檔案為單位順序執行 (含等待進度顯示)
    # 8. 顯示 Session 用量統計
    # 9. 處理已發文檔案 (備份/刪除)
    # 10. 記錄完成日誌
```

**修正後執行流程**:
1. 配置載入與驗證
2. 檔案掃描與解析 (維持分組結構)
3. 時間有效性檢查與過期標記
4. 執行計劃摘要顯示 (重要的用戶體驗改進)
5. 檔案執行順序排序 (統一按執行時間排序，無時間視為立即執行)
6. 按檔案為單位執行發文 (含等待進度顯示)
7. 顯示 Session API 用量統計
8. 後處理與日誌記錄

**檔案排序邏輯** (統一定義):
- **排序原則**: 所有檔案統一按執行時間排序
- **有指定時間**: 按第一則推文的時間排序
- **無指定時間**: 視為「立即執行」(當前時間)，按檔案名稱字母順序排在最前面
- **最終順序**: 立即執行檔案(按檔名) → 未來時間檔案(按時間)

**時間處理邏輯**:
- **有指定時間且未過期**: 顯示等待時間，倒數計時到該時間再開始發文
- **有指定時間但已過期**: 記錄警告日誌，立即開始發文
- **無指定時間**: 立即開始，按 `post_interval` 間隔發文
- **用戶執行程式即表示準備發文，不因缺少時間而中斷**

**邊緣情況處理**:
- **全部檔案都過期**: 按原指定時間順序執行，保持用戶原本的邏輯意圖
  ```
  現在 12:00，檔案時間都過期：
  file1.csv (09:00) → file2.csv (10:00) → file3.csv (11:00)
  仍按 09:00 → 10:00 → 11:00 順序執行，全部立即開始
  ```

**用戶體驗改進**:
- **執行摘要**: 程式開始時顯示所有檔案的執行計劃
- **等待進度**: 等待期間每分鐘更新剩餘時間
- **過期警告**: 明確提示時間已過期但仍會執行

## 🔧 技術實作細節

### 依賴套件
```txt
tweepy>=4.14.0       # v2 推文發布
requests>=2.31.0     # v2 媒體上傳 REST API
python-dotenv>=1.0.0 # 環境變數管理
pandas>=2.0.0        # CSV 處理
PyYAML>=6.0.0        # 配置檔案處理
pytz>=2023.3         # 時區處理
```

### 環境變數配置
```env
# X API OAuth 2.0 憑證
CLIENT_ID=your_client_id_here
CLIENT_SECRET=your_client_secret_here
ACCESS_TOKEN=your_oauth2_access_token_here
REFRESH_TOKEN=your_refresh_token_here

# 日誌設定
LOG_LEVEL=INFO
```

### 關鍵技術決策

#### 混合 v2 API 架構
- **推文發布**: `tweepy.Client` 處理 v2 create_tweet
- **媒體上傳**: `requests` 直接呼叫 v2 REST API
- **OAuth 2.0**: 現代化認證方式，支援 `media.write` 範圍

#### Thread 處理邏輯
- 檢測條件：單檔案多筆資料 = Thread
- 實作方式：第一則正常發文 → 取得 tweet_id → 後續推文設置 reply_to
- 間隔控制：Thread 內推文遵循 `post_interval` 設定

#### 錯誤處理策略
- **API 錯誤**：按錯誤類型分別處理 (重試/跳過/停止)
- **檔案錯誤**：記錄詳細錯誤，繼續處理其他檔案
- **圖片錯誤**：降級為純文字發文，記錄警告

#### 日誌系統
```
格式: [YYYY-MM-DD HH:MM:SS] [LEVEL] [模組] 訊息內容
檔案: logs/YYYY-MM-DD.log
清理: 自動保留 7 天
分級: INFO/WARNING/ERROR
```

## 🚦 測試驗證計畫

### 單元測試
- [ ] **config.py**: 配置載入、憑證驗證
- [ ] **file_parser.py**: CSV/JSON 解析、資料驗證
- [ ] **scheduler.py**: 時間解析、間隔計算
- [ ] **twitter_client.py**: API 呼叫模擬、錯誤處理

### 整合測試
- [ ] **端到端流程**: 檔案掃描 → 解析 → 發文 → 用量統計 → 後處理
- [ ] **實際 API 測試**: 使用測試帳號驗證發文功能
- [ ] **Thread 驗證**: 檢查推文回覆鏈正確性
- [ ] **錯誤恢復**: 模擬網路異常、API 限制等情境
- [ ] **用量統計準確性**: 驗證 API 呼叫計數正確

### 手動驗證
- [ ] **混合格式處理**: CSV + JSON 檔案同時存在
- [ ] **圖片上傳功能**: 不同格式圖片測試
- [ ] **時間排程**: 指定時間 vs 無時間立即發文
- [ ] **過期時間處理**: 指定過去時間的檔案正確警告並立即執行
- [ ] **全部過期情況**: 所有檔案都過期時按原指定時間順序執行
- [ ] **時區處理**: 確認 posting.timezone 設定正確影響時間判斷
- [ ] **等待進度顯示**: 長時間等待時每分鐘更新剩餘時間
- [ ] **執行計劃摘要**: 程式開始時清楚顯示所有檔案執行安排
- [ ] **用量摘要顯示**: 程式結束時正確顯示統計
- [ ] **平台確認**: Twitter 平台實際呈現效果

## ⚡ 風險評估與緩解

### 高風險項目

#### 1. Twitter API 限制
**風險**: Free Tier 500 posts/month 配額限制
**緩解**:
- Session 級別 API 用量統計 (本次執行呼叫次數)
- 程式結束時顯示用量摘要和預估剩餘配額
- 基本 API 錯誤處理 (429 速率限制)
- 詳細錯誤日誌協助用戶理解限制

#### 2. 混合架構複雜度
**風險**: tweepy + requests 雙介面整合可能出錯
**緩解**:
- 詳細錯誤日誌分別記錄兩種 API 呼叫
- 提供連接測試功能
- 完善技術文檔說明

#### 3. Thread 鏈接失敗
**風險**: reply_to 邏輯錯誤導致 Thread 斷裂
**緩解**:
- 每步驗證 tweet_id 有效性
- Thread 失敗時提供降級方案
- 詳細 Thread 執行日誌

### 中風險項目

#### 4. 檔案格式錯誤
**風險**: 使用者提供錯誤格式檔案
**緩解**:
- 嚴格資料驗證
- 詳細錯誤位置提示
- 範例檔案提供

#### 5. 圖片處理失敗
**風險**: 圖片檔案不存在或格式不支援
**緩解**:
- 圖片存在性檢查
- 自動降級為純文字發文
- 支援常見圖片格式檢測

## 📅 開發時程建議 (修正時程估計一致性)

### Week 1: 基礎建設 (5 天)
- **Day 1-2**: Phase 1 (專案結構 + 配置管理)
- **Day 3-5**: Phase 2 (檔案解析 + 檔案分組架構)

### Week 2: 核心功能 (4 天)
- **Day 6-8**: Phase 3 (Twitter API 整合)
- **Day 9**: API 測試與除錯

### Week 3: 整合與優化 (3 天)
- **Day 10-11**: Phase 4 (主程式整合)
- **Day 12**: 整合測試與最終驗證

**預估總工時**: 12 天 (考慮檔案分組架構調整和混合 API 整合調試時間)

## 🔧 技術架構選擇說明

### 為什麼採用混合架構？

**技術背景**:
- 2025年3月：Twitter v1.1 媒體端點已淘汰
- tweepy 4.14：尚未提供原生 v2 媒體上傳方法
- X API v2：媒體上傳端點 `/2/media/upload` 已可用

**可選方案評估**:
1. **純 tweepy**: 功能不完整 (無媒體上傳)
2. **純 requests**: 開發複雜度過高
3. **混合架構**: 平衡功能完整性與開發複雜度 ✅

**選擇理由**:
- ✅ **功能完整**: 保留媒體上傳功能
- ✅ **技術現實**: 基於現有庫的實際支援狀況
- ✅ **維護性**: requests 庫穩定，API 呼叫可控
- ✅ **統一認證**: 全面使用 OAuth 2.0 + v2 端點
- ✅ **面向未來**: 當 tweepy 支援原生 v2 媒體上傳後易於遷移

**風險控制**:
- 詳細錯誤日誌分別記錄 tweepy 和 requests 呼叫
- 提供連接測試功能驗證兩種介面
- 完善技術文檔避免後續維護困惑

## 📝 開發檢查清單

### 開發前準備
- [ ] 確認 Twitter Developer Account 可用
- [ ] 準備測試用 Twitter 帳號
- [ ] 確認 API 憑證完整性
- [ ] 建立測試檔案範例

### 開發過程檢查
- [ ] 每個模組完成後進行單元測試
- [ ] API 整合前先用 Mock 資料測試
- [ ] Thread 功能需特別驗證回覆鏈正確性
- [ ] 錯誤處理機制需覆蓋所有已知情境

### 交付前驗證
- [ ] 完整端到端流程測試
- [ ] 實際 Twitter 平台效果確認
- [ ] 文檔與程式碼同步更新
- [ ] 所有測試案例通過

---

## 🎯 結論

**架構清晰**: 模組職責分明，依賴關係簡單
**風險可控**: 主要風險點已識別並提供緩解方案
**實作路徑明確**: 分階段開發，每階段可獨立驗證

**準備就緒，可提交架構師和 PM 審核。**