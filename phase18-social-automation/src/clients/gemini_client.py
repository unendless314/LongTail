"""
Gemini API 客戶端

提供 Gemini API 的統一調用接口，包含：
- 重試機制和錯誤處理
- Token 使用統計
- 環境變數 API key 管理
- 統一的 APIResponse 格式
"""

import os
import asyncio
import time
from typing import Dict, Any, Optional
import logging

try:
    import google.generativeai as genai
except ImportError:
    genai = None

from ..data_models import APIResponse, TokenUsage
from ..exceptions import APIError, ConfigError


logger = logging.getLogger(__name__)


class GeminiClient:
    """Gemini API 客戶端"""

    def __init__(self, config: Dict[str, Any]):
        """
        初始化 Gemini 客戶端

        Args:
            config: 包含 model, timeout, max_retries 的配置字典
        """
        self.model_name = config['model']
        self.timeout = config.get('timeout', 120)
        self.max_retries = config.get('max_retries', 3)
        self.api_key = self._get_api_key_from_env("GEMINI_API_KEY")
        self._init_client()

    def _init_client(self) -> None:
        """初始化 Gemini 客戶端"""
        if genai is None:
            raise ConfigError("google-generativeai library not installed. Run: pip install google-generativeai")

        try:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel(self.model_name)
            logger.info(f"Gemini client initialized with model: {self.model_name}")
        except Exception as e:
            raise ConfigError(f"Failed to initialize Gemini client: {e}")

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
            system_prompt: 系統提示詞 (system instruction)
            user_message: 用戶訊息 (user content)

        Returns:
            APIResponse: 統一格式的 API 回應
        """
        start_time = time.time()

        for attempt in range(self.max_retries + 1):
            try:
                logger.debug(f"Gemini API call attempt {attempt + 1}/{self.max_retries + 1}")

                # 調用 Gemini API
                response = await self._call_with_timeout(system_prompt, user_message)

                # 提取 token 使用統計
                token_usage = self._extract_token_usage(response)

                # 提取生成的內容
                content = response.text if response.text else ""

                processing_time = time.time() - start_time

                logger.info(f"Gemini API call successful - Input: {token_usage.input_tokens}, "
                          f"Output: {token_usage.output_tokens}, Time: {processing_time:.2f}s")

                return APIResponse(
                    provider="gemini",
                    success=True,
                    content=content,
                    token_usage=token_usage,
                    processing_time=processing_time
                )

            except Exception as e:
                error_msg = str(e)
                logger.warning(f"Gemini API call failed (attempt {attempt + 1}): {error_msg}")

                # 判斷是否為可重試的錯誤
                if isinstance(e, APIError):
                    # 優先使用 APIError 的明確標記
                    retryable = e.retryable
                else:
                    # 其他異常使用字串匹配判斷
                    retryable = self._is_retryable_error(e)

                if attempt == self.max_retries or not retryable:
                    processing_time = time.time() - start_time
                    logger.error(f"Gemini API call failed after {attempt + 1} attempts: {error_msg}")

                    return APIResponse(
                        provider="gemini",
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
            provider="gemini",
            success=False,
            content="",
            token_usage=TokenUsage(0, 0, 0),
            error_message="Max retries exceeded",
            processing_time=time.time() - start_time
        )

    async def _call_with_timeout(self, system_prompt: str, user_message: str):
        """帶超時的 API 調用，支援 system instruction 和 user content"""
        try:
            # 為了支援 system instruction，需要動態創建配置了 system instruction 的模型
            import google.generativeai as genai

            # 創建帶有 system instruction 的模型
            model_with_system = genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=system_prompt
            )

            # 使用 user message 調用 API
            response = await asyncio.wait_for(
                asyncio.to_thread(model_with_system.generate_content, user_message),
                timeout=self.timeout
            )
            return response
        except asyncio.TimeoutError:
            raise APIError("gemini", f"Request timeout after {self.timeout} seconds", retryable=True)
        except Exception as e:
            # 包裝原始異常
            raise APIError("gemini", str(e), retryable=self._is_retryable_error(e))

    def _extract_token_usage(self, response) -> TokenUsage:
        """從 Gemini response 提取 token 統計"""
        try:
            if hasattr(response, 'usage_metadata') and response.usage_metadata:
                usage = response.usage_metadata
                return TokenUsage(
                    input_tokens=getattr(usage, 'prompt_token_count', 0),
                    output_tokens=getattr(usage, 'candidates_token_count', 0),
                    total_tokens=getattr(usage, 'total_token_count', 0)
                )
            else:
                # 如果沒有 usage_metadata，返回零值
                logger.warning("No usage_metadata found in Gemini response")
                return TokenUsage(0, 0, 0)
        except Exception as e:
            logger.error(f"Failed to extract token usage from Gemini response: {e}")
            return TokenUsage(0, 0, 0)

    def _is_retryable_error(self, error: Exception) -> bool:
        """判斷錯誤是否可重試"""
        error_str = str(error).lower()

        # 可重試的錯誤類型
        retryable_keywords = [
            'timeout', 'connection', 'network', 'temporary',
            'rate limit', 'quota', 'server error', '429', '500', '502', '503', '504'
        ]

        for keyword in retryable_keywords:
            if keyword in error_str:
                return True

        # 不可重試的錯誤
        non_retryable_keywords = [
            'invalid api key', 'authentication', '401', '403',
            'invalid request', '400', 'not found', '404'
        ]

        for keyword in non_retryable_keywords:
            if keyword in error_str:
                return False

        # 預設為可重試
        return True

    def get_client_info(self) -> Dict[str, Any]:
        """取得客戶端資訊"""
        return {
            "provider": "gemini",
            "model": self.model_name,
            "timeout": self.timeout,
            "max_retries": self.max_retries,
            "api_key_set": bool(self.api_key)
        }