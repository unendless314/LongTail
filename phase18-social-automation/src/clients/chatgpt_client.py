"""
ChatGPT API 客戶端

提供 ChatGPT API 的統一調用接口，包含：
- Web Search tool 支援
- 重試機制和錯誤處理
- Token 使用統計
- 環境變數 API key 管理
- 統一的 APIResponse 格式
"""

import os
import asyncio
import time
from typing import Dict, Any, Optional, List
import logging

try:
    from openai import AsyncOpenAI
except ImportError:
    AsyncOpenAI = None

from ..data_models import APIResponse, TokenUsage
from ..exceptions import APIError, ConfigError


logger = logging.getLogger(__name__)


class ChatGPTClient:
    """ChatGPT API 客戶端"""

    def __init__(self, config: Dict[str, Any]):
        """
        初始化 ChatGPT 客戶端

        Args:
            config: 包含 model, timeout, max_retries, web_search_enabled 的配置字典
        """
        self.model_name = config['model']
        self.timeout = config.get('timeout', 120)
        self.max_retries = config.get('max_retries', 3)
        self.web_search_enabled = config.get('web_search_enabled', True)
        self.api_key = self._get_api_key_from_env("OPENAI_API_KEY")
        self._init_client()

    def _init_client(self) -> None:
        """初始化 ChatGPT 客戶端"""
        if AsyncOpenAI is None:
            raise ConfigError("openai library not installed. Run: pip install openai")

        try:
            self.client = AsyncOpenAI(
                api_key=self.api_key,
                timeout=self.timeout
            )
            logger.info(f"ChatGPT client initialized with model: {self.model_name}, "
                       f"Web Search: {self.web_search_enabled}")
        except Exception as e:
            raise ConfigError(f"Failed to initialize ChatGPT client: {e}")

    def _get_api_key_from_env(self, env_name: str) -> str:
        """從環境變數獲取 API Key"""
        api_key = os.getenv(env_name)
        if not api_key:
            raise ConfigError(f"Environment variable {env_name} not set")
        return api_key

    async def generate_content(self, prompt: str) -> APIResponse:
        """
        生成內容並返回統一格式

        Args:
            prompt: 輸入提示詞

        Returns:
            APIResponse: 統一格式的 API 回應
        """
        start_time = time.time()

        for attempt in range(self.max_retries + 1):
            try:
                logger.debug(f"ChatGPT API call attempt {attempt + 1}/{self.max_retries + 1}")

                # 準備 API 調用參數
                messages = [{"role": "user", "content": prompt}]

                # 配置 tools（如果啟用 Web Search）
                tools = self._get_tools() if self.web_search_enabled else None

                # 調用 ChatGPT API
                response = await self._call_with_timeout(messages, tools)

                # 提取內容和 token 使用統計
                content = self._extract_content(response)
                token_usage = self._extract_token_usage(response)

                processing_time = time.time() - start_time

                logger.info(f"ChatGPT API call successful - Input: {token_usage.input_tokens}, "
                          f"Output: {token_usage.output_tokens}, Time: {processing_time:.2f}s")

                return APIResponse(
                    provider="chatgpt",
                    success=True,
                    content=content,
                    token_usage=token_usage,
                    processing_time=processing_time
                )

            except Exception as e:
                error_msg = str(e)
                logger.warning(f"ChatGPT API call failed (attempt {attempt + 1}): {error_msg}")

                # 判斷是否為可重試的錯誤
                if isinstance(e, APIError):
                    # 優先使用 APIError 的明確標記
                    retryable = e.retryable
                else:
                    # 其他異常使用字串匹配判斷
                    retryable = self._is_retryable_error(e)

                if attempt == self.max_retries or not retryable:
                    processing_time = time.time() - start_time
                    logger.error(f"ChatGPT API call failed after {attempt + 1} attempts: {error_msg}")

                    return APIResponse(
                        provider="chatgpt",
                        success=False,
                        content="",
                        token_usage=TokenUsage(0, 0, 0),
                        error_message=error_msg,
                        processing_time=processing_time
                    )

                # 指數退避延遲
                if attempt < self.max_retries:
                    delay = min(2 ** attempt, 60)  # 最大延遲 60 秒
                    logger.info(f"Retrying in {delay} seconds...")
                    await asyncio.sleep(delay)

        # 理論上不會到達這裡，但為了類型安全
        return APIResponse(
            provider="chatgpt",
            success=False,
            content="",
            token_usage=TokenUsage(0, 0, 0),
            error_message="Max retries exceeded",
            processing_time=time.time() - start_time
        )

    async def _call_with_timeout(self, messages: List[Dict[str, str]], tools: Optional[List[Dict[str, Any]]]):
        """帶超時的 API 調用"""
        try:
            kwargs = {
                "model": self.model_name,
                "messages": messages,
                "max_tokens": 4000,  # 適當的輸出長度限制
                "temperature": 0.7,  # 平衡創造性和一致性
            }

            # 如果有 tools，添加到參數中
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"

            response = await self.client.chat.completions.create(**kwargs)
            return response

        except Exception as e:
            # 包裝原始異常
            raise APIError("chatgpt", str(e), retryable=self._is_retryable_error(e))

    def _get_tools(self) -> List[Dict[str, Any]]:
        """取得 Web Search tools 配置"""
        if not self.web_search_enabled:
            return []

        return [
            {
                "type": "web_search",
                "web_search": {
                    "max_results": 5
                }
            }
        ]

    def _extract_content(self, response) -> str:
        """從 ChatGPT response 提取內容"""
        try:
            if response.choices and len(response.choices) > 0:
                message = response.choices[0].message

                # 檢查是否有 tool calls
                if hasattr(message, 'tool_calls') and message.tool_calls:
                    # 處理 tool calls 的情況（Web Search）
                    content_parts = []

                    if message.content:
                        content_parts.append(message.content)

                    # 添加 tool call 資訊（用於調試）
                    for tool_call in message.tool_calls:
                        if tool_call.type == "web_search":
                            content_parts.append(f"\n[Web Search performed]")

                    return "\n".join(content_parts)
                else:
                    # 一般回應
                    return message.content or ""

            return ""

        except Exception as e:
            logger.error(f"Failed to extract content from ChatGPT response: {e}")
            return ""

    def _extract_token_usage(self, response) -> TokenUsage:
        """從 ChatGPT response 提取 token 統計"""
        try:
            if hasattr(response, 'usage') and response.usage:
                usage = response.usage
                return TokenUsage(
                    input_tokens=getattr(usage, 'prompt_tokens', 0),
                    output_tokens=getattr(usage, 'completion_tokens', 0),
                    total_tokens=getattr(usage, 'total_tokens', 0)
                )
            else:
                logger.warning("No usage found in ChatGPT response")
                return TokenUsage(0, 0, 0)
        except Exception as e:
            logger.error(f"Failed to extract token usage from ChatGPT response: {e}")
            return TokenUsage(0, 0, 0)

    def _is_retryable_error(self, error: Exception) -> bool:
        """判斷錯誤是否可重試"""
        error_str = str(error).lower()

        # 可重試的錯誤類型
        retryable_keywords = [
            'timeout', 'connection', 'network', 'temporary',
            'rate limit', 'quota', 'server error', 'overloaded',
            '429', '500', '502', '503', '504'
        ]

        for keyword in retryable_keywords:
            if keyword in error_str:
                return True

        # 不可重試的錯誤
        non_retryable_keywords = [
            'invalid api key', 'authentication', '401', '403',
            'invalid request', '400', 'not found', '404',
            'model not found', 'invalid model'
        ]

        for keyword in non_retryable_keywords:
            if keyword in error_str:
                return False

        # 檢查 OpenAI 特定異常類型
        error_type = type(error).__name__.lower()
        if 'autherror' in error_type or 'permissionerror' in error_type:
            return False

        # 預設為可重試
        return True

    def get_client_info(self) -> Dict[str, Any]:
        """取得客戶端資訊"""
        return {
            "provider": "chatgpt",
            "model": self.model_name,
            "timeout": self.timeout,
            "max_retries": self.max_retries,
            "web_search_enabled": self.web_search_enabled,
            "api_key_set": bool(self.api_key)
        }