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
    from openai import OpenAI  # 使用同步客戶端，與 Phase 15 保持一致
except ImportError:
    OpenAI = None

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
        if OpenAI is None:
            raise ConfigError("openai library not installed. Run: pip install openai")

        try:
            self.client = OpenAI(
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

    async def generate_content(self, system_prompt: str, user_message: str) -> APIResponse:
        """
        生成內容並返回統一格式

        Args:
            system_prompt: 系統提示詞 (system role)
            user_message: 用戶訊息 (user role)

        Returns:
            APIResponse: 統一格式的 API 回應
        """
        start_time = time.time()

        for attempt in range(self.max_retries + 1):
            try:
                logger.debug(f"ChatGPT API call attempt {attempt + 1}/{self.max_retries + 1}")

                # 準備 API 調用參數 - 使用 system/user 角色分離
                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ]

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
        """帶超時的 API 調用 - 使用 Responses API 支援真正連網功能"""
        try:
            # 直接參考 Phase 15 的成功實作
            api_config = {
                "model": self.model_name,
                "input": messages,
                "timeout": self.timeout,
                "reasoning": {"effort": "low"},  # 降低推理深度以減少 token 使用
            }

            # 如果啟用 web search，使用 Phase 15 的確切語法
            if self.web_search_enabled:
                api_config["tools"] = [{"type": "web_search"}]

            # 使用 Responses API（Phase 15 驗證成功的方法）
            # 使用同步客戶端，但包裝為異步以適應現有架構
            response = await asyncio.wait_for(
                asyncio.to_thread(self.client.responses.create, **api_config),
                timeout=self.timeout
            )
            return response

        except asyncio.TimeoutError:
            raise APIError("chatgpt", f"Request timeout after {self.timeout} seconds", retryable=True)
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
        """從 ChatGPT Responses API 回應提取內容 - 參考 Phase 15 成功實作"""
        try:
            # 從 Responses API 回應中提取內容（Phase 15 驗證成功的方法）
            # 正確的結構: response.output[] 包含多個項目，我們需要找到 message 類型
            if hasattr(response, 'output') and response.output:
                for output_item in response.output:
                    # 尋找 message 類型的輸出
                    if hasattr(output_item, 'type') and output_item.type == 'message':
                        if hasattr(output_item, 'content') and output_item.content:
                            # content 是列表，包含 text 項目
                            for content_item in output_item.content:
                                if hasattr(content_item, 'type') and content_item.type == 'output_text':
                                    if hasattr(content_item, 'text'):
                                        logger.debug("Successfully extracted content from response.output")
                                        return content_item.text

                # 如果沒找到 message，記錄所有 output 類型用於 debug
                output_types = [getattr(item, 'type', 'unknown') for item in response.output]
                logger.debug(f"Output types found: {output_types}")

            # 備用：嘗試舊版 API 格式（Chat Completions API）
            if hasattr(response, 'choices') and response.choices:
                choice = response.choices[0]
                if hasattr(choice, 'message') and hasattr(choice.message, 'content'):
                    logger.debug("Extracted content from choices format")
                    return choice.message.content

            # 最後備用：轉換整個回應為字串（用於 debug）
            logger.warning("Unable to extract content from response, attempting string conversion")
            response_str = str(response)
            logger.debug(f"Response structure (first 500 chars): {response_str[:500]}")
            return response_str

        except Exception as e:
            logger.error(f"Error extracting content from ChatGPT response: {e}")
            return ""

    def _extract_token_usage(self, response) -> TokenUsage:
        """從 ChatGPT response 提取 token 統計 - 支援 Responses API 和 Chat Completions API"""
        try:
            # 嘗試 Responses API 格式 (可能在 response.usage 或其他位置)
            if hasattr(response, 'usage') and response.usage:
                usage = response.usage
                return TokenUsage(
                    input_tokens=getattr(usage, 'prompt_tokens', 0),
                    output_tokens=getattr(usage, 'completion_tokens', 0),
                    total_tokens=getattr(usage, 'total_tokens', 0)
                )

            # 備用：檢查是否在 response 的其他屬性中
            elif hasattr(response, 'token_usage'):
                usage = response.token_usage
                return TokenUsage(
                    input_tokens=getattr(usage, 'input_tokens', 0),
                    output_tokens=getattr(usage, 'output_tokens', 0),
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