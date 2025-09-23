# Phase 19 - Twitter 自動化排程發文

## 專案概述
開發推特自動化排程發文系統，基於 X API v2 實現定時發文功能。

## 重要限制與成本考量

### X API v2 定價 (2024-2025)
- **Free Tier**: 100 posts/month (極度受限)
- **Basic Tier**: $200/month, 15,000 posts/month
- **Pro Tier**: $5,000/month, 1,000,000 posts/month

**開發策略**: 先用 Free Tier 驗證技術可行性，為未來升級做準備

## 技術架構

### 認證方式
- **OAuth 2.0 with PKCE** (推薦)
- 需要的憑證:
  - API Key
  - API Key Secret
  - Access Token
  - Access Token Secret
  - Bearer Token

### 核心組件
1. **API 客戶端** - 處理 X API v2 請求
2. **排程系統** - 定時發文機制
3. **內容管理** - 文案準備與格式化
4. **錯誤處理** - API 限制與異常處理

### Python 技術棧
```bash
# 依賴套件
pip install tweepy          # X API v2 客戶端
pip install requests         # HTTP 請求
pip install requests-oauthlib # OAuth 認證
pip install schedule         # 排程功能
```

## 輸入格式設計

### 支援單則推文與 Thread
```json
{
  "posts": [
    {
      "content": "單則推文內容",
      "scheduled_time": "2024-01-01T10:00:00"
    },
    {
      "content": [
        "Thread 第一則推文...",
        "Thread 第二則推文...",
        "Thread 第三則推文..."
      ],
      "scheduled_time": "2024-01-01T11:00:00"
    }
  ]
}
```

### 格式判斷邏輯
- `content` 為 **string** → 單則推文
- `content` 為 **array** → Thread 連續發文

## 基本實現方式

### 使用 Tweepy 發文
```python
import tweepy

# OAuth 2.0 認證設置
client = tweepy.Client(
    bearer_token=ACCESS_TOKEN  # OAuth 2.0 使用 Bearer Token
)

# 單則發文
response = client.create_tweet(text="你的推文內容")

# Thread 連續發文 (官方推薦方式)
def create_thread(client, thread_texts):
    previous_tweet_id = None

    for text in thread_texts:
        tweet_params = {'text': text}

        # 如果有前一則推文，設定回覆關係
        if previous_tweet_id:
            tweet_params['in_reply_to_tweet_id'] = previous_tweet_id

        response = client.create_tweet(**tweet_params)
        previous_tweet_id = response.data['id']

    return previous_tweet_id  # 返回最後一則推文 ID

# Thread 使用範例
thread_texts = [
    "第一則推文內容...",
    "第二則推文內容...",
    "第三則推文內容..."
]
create_thread(client, thread_texts)
```

### 直接 API 調用
```python
import requests

def post_tweet(content, access_token):
    return requests.post(
        "https://api.x.com/2/tweets",
        json={"text": content},
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
    )
```

## 排程機制選項

1. **Python schedule** - 簡單輕量
2. **Cron jobs** - 系統層級排程
3. **Celery + Redis** - 分散式任務隊列
4. **APScheduler** - 進階排程框架

## 開發階段規劃

### MVP (最小可行產品)
- [ ] 基本認證設置
- [ ] 單次發文功能
- [ ] 簡單排程機制
- [ ] 基礎錯誤處理

### 進階功能
- [ ] 批量排程管理
- [ ] 發文狀態追蹤
- [ ] API 配額監控
- [ ] 內容模板系統

## 已知挑戰

### API 限制
- **速率限制**: 需要處理 429 錯誤
- **配額管理**: 100 posts/month 很緊張
- **認證複雜**: OAuth 2.0 with PKCE 流程

### 技術挑戰
- **錯誤重試**: 網路異常處理
- **狀態管理**: 發文成功/失敗追蹤
- **排程可靠性**: 確保按時執行

## 第三方庫研究

### 開源 Thread 解決方案
經過調研，發現以下開源庫：

1. **twitter-threading** (svpino)
   - 功能：自動排程發文 Thread + YAML 配置
   - 狀態：85 stars，可能需要更新至 API v2
   - 評估：架構清晰但可能過時

2. **twitter-threader** (iyanuashiri)
   - 功能：GET/POST threads
   - 問題：使用舊 API，維護狀態不明

### 最終決策：使用 Tweepy 官方方法
- **理由**：官方支援更可靠，無需額外依賴
- **實現**：使用 `in_reply_to_tweet_id` 參數建立 Thread
- **優勢**：可精確控制每個步驟的錯誤處理

## 官方資源

### 文檔來源
- [X API v2 官方文檔](https://docs.x.com/x-api)
- [Tweepy 文檔](https://docs.tweepy.org/)
- [Tweepy Client 方法文檔](https://docs.tweepy.org/en/stable/client.html) ⭐ **Thread 實作關鍵**
- [官方範例代碼](https://github.com/xdevplatform/Twitter-API-v2-sample-code)

### 開發者社群
- [X Developers Community](https://devcommunity.x.com/)
- [Twitter API v2 教程](https://developer.x.com/en/docs/tutorials)

## 風險評估

### 高風險
- **成本考量**: Basic Tier $200/month 對個人開發者負擔重
- **API 變更**: X 平台政策變化頻繁

### 中風險
- **配額不足**: Free Tier 100 posts 可能不夠測試
- **認證複雜**: OAuth 2.0 設置門檻較高

### 低風險
- **技術實現**: Python 生態系成熟，有豐富工具支援

## 預期學習成果

即使受到 API 限制，此 Phase 仍有價值：

1. **API 整合經驗** - OAuth 2.0、RESTful API 實戰
2. **排程系統設計** - 可應用於其他平台
3. **錯誤處理機制** - 網路服務常見問題解決
4. **架構模式** - 為後續 Phase 提供參考

---

**備註**: 此專案採用迭代實驗法，預期會有多次失敗和調整，這是學習過程的正常部分。