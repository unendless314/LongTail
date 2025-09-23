# X API v2 完整範例代碼 (2025年版本)

這是基於 2025年 X API v2 的完整客戶端範例，支援 OAuth 2.0 認證、單則推文、Thread 和圖片上傳。

**技術說明**: 由於 tweepy 4.14 尚未提供原生 v2 媒體上傳，採用混合架構：tweepy.Client (推文) + requests (媒體上傳)

## 完整實作範例

```python
import tweepy
import requests
import os
import json
from typing import List, Optional


class TwitterClient:
    def __init__(
        self,
        client_id: str,
        client_secret: str,
        access_token: str,
        refresh_token: str,
    ):
        """Initialize X API v2 client with OAuth 2.0."""
        # OAuth 2.0 認證設置
        self.client = tweepy.Client(
            client_id=client_id,
            client_secret=client_secret,
            access_token=access_token,
            wait_on_rate_limit=True,
        )

        # 用於直接 REST API 呼叫的 session
        self.session = requests.Session()
        self.access_token = access_token
        self.refresh_token = refresh_token

        # 設置 Authorization header (不設置 Content-Type，讓 requests 根據請求自動處理)
        self.session.headers.update({
            'Authorization': f'Bearer {access_token}'
        })

    def upload_media(self, image_paths: List[str]) -> List[str]:
        """Upload images using X API v2 media upload endpoint."""
        media_ids = []

        for image_path in image_paths:
            if not os.path.exists(image_path):
                raise FileNotFoundError(f"Image not found: {image_path}")

            # 使用 v2 媒體上傳端點
            with open(image_path, 'rb') as image_file:
                files = {'media': image_file}
                response = self.session.post(
                    'https://upload.twitter.com/2/media/upload',
                    files=files
                )

            if response.status_code == 200:
                media_data = response.json()
                media_ids.append(media_data['media_id_string'])
            else:
                raise Exception(f"Media upload failed: {response.text}")

        return media_ids

    def post_tweet(
        self,
        text: str,
        image_paths: Optional[List[str]] = None,
        reply_to: Optional[str] = None,
    ) -> dict:
        """Post a tweet with optional images and reply."""
        # Upload images if provided
        media_ids = None
        if image_paths:
            media_ids = self.upload_media(image_paths)

        # Create tweet using tweepy v2 client
        response = self.client.create_tweet(
            text=text,
            media_ids=media_ids,
            in_reply_to_tweet_id=reply_to
        )
        return response.data


def create_thread(
    client: TwitterClient,
    tweets: List[str],
    image_paths: Optional[List[List[str]]] = None,
) -> List[dict]:
    """Create a thread of tweets."""
    responses = []
    previous_tweet_id = None

    # Validate image_paths length if provided
    if image_paths and len(image_paths) != len(tweets):
        raise ValueError("image_paths length must match tweets length")

    for i, tweet in enumerate(tweets):
        # Get images for current tweet if available
        tweet_images = image_paths[i] if image_paths else None

        # Post tweet and save response
        response = client.post_tweet(
            text=tweet, image_paths=tweet_images, reply_to=previous_tweet_id
        )
        responses.append(response)

        # Save tweet ID for reply chain
        previous_tweet_id = response["id"]

    return responses


if __name__ == "__main__":
    # Initialize client with OAuth 2.0
    twitter = TwitterClient(
        client_id=os.getenv("CLIENT_ID"),
        client_secret=os.getenv("CLIENT_SECRET"),
        access_token=os.getenv("ACCESS_TOKEN"),
        refresh_token=os.getenv("REFRESH_TOKEN"),
    )

    # Post single tweet with image
    response = twitter.post_tweet(
        text="""🐦 Playing around with the X/Twitter API in Python!
        Check out the example gist for posting a tweet with an image here:
        📝 https://gist.github.com/RobertTLange/5124138e241bbaa0689443561504b2f9
        Automation is so much fun 🚀
        Brought to you with some @cursor_ai support 🤖""",
        image_paths=["twitter_python_api.png"],
    )

    # # Create thread with different images for each tweet
    # tweets = [
    #     "1/3 Starting a thread about coding...",
    #     "2/3 Here's an interesting fact...",
    #     "3/3 Thanks for reading!",
    # ]
    # responses = create_thread(
    #     client=twitter,
    #     tweets=tweets,
    #     image_paths=[
    #         ["path/to/image1.jpg"],
    #         ["path/to/image2.jpg"],
    #         ["path/to/image3.jpg"],
    #     ],
    # )
```

## 範例代碼亮點

### 1. **完整的類別設計**
- 封裝 OAuth 2.0 認證邏輯
- 混合架構：tweepy.Client + requests 直接 REST API
- 統一使用 v2 API 端點

### 2. **圖片上傳功能**
- 使用 `requests` 直接呼叫 v2 媒體上傳 REST API
- 返回 `media_ids` 供推文使用
- 包含檔案存在性檢查

### 3. **Thread 功能增強**
- 支援每則推文附帶不同圖片
- 參數驗證 (圖片數量與推文數量匹配)
- 回傳完整的響應列表

### 4. **錯誤處理**
- 檔案不存在時拋出異常
- 參數長度不匹配時提醒

## 與我們架構的整合

### 適用於我們的 JSON 格式
```json
[
  {
    "content": "Thread 1/3...",
    "image": "img1.jpg",
    "time": "2024-01-01T10:00:00"
  },
  {
    "content": "Thread 2/3...",
    "image": "img2.jpg",
    "time": ""
  },
  {
    "content": "Thread 3/3...",
    "image": "img3.jpg",
    "time": ""
  }
]
```

### 環境變數對應
```env
# X API OAuth 2.0 憑證
CLIENT_ID=your_client_id_here
CLIENT_SECRET=your_client_secret_here
ACCESS_TOKEN=your_oauth2_access_token_here
REFRESH_TOKEN=your_refresh_token_here
```

## 技術要點

1. **混合架構** (2025年解決方案):
   - `tweepy.Client` 用於 v2 推文發布
   - `requests` 直接呼叫 v2 媒體上傳 REST API
   - **原因**: tweepy 4.14 尚未支援原生 v2 媒體上傳

2. **OAuth 2.0 統一認證**: 現代化認證方式，需要 `media.write` 範圍

3. **Type Hints**: 完整的類型標註，提升代碼可讀性

4. **可選參數**: 圖片和回覆都是可選功能

5. **模組化設計**: 單則推文和 Thread 邏輯分離

## 重要提醒

**技術背景**: 2025年3月 Twitter v1.1 媒體端點已淘汰，但主流 Python 庫仍在更新中。本範例採用目前最可行的混合架構解決方案。
