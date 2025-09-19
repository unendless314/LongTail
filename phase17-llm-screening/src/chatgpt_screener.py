"""
Phase 17 LLM篩選模塊 - ChatGPT 篩選器
ChatGPT API 調用和結果解析
復用 Phase15 OpenAI 客戶端架構
"""

import json
import time
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from openai import OpenAI

from .models import URLRecord, ScreeningResult


class ChatGPTScreener:
    """ChatGPT API 篩選客戶端"""

    # 可重試的錯誤類型
    RETRYABLE_ERRORS = [
        'rate_limit_exceeded',
        'timeout',
        'server_error',
        'network_error',
        'internal_error'
    ]

    # 不可重試的錯誤類型
    NON_RETRYABLE_ERRORS = [
        'invalid_api_key',
        'quota_exceeded',
        'content_policy_violation',
        'malformed_request'
    ]

    def __init__(self, config: Dict[str, Any]):
        """初始化 OpenAI 客戶端和提示詞

        Args:
            config: ChatGPT 配置字典，包含 api_key, model, max_completion_tokens 等
        """
        self.config = config
        self.logger = logging.getLogger('chatgpt_screener')

        # 初始化 OpenAI 客戶端
        self.client = OpenAI(api_key=config['api_key'])

        # 載入提示詞模板
        self.system_prompt = config['system_prompt']

        # 記錄最後一次 API 調用的 token 使用量
        self.last_usage = {}
        self.user_template = config['user_template']

        self.logger.info("ChatGPT 篩選器初始化完成 - 模型: %s", config['model'])

    def screen_batch(self, articles: List[URLRecord]) -> List[ScreeningResult]:
        """批次篩選文章

        Args:
            articles: 待篩選的文章列表

        Returns:
            篩選結果列表
        """
        if not articles:
            self.logger.warning("沒有文章需要篩選")
            return []

        self.logger.info("開始篩選 %d 篇文章", len(articles))

        try:
            # 構建批次請求 prompt
            user_message = self._build_batch_prompt(articles)

            # 調用 OpenAI API
            response_text = self._call_openai_api(user_message)

            # 解析 JSON 響應
            results = self._parse_api_response(response_text, articles)

            self.logger.info("成功篩選 %d 篇文章", len(results))
            return results

        except Exception as e:
            self.logger.error("批次篩選失敗: %s", e)
            raise

    def _build_batch_prompt(self, articles: List[URLRecord]) -> str:
        """構建批次處理的 prompt

        Args:
            articles: 文章列表

        Returns:
            格式化的文章清單字符串
        """
        article_texts = []

        for article in articles:
            # 格式化單篇文章（移除 URL 以節省 token 成本）
            article_text = f"""ID: {article.id}
標題: {article.title}
摘要: {article.summary}"""

            article_texts.append(article_text)

        # 使用模板生成最終 prompt
        articles_content = "\n\n".join(article_texts)
        user_message = self.user_template.format(articles=articles_content)

        self.logger.debug("構建批次 prompt 完成，包含 %d 篇文章", len(articles))
        return user_message

    def _call_openai_api(self, user_message: str) -> str:
        """調用 OpenAI ChatGPT API（帶重試機制）

        Args:
            user_message: 用戶消息內容

        Returns:
            API 響應文本

        Raises:
            Exception: API 調用失敗
        """
        max_retries = self.config.get('max_retries', 3)

        for attempt in range(max_retries + 1):
            try:
                self.logger.debug("調用 OpenAI API (嘗試 %d/%d)", attempt + 1, max_retries + 1)

                response = self.client.chat.completions.create(
                    model=self.config['model'],
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_message}
                    ],
                    max_completion_tokens=self.config['max_completion_tokens'],
                    temperature=self.config['temperature'],
                    timeout=self.config.get('timeout', 120)
                )

                # 記錄 token 使用量
                usage = response.usage
                if usage:
                    self.last_usage = {
                        'prompt_tokens': usage.prompt_tokens,
                        'completion_tokens': usage.completion_tokens,
                        'total_tokens': usage.total_tokens
                    }
                    self.logger.info("API 調用成功 - Prompt tokens: %d, Completion tokens: %d, Total: %d",
                                   usage.prompt_tokens, usage.completion_tokens, usage.total_tokens)
                else:
                    self.last_usage = {'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0}
                    self.logger.info("API 調用成功")

                return response.choices[0].message.content

            except Exception as e:
                error_type = self._classify_error(e)
                self.logger.warning("API 調用失敗 (嘗試 %d/%d): %s - %s",
                                  attempt + 1, max_retries + 1, error_type, str(e))

                # 檢查是否可重試
                if error_type in self.NON_RETRYABLE_ERRORS:
                    self.logger.error("不可重試錯誤，停止重試: %s", error_type)
                    raise

                # 如果是最後一次嘗試，直接拋出異常
                if attempt >= max_retries:
                    self.logger.error("達到最大重試次數，API 調用失敗")
                    raise

                # 指數退避等待
                if error_type in self.RETRYABLE_ERRORS:
                    delay = 2 ** attempt  # 1, 2, 4 秒
                    self.logger.info("等待 %d 秒後重試...", delay)
                    time.sleep(delay)

        raise Exception("API 調用失敗，已達最大重試次數")

    def _classify_error(self, error: Exception) -> str:
        """分類 API 錯誤類型

        Args:
            error: 異常對象

        Returns:
            錯誤類型字符串
        """
        error_str = str(error).lower()

        if 'rate limit' in error_str or 'rate_limit_exceeded' in error_str:
            return 'rate_limit_exceeded'
        elif 'timeout' in error_str:
            return 'timeout'
        elif 'api key' in error_str or 'api_key' in error_str or 'unauthorized' in error_str or 'invalid' in error_str:
            return 'invalid_api_key'
        elif 'quota' in error_str or 'billing' in error_str:
            return 'quota_exceeded'
        elif 'content_policy' in error_str or 'content filter' in error_str:
            return 'content_policy_violation'
        elif '5' in error_str and 'server' in error_str:
            return 'server_error'
        elif 'network' in error_str or 'connection' in error_str:
            return 'network_error'
        elif 'internal' in error_str:
            return 'internal_error'
        else:
            return 'unknown_error'

    def _parse_api_response(self, response: str, articles: List[URLRecord]) -> List[ScreeningResult]:
        """解析 API 響應為結構化結果

        Args:
            response: API 響應文本
            articles: 原始文章列表（用於驗證和映射）

        Returns:
            篩選結果列表

        Raises:
            ValueError: 響應解析失敗
        """
        if not response or not response.strip():
            raise ValueError(
                "ChatGPT API 響應為空\n"
                "這可能是由於網路問題或 API 服務暫時不可用"
            )

        try:
            # 嘗試解析 JSON
            response_data = json.loads(response.strip())

            # 確保響應是列表
            if not isinstance(response_data, list):
                raise ValueError(
                    f"ChatGPT API 響應格式錯誤：期望 JSON 陣列，但收到 {type(response_data).__name__}\n"
                    f"這可能是由於 prompt 設計問題或模型輸出格式變更"
                )

            results = []
            article_ids = {article.id for article in articles}

            for item in response_data:
                # 驗證 JSON 結構
                if not isinstance(item, dict):
                    self.logger.warning("跳過無效項目: %s", item)
                    continue

                required_fields = ['id', 'result', 'confidence']
                missing_fields = [field for field in required_fields if field not in item]
                if missing_fields:
                    self.logger.warning("跳過缺少欄位 %s 的項目: %s", missing_fields, item)
                    continue

                # 驗證 ID 是否存在於原始文章中
                url_id = item['id']
                if url_id not in article_ids:
                    self.logger.warning("跳過不存在的文章 ID: %d", url_id)
                    continue

                # 驗證結果值
                result = item['result']
                if result not in ['relevant', 'irrelevant', 'uncertain']:
                    self.logger.warning("跳過無效結果值 '%s' (ID: %d)", result, url_id)
                    continue

                # 驗證信心度值
                confidence = item['confidence']
                if confidence not in ['high', 'medium', 'low']:
                    self.logger.warning("跳過無效信心度值 '%s' (ID: %d)", confidence, url_id)
                    continue

                # 創建篩選結果
                screening_result = ScreeningResult(
                    url_id=url_id,
                    result=result,
                    confidence=confidence,
                    evaluated_at=datetime.now()
                )

                results.append(screening_result)

            # 檢查是否所有文章都有結果
            processed_ids = {result.url_id for result in results}
            missing_ids = article_ids - processed_ids

            if missing_ids:
                self.logger.warning("以下文章 ID 沒有篩選結果: %s", sorted(missing_ids))

            self.logger.info("成功解析 %d/%d 篇文章的篩選結果", len(results), len(articles))
            return results

        except json.JSONDecodeError as e:
            self.logger.error("JSON 解析失敗: %s", e)
            self.logger.debug("原始響應內容: %s", response[:500])
            raise ValueError(f"API 響應不是有效的 JSON: {e}")

        except Exception as e:
            self.logger.error("響應解析失敗: %s", e)
            raise ValueError(f"響應解析錯誤: {e}")

    def get_last_usage(self) -> Dict[str, int]:
        """獲取最後一次 API 調用的 token 使用量

        Returns:
            包含 prompt_tokens, completion_tokens, total_tokens 的字典
        """
        return self.last_usage.copy()

    def get_token_usage_summary(self) -> Dict[str, int]:
        """獲取 token 使用統計摘要

        Note: 這是一個占位符方法，實際的 token 統計需要在調用過程中累積
        """
        return {
            'total_prompt_tokens': 0,
            'total_completion_tokens': 0,
            'total_cost_estimate': 0.0
        }
