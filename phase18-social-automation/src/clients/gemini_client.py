"""
Gemini API 客戶端

提供 Gemini API 的統一調用接口，包含：
- 重試機制和錯誤處理
- Token 使用統計
- 環境變數 API key 管理
- 統一的 APIResponse 格式
- Google Search grounding 支援
"""

import os
import asyncio
import time
from typing import Dict, Any, Optional, List
import logging

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None

from ..data_models import APIResponse, TokenUsage
from ..exceptions import APIError, ConfigError


logger = logging.getLogger(__name__)


class GeminiClient:
    """Gemini API 客戶端"""

    def __init__(self, config: Dict[str, Any]):
        """
        初始化 Gemini 客戶端

        Args:
            config: 包含 model, timeout, max_retries, web_search_enabled 的配置字典
        """
        self.model_name = config['model']
        self.timeout = config.get('timeout', 120)
        self.max_retries = config.get('max_retries', 3)
        self.web_search_enabled = config.get('web_search_enabled', False)
        self.api_key = self._get_api_key_from_env("GEMINI_API_KEY")
        self._init_client()

    def _init_client(self) -> None:
        """初始化 Gemini 客戶端"""
        if genai is None or types is None:
            raise ConfigError("google-genai library not installed. Run: pip install google-genai")

        try:
            self.client = genai.Client(api_key=self.api_key)
            logger.info(f"Gemini client initialized with model: {self.model_name}, "
                       f"Web Search: {self.web_search_enabled}")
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

                # 檢查和記錄網頁搜尋資訊
                self._log_grounding_info(response)

                # 提取 token 使用統計
                token_usage = self._extract_token_usage(response)

                # 提取生成的內容
                content = self._extract_content(response)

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
        """帶超時的 API 調用，支援 system instruction、user content 和 Google Search grounding"""
        try:
            # 構建工具配置
            tools = self._build_tools() if self.web_search_enabled else None

            # 構建生成配置
            config = types.GenerateContentConfig(
                system_instruction=system_prompt,
                tools=tools
            )

            # 使用新的 client API 調用
            response = await asyncio.wait_for(
                asyncio.to_thread(
                    self.client.models.generate_content,
                    model=self.model_name,
                    contents=user_message,
                    config=config
                ),
                timeout=self.timeout
            )
            return response
        except asyncio.TimeoutError:
            raise APIError("gemini", f"Request timeout after {self.timeout} seconds", retryable=True)
        except Exception as e:
            # 包裝原始異常
            raise APIError("gemini", str(e), retryable=self._is_retryable_error(e))

    def _build_tools(self) -> List[types.Tool]:
        """構建工具列表，包含 Google Search grounding"""
        tools = []
        if self.web_search_enabled:
            google_search_tool = types.Tool(
                google_search=types.GoogleSearch()
            )
            tools.append(google_search_tool)
            logger.debug("Added Google Search tool for grounding")
        return tools

    def _log_grounding_info(self, response) -> None:
        """檢查和記錄 Grounding（網頁搜尋）資訊"""
        try:
            # 檢查是否有 grounding metadata
            grounding_metadata = None

            if hasattr(response, 'grounding_metadata'):
                grounding_metadata = response.grounding_metadata
            elif hasattr(response, 'candidates') and response.candidates:
                # 從第一個 candidate 中查找
                for candidate in response.candidates:
                    if hasattr(candidate, 'grounding_metadata'):
                        grounding_metadata = candidate.grounding_metadata
                        break

            if grounding_metadata:
                logger.info("🌐 Gemini 使用了網頁搜尋 (Google Search Grounding)")

                # 記錄搜尋查詢
                if hasattr(grounding_metadata, 'search_queries') and grounding_metadata.search_queries:
                    search_queries = grounding_metadata.search_queries
                    logger.info(f"🔍 搜尋查詢: {search_queries}")

                # 記錄搜尋結果數量
                if hasattr(grounding_metadata, 'web_search_queries') and grounding_metadata.web_search_queries:
                    web_queries = grounding_metadata.web_search_queries
                    logger.info(f"🔍 網頁搜尋查詢: {len(web_queries)} 個")

                # 記錄來源資訊
                if hasattr(grounding_metadata, 'grounding_chunks') and grounding_metadata.grounding_chunks:
                    chunks = grounding_metadata.grounding_chunks
                    logger.info(f"📄 引用來源: {len(chunks)} 個")

                    # 顯示前幾個來源 URL
                    for i, chunk in enumerate(chunks[:3]):  # 只顯示前 3 個
                        if hasattr(chunk, 'web') and hasattr(chunk.web, 'uri'):
                            logger.info(f"   📍 來源 {i+1}: {chunk.web.uri}")
            else:
                if self.web_search_enabled:
                    logger.info("ℹ️ 網頁搜尋已啟用，但此次查詢未觸發搜尋")
                else:
                    logger.debug("網頁搜尋功能未啟用")

        except Exception as e:
            logger.error(f"檢查 grounding metadata 時發生錯誤: {e}")

    def _extract_content(self, response) -> str:
        """從 Gemini response 提取生成的內容"""
        try:
            # 新版 SDK 的回應格式
            if hasattr(response, 'text') and response.text:
                return response.text
            elif hasattr(response, 'candidates') and response.candidates:
                # 嘗試從 candidates 中提取
                for candidate in response.candidates:
                    if hasattr(candidate, 'content') and candidate.content:
                        if hasattr(candidate.content, 'parts') and candidate.content.parts:
                            for part in candidate.content.parts:
                                if hasattr(part, 'text') and part.text:
                                    return part.text

            logger.warning("No text content found in Gemini response")
            return ""
        except Exception as e:
            logger.error(f"Failed to extract content from Gemini response: {e}")
            return ""

    def _extract_token_usage(self, response) -> TokenUsage:
        """從 Gemini response 提取 token 統計"""
        try:
            # 新版 SDK 可能有不同的 usage 屬性名稱
            if hasattr(response, 'usage_metadata') and response.usage_metadata:
                usage = response.usage_metadata
                return TokenUsage(
                    input_tokens=getattr(usage, 'prompt_token_count', 0),
                    output_tokens=getattr(usage, 'candidates_token_count', 0),
                    total_tokens=getattr(usage, 'total_token_count', 0)
                )
            elif hasattr(response, 'usage') and response.usage:
                # 備用屬性名稱
                usage = response.usage
                return TokenUsage(
                    input_tokens=getattr(usage, 'input_tokens', getattr(usage, 'prompt_tokens', 0)),
                    output_tokens=getattr(usage, 'output_tokens', getattr(usage, 'completion_tokens', 0)),
                    total_tokens=getattr(usage, 'total_tokens', 0)
                )
            else:
                # 如果沒有 usage 資訊，返回零值
                logger.warning("No usage metadata found in Gemini response")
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
            "web_search_enabled": self.web_search_enabled,
            "api_key_set": bool(self.api_key)
        }