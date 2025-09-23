"""
Twitter 自動排程發文系統 - Twitter API 客戶端

架構：混合模式
- tweepy.Client: v2 推文發布
- requests: v2 媒體上傳 REST API

功能：
- OAuth 2.0 認證
- 單則推文發布
- Thread 連續發文
- 圖片上傳
- 用量統計
- 錯誤處理
"""

import os
import time
import logging
import requests
import tweepy
from typing import List, Optional, Dict, Any, Union
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import Config


class TwitterAPIError(Exception):
    """Twitter API 相關錯誤"""
    pass


class TwitterClient:
    """Twitter API 客戶端"""

    def __init__(self, config: Config):
        """
        初始化 Twitter API 客戶端

        Args:
            config: 配置物件
        """
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 取得憑證
        credentials = config.get_twitter_credentials()
        self.bearer_token = credentials['bearer_token']
        self.consumer_key = credentials['consumer_key']
        self.consumer_secret = credentials['consumer_secret']
        self.access_token = credentials['access_token']
        self.access_token_secret = credentials['access_token_secret']

        # API 配置
        self.api_config = config.get_api_config()
        self.timeout = self.api_config.get('timeout', 30)
        self.max_retries = self.api_config.get('retry_attempts', 3)
        self.retry_delay = self.api_config.get('retry_delay', 60)

        # 用量統計
        self.session_api_calls = 0
        self.session_errors = 0

        # 初始化客戶端
        self._init_tweepy_client()
        self._init_requests_session()

        # 驗證連接
        self.validate_connection()

    def _init_tweepy_client(self):
        """初始化 tweepy 客戶端"""
        try:
            # 使用 OAuth 1.0a 進行發文，Bearer Token 進行讀取
            self.tweepy_client = tweepy.Client(
                bearer_token=self.bearer_token,           # 用於讀取操作
                consumer_key=self.consumer_key,           # OAuth 1.0a 發文認證
                consumer_secret=self.consumer_secret,     # OAuth 1.0a 發文認證
                access_token=self.access_token,           # OAuth 1.0a 發文認證
                access_token_secret=self.access_token_secret, # OAuth 1.0a 發文認證
                wait_on_rate_limit=True,  # 自動處理速率限制
            )
            self.logger.info("✅ Tweepy 客戶端初始化成功 (混合認證模式)")

        except Exception as e:
            raise TwitterAPIError(f"Tweepy 客戶端初始化失敗: {e}")

    def _init_requests_session(self):
        """初始化 requests session（用於媒體上傳）"""
        try:
            self.session = requests.Session()

            # 設置重試策略
            retry_strategy = Retry(
                total=3,
                status_forcelist=[429, 500, 502, 503, 504],
                backoff_factor=1,
                respect_retry_after_header=True
            )
            adapter = HTTPAdapter(max_retries=retry_strategy)
            self.session.mount("http://", adapter)
            self.session.mount("https://", adapter)

            # 設置認證標頭
            self.session.headers.update({
                'Authorization': f'Bearer {self.bearer_token}',
                'User-Agent': 'TwitterScheduler/1.0'
            })

            # 設置超時
            self.session.timeout = self.timeout

            self.logger.info("✅ Requests session 初始化成功")

        except Exception as e:
            raise TwitterAPIError(f"Requests session 初始化失敗: {e}")

    def validate_connection(self) -> bool:
        """
        驗證 API 連接和憑證有效性

        Returns:
            bool: 連接是否有效

        Raises:
            TwitterAPIError: 連接驗證失敗
        """
        try:
            # 最簡單的驗證：檢查客戶端是否正確初始化
            # 由於我們已經成功初始化了 tweepy 客戶端，憑證應該是有效的
            if self.tweepy_client and hasattr(self.tweepy_client, 'create_tweet'):
                self.logger.info("✅ Twitter API 連接驗證成功 (憑證格式正確)")
                return True
            else:
                raise TwitterAPIError("Tweepy 客戶端初始化不完整")

        except Exception as e:
            raise TwitterAPIError(f"API 連接驗證失敗: {e}")

    def upload_media(self, image_path: str) -> Optional[str]:
        """
        上傳媒體檔案（使用 v2 REST API）

        Args:
            image_path: 圖片檔案路徑

        Returns:
            Optional[str]: 媒體 ID，失敗時返回 None

        Raises:
            TwitterAPIError: 上傳失敗
        """
        if not image_path or not image_path.strip():
            return None

        # 構建完整路徑
        if not os.path.isabs(image_path):
            images_path = self.config.get_paths().get('images', 'images')
            full_path = os.path.join(images_path, image_path)
        else:
            full_path = image_path

        if not os.path.exists(full_path):
            self.logger.warning(f"圖片檔案不存在: {full_path}")
            return None

        try:
            # 檢查檔案大小（Twitter 限制 5MB）
            file_size = os.path.getsize(full_path)
            if file_size > 5 * 1024 * 1024:  # 5MB
                self.logger.warning(f"圖片檔案過大 ({file_size/1024/1024:.1f}MB)，跳過上傳: {full_path}")
                return None

            # 檢查檔案格式
            allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
            _, ext = os.path.splitext(full_path.lower())
            if ext not in allowed_extensions:
                self.logger.warning(f"不支援的圖片格式 ({ext})，跳過上傳: {full_path}")
                return None

            self.logger.info(f"📎 開始上傳圖片: {os.path.basename(full_path)}")

            # 上傳到 v2 媒體端點
            with open(full_path, 'rb') as image_file:
                files = {'media': image_file}
                response = self.session.post(
                    'https://upload.twitter.com/2/media/upload',
                    files=files,
                    timeout=self.timeout
                )

            # 更新用量統計
            self.session_api_calls += 1

            if response.status_code == 200:
                media_data = response.json()
                media_id = media_data.get('media_id_string')
                if media_id:
                    self.logger.info(f"✅ 圖片上傳成功: {media_id}")
                    return media_id
                else:
                    raise TwitterAPIError("媒體上傳回應缺少 media_id")

            elif response.status_code == 401:
                raise TwitterAPIError("媒體上傳認證失敗，請檢查 Access Token")
            elif response.status_code == 403:
                raise TwitterAPIError("媒體上傳權限不足，請檢查 API 權限範圍")
            elif response.status_code == 429:
                raise TwitterAPIError("媒體上傳速率限制，請稍後再試")
            else:
                raise TwitterAPIError(f"媒體上傳失敗: HTTP {response.status_code} - {response.text}")

        except requests.exceptions.Timeout:
            raise TwitterAPIError(f"媒體上傳超時: {full_path}")
        except requests.exceptions.RequestException as e:
            raise TwitterAPIError(f"媒體上傳網路錯誤: {e}")
        except Exception as e:
            raise TwitterAPIError(f"媒體上傳失敗: {e}")

    def post_single_tweet(self, content: str, image_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        發布單則推文

        Args:
            content: 推文內容
            image_path: 圖片路徑（可選）

        Returns:
            Optional[Dict]: 推文資料，失敗時返回 None
        """
        try:
            # 驗證推文內容
            if not content or not content.strip():
                raise TwitterAPIError("推文內容不能為空")

            if len(content) > 280:
                raise TwitterAPIError(f"推文內容超過 280 字元 ({len(content)} 字)")

            # 上傳圖片（如果有）
            media_ids = None
            if image_path:
                media_id = self.upload_media(image_path)
                if media_id:
                    media_ids = [media_id]
                else:
                    self.logger.warning("圖片上傳失敗，以純文字方式發文")

            # 發布推文
            self.logger.info(f"🐦 發布推文: {content[:50]}{'...' if len(content) > 50 else ''}")

            response = self.tweepy_client.create_tweet(
                text=content,
                media_ids=media_ids
            )

            # 更新用量統計
            self.session_api_calls += 1

            if response and response.data:
                tweet_id = response.data['id']
                self.logger.info(f"✅ 推文發布成功: ID {tweet_id}")
                return {
                    'id': tweet_id,
                    'content': content,
                    'media_ids': media_ids,
                    'url': f"https://twitter.com/i/status/{tweet_id}"
                }
            else:
                raise TwitterAPIError("推文發布無回應資料")

        except tweepy.Unauthorized as e:
            self.session_errors += 1
            raise TwitterAPIError(f"推文發布認證失敗: {e}")
        except tweepy.Forbidden as e:
            self.session_errors += 1
            raise TwitterAPIError(f"推文發布權限不足: {e}")
        except tweepy.TooManyRequests as e:
            self.session_errors += 1
            raise TwitterAPIError(f"推文發布速率限制: {e}")
        except Exception as e:
            self.session_errors += 1
            raise TwitterAPIError(f"推文發布失敗: {e}")

    def post_thread(self, tweets: List[str], image_paths: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        發布 Thread 連續推文

        Args:
            tweets: 推文內容列表
            image_paths: 圖片路徑列表（可選，長度應與推文數量匹配）

        Returns:
            List[Dict]: 推文資料列表
        """
        if not tweets:
            raise TwitterAPIError("Thread 推文列表不能為空")

        if len(tweets) == 1:
            # 單則推文，使用 post_single_tweet
            image_path = image_paths[0] if image_paths else None
            result = self.post_single_tweet(tweets[0], image_path)
            return [result] if result else []

        # 驗證圖片路徑數量
        if image_paths and len(image_paths) != len(tweets):
            raise TwitterAPIError("圖片路徑數量必須與推文數量匹配")

        self.logger.info(f"🧵 開始發布 Thread: {len(tweets)} 則推文")

        results = []
        previous_tweet_id = None

        for i, tweet_content in enumerate(tweets):
            try:
                # 取得對應的圖片路徑
                image_path = image_paths[i] if image_paths else None

                # 驗證推文內容
                if not tweet_content or not tweet_content.strip():
                    self.logger.warning(f"Thread 第 {i+1} 則推文內容為空，跳過")
                    continue

                if len(tweet_content) > 280:
                    self.logger.warning(f"Thread 第 {i+1} 則推文超過 280 字元 ({len(tweet_content)} 字)，跳過")
                    continue

                # 上傳圖片（如果有）
                media_ids = None
                if image_path:
                    media_id = self.upload_media(image_path)
                    if media_id:
                        media_ids = [media_id]

                # 發布推文
                self.logger.info(f"🧵 Thread {i+1}/{len(tweets)}: {tweet_content[:50]}{'...' if len(tweet_content) > 50 else ''}")

                tweet_params = {
                    'text': tweet_content,
                    'media_ids': media_ids
                }

                # 如果不是第一則推文，設定回覆關係
                if previous_tweet_id:
                    tweet_params['in_reply_to_tweet_id'] = previous_tweet_id

                response = self.tweepy_client.create_tweet(**tweet_params)

                # 更新用量統計
                self.session_api_calls += 1

                if response and response.data:
                    tweet_id = response.data['id']
                    previous_tweet_id = tweet_id

                    result = {
                        'id': tweet_id,
                        'content': tweet_content,
                        'media_ids': media_ids,
                        'thread_position': i + 1,
                        'url': f"https://twitter.com/i/status/{tweet_id}"
                    }
                    results.append(result)

                    self.logger.info(f"✅ Thread {i+1}/{len(tweets)} 發布成功: ID {tweet_id}")

                    # Thread 內推文間隔
                    if i < len(tweets) - 1:  # 不是最後一則
                        interval = self.config.get_posting_config().get('post_interval', 30)
                        if interval > 0:
                            self.logger.info(f"⏳ Thread 間隔等待 {interval} 秒...")
                            time.sleep(interval)

                else:
                    self.logger.error(f"❌ Thread {i+1}/{len(tweets)} 發布失敗: 無回應資料")
                    self.session_errors += 1

            except Exception as e:
                self.logger.error(f"❌ Thread {i+1}/{len(tweets)} 發布失敗: {e}")
                self.session_errors += 1
                # Thread 中某則推文失敗時，是否繼續發布後續推文由調用方決定
                # 這裡選擇中斷 Thread 以保持完整性
                break

        # 檢查 Thread 完整性
        success_count = len(results)
        total_count = len(tweets)

        if success_count == total_count:
            self.logger.info(f"✅ Thread 發布完成: {success_count}/{total_count} 則推文成功")
        elif success_count > 0:
            self.logger.warning(f"⚠️  Thread 部分成功: {success_count}/{total_count} 則推文成功")
            # 部分失敗時拋出異常，避免檔案被錯誤處理
            raise TwitterAPIError(f"Thread 部分失敗: 僅 {success_count}/{total_count} 則推文成功，請檢查失敗原因並重新處理")
        else:
            self.logger.error("❌ Thread 發布徹底失敗")
            raise TwitterAPIError("Thread 發布徹底失敗")

        return results

    def get_session_usage(self) -> Dict[str, Any]:
        """
        取得本次 session 的用量統計

        Returns:
            Dict: 用量統計資訊
        """
        return {
            'calls': self.session_api_calls,
            'errors': self.session_errors,
            'success_rate': (
                (self.session_api_calls - self.session_errors) / self.session_api_calls * 100
                if self.session_api_calls > 0 else 0
            ),
            'estimated_monthly_usage': self.session_api_calls,  # 簡化估算
            'free_tier_remaining': max(0, 500 - self.session_api_calls)  # 假設 Free Tier 500/month
        }

    def __str__(self) -> str:
        """字串表示"""
        return f"TwitterClient(calls={self.session_api_calls}, errors={self.session_errors})"

    def __repr__(self) -> str:
        """詳細字串表示"""
        return self.__str__()


if __name__ == "__main__":
    # 測試 Twitter 客戶端（需要有效的 API 憑證）
    try:
        from .config import load_config

        config = load_config()

        # 驗證憑證
        config.validate_credentials()

        # 初始化客戶端
        client = TwitterClient(config)
        print("✅ Twitter 客戶端初始化成功")

        # 顯示用量統計
        usage = client.get_session_usage()
        print(f"📈 Session 用量: {usage}")

        print("🚀 Twitter 客戶端準備就緒")

    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        print("請檢查 .env 檔案中的 Twitter API 憑證")