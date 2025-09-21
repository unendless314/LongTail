"""
API 管理器

統一管理 Gemini 和 ChatGPT API 客戶端，提供：
- 統一的 API 調用接口
- 配置驅動的 API 選擇
- 並行處理支援
- 錯誤處理和重試機制
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional

from .config_manager import ConfigManager
from .clients.gemini_client import GeminiClient
from .clients.chatgpt_client import ChatGPTClient
from .data_models import APIResponse
from .exceptions import ConfigError, APIError


logger = logging.getLogger(__name__)


class APIManager:
    """API 調用管理器"""

    def __init__(self, config_manager: ConfigManager):
        """
        初始化 API 管理器

        Args:
            config_manager: 配置管理器實例
        """
        self.config_manager = config_manager
        self.api_config = config_manager.get_api_config()

        # 初始化可用的 API 客戶端
        self.clients = {}
        self._init_clients()

        # 驗證至少有一個 API 可用
        if not self.get_enabled_providers():
            raise ConfigError("No API providers enabled. At least one API must be enabled.")

        logger.info(f"API Manager initialized with providers: {self.get_enabled_providers()}")

    def _init_clients(self) -> None:
        """初始化 API 客戶端"""
        # 初始化 Gemini 客戶端
        if self.api_config.get('gemini', {}).get('enabled', False):
            try:
                gemini_config = self.api_config['gemini']
                self.clients['gemini'] = GeminiClient(gemini_config)
                logger.info("Gemini client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini client: {e}")
                # 不拋出異常，允許其他 API 正常工作

        # 初始化 ChatGPT 客戶端
        if self.api_config.get('chatgpt', {}).get('enabled', False):
            try:
                chatgpt_config = self.api_config['chatgpt']
                self.clients['chatgpt'] = ChatGPTClient(chatgpt_config)
                logger.info("ChatGPT client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize ChatGPT client: {e}")
                # 不拋出異常，允許其他 API 正常工作

    async def call_api(self, provider: str, system_prompt: str, user_message: str) -> APIResponse:
        """
        調用指定的 API 提供者

        Args:
            provider: API 提供者名稱 ("gemini" 或 "chatgpt")
            system_prompt: 系統提示詞
            user_message: 用戶訊息

        Returns:
            APIResponse: API 回應

        Raises:
            APIError: API 調用失敗
            ConfigError: 提供者不可用
        """
        if provider not in self.clients:
            raise ConfigError(f"API provider '{provider}' is not available or not enabled")

        try:
            client = self.clients[provider]
            response = await client.generate_content(system_prompt, user_message)

            if response.success:
                logger.debug(f"API call to {provider} successful")
            else:
                logger.warning(f"API call to {provider} failed: {response.error_message}")

            return response

        except Exception as e:
            error_msg = f"Failed to call {provider} API: {e}"
            logger.error(error_msg)
            raise APIError(provider, error_msg, retryable=False)

    async def call_all_enabled(self, prompt: str) -> List[APIResponse]:
        """
        並行調用所有啟用的 API 提供者

        Args:
            prompt: 輸入提示詞

        Returns:
            List[APIResponse]: 所有 API 的回應列表
        """
        enabled_providers = self.get_enabled_providers()

        if not enabled_providers:
            raise ConfigError("No API providers are enabled")

        logger.info(f"Calling {len(enabled_providers)} API providers in parallel: {enabled_providers}")

        # 建立並行任務
        tasks = []
        for provider in enabled_providers:
            task = self.call_api(provider, prompt)
            tasks.append((provider, task))

        # 並行執行
        try:
            results = await asyncio.gather(*[task for _, task in tasks], return_exceptions=True)

            # 處理結果
            responses = []
            for (provider, _), result in zip(tasks, results):
                if isinstance(result, Exception):
                    logger.error(f"API call to {provider} raised exception: {result}")
                    # 創建失敗的 APIResponse
                    from .data_models import TokenUsage
                    error_response = APIResponse(
                        provider=provider,
                        success=False,
                        content="",
                        token_usage=TokenUsage(0, 0, 0),  # 使用零值而非 None
                        error_message=str(result),
                        processing_time=0.0
                    )
                    responses.append(error_response)
                else:
                    responses.append(result)

            return responses

        except Exception as e:
            logger.error(f"Failed to execute parallel API calls: {e}")
            raise APIError("multiple", f"Parallel API execution failed: {e}", retryable=False)

    async def call_with_fallback(self, prompt: str, preferred_provider: Optional[str] = None) -> APIResponse:
        """
        使用備援機制調用 API

        Args:
            prompt: 輸入提示詞
            preferred_provider: 優先使用的提供者，如果失敗則嘗試其他

        Returns:
            APIResponse: 成功的 API 回應

        Raises:
            APIError: 所有提供者都失敗
        """
        enabled_providers = self.get_enabled_providers()

        if not enabled_providers:
            raise ConfigError("No API providers are enabled")

        # 決定嘗試順序
        if preferred_provider and preferred_provider in enabled_providers:
            # 優先提供者放在第一位
            providers_to_try = [preferred_provider] + [p for p in enabled_providers if p != preferred_provider]
        else:
            providers_to_try = enabled_providers

        logger.info(f"Trying API providers in order: {providers_to_try}")

        last_error = None
        for provider in providers_to_try:
            try:
                logger.debug(f"Trying API provider: {provider}")
                response = await self.call_api(provider, prompt)

                if response.success:
                    logger.info(f"API call successful with provider: {provider}")
                    return response
                else:
                    logger.warning(f"API provider {provider} returned failure: {response.error_message}")
                    last_error = response.error_message

            except Exception as e:
                logger.warning(f"API provider {provider} failed with exception: {e}")
                last_error = str(e)
                continue

        # 所有提供者都失敗
        error_msg = f"All API providers failed. Last error: {last_error}"
        logger.error(error_msg)
        raise APIError("fallback", error_msg, retryable=False)

    def get_enabled_providers(self) -> List[str]:
        """取得已啟用的 API 提供者列表"""
        enabled = []
        for provider, config in self.api_config.items():
            if config.get('enabled', False) and provider in self.clients:
                enabled.append(provider)
        return enabled

    def get_provider_info(self, provider: str) -> Optional[Dict[str, Any]]:
        """取得指定提供者的資訊"""
        if provider in self.clients:
            return self.clients[provider].get_client_info()
        return None

    def get_all_providers_info(self) -> Dict[str, Dict[str, Any]]:
        """取得所有可用提供者的資訊"""
        info = {}
        for provider, client in self.clients.items():
            info[provider] = client.get_client_info()
        return info

    def is_provider_available(self, provider: str) -> bool:
        """檢查提供者是否可用"""
        return provider in self.clients

    def get_summary(self) -> str:
        """取得 API 管理器摘要資訊"""
        enabled_providers = self.get_enabled_providers()
        total_providers = len(self.clients)

        summary = f"API Manager - {len(enabled_providers)}/{total_providers} providers enabled: {enabled_providers}"

        # 添加每個提供者的詳細資訊
        for provider in enabled_providers:
            info = self.get_provider_info(provider)
            if info:
                summary += f"\n  {provider}: {info['model']} (timeout: {info['timeout']}s)"

        return summary