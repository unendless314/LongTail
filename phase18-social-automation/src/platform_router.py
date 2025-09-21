"""
平台路由器

核心處理組件，負責：
- 文章內容的多平台處理
- 並行 API 調用和結果收集
- 平台處理器的動態創建和管理
- 錯誤處理和容錯機制
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Any

from .config_manager import ConfigManager
from .api_manager import APIManager
from .platform_masters import PlatformMasterFactory, UniversalPlatformMaster
from .data_models import ProcessResult, ArticleInput
from .exceptions import PlatformError, APIError, ConfigError


logger = logging.getLogger(__name__)


class PlatformRouter:
    """平台處理路由器

    統一管理多平台內容生成流程，包括：
    - 平台處理器創建和管理
    - API 調用的並行處理
    - 結果收集和錯誤處理
    """

    def __init__(self, config_manager: ConfigManager):
        """初始化平台路由器

        Args:
            config_manager: 配置管理器實例

        Raises:
            ConfigError: 配置錯誤或服務不可用
        """
        self.config_manager = config_manager
        self.api_manager = APIManager(config_manager)

        # 取得配置
        self.platform_config = config_manager.get_platform_config()
        self.api_config = config_manager.get_api_config()

        # 創建啟用的平台處理器
        self.platform_masters = self._create_enabled_masters()

        # 驗證系統可用性
        self._validate_system_readiness()

        logger.info(f"Platform Router initialized successfully")
        logger.info(f"Available platforms: {list(self.platform_masters.keys())}")
        logger.info(f"Available APIs: {self.api_manager.get_enabled_providers()}")

    def _create_enabled_masters(self) -> Dict[str, UniversalPlatformMaster]:
        """創建所有啟用的平台處理器"""
        try:
            masters = PlatformMasterFactory.create_all_enabled_masters(self.platform_config)
            logger.info(f"Created {len(masters)} platform masters: {list(masters.keys())}")
            return masters
        except Exception as e:
            logger.error(f"Failed to create platform masters: {e}")
            raise ConfigError(f"Platform masters initialization failed: {e}")

    def _validate_system_readiness(self) -> None:
        """驗證系統就緒狀態"""
        # 檢查是否有可用的平台
        if not self.platform_masters:
            raise ConfigError("No enabled platforms available")

        # 檢查是否有可用的 API
        enabled_apis = self.api_manager.get_enabled_providers()
        if not enabled_apis:
            raise ConfigError("No enabled API providers available")

        logger.info(f"System ready - {len(self.platform_masters)} platforms, {len(enabled_apis)} APIs")

    async def process_article(self, article_content: str, article_id: str) -> List[ProcessResult]:
        """處理文章並生成多平台內容

        Args:
            article_content: 文章內容（Markdown 格式）
            article_id: 文章 ID（用於檔名生成）

        Returns:
            List[ProcessResult]: 所有平台和 API 的處理結果

        Raises:
            PlatformError: 平台處理失敗
            APIError: API 調用失敗
        """
        logger.info(f"Starting article processing - ID: {article_id}, length: {len(article_content)}")

        # 驗證輸入
        self._validate_article_input(article_content, article_id)

        # 取得啟用的 API 提供者
        enabled_providers = self.api_manager.get_enabled_providers()
        if not enabled_providers:
            raise ConfigError("No API providers enabled")

        all_results = []

        # 處理每個啟用的平台
        for platform_name, platform_master in self.platform_masters.items():
            logger.info(f"Processing platform: {platform_name}")

            try:
                # 準備平台特定的分離式 prompt
                system_prompt, user_message = await self._prepare_platform_prompt(platform_master, article_content)

                # 並行調用所有啟用的 API 提供者
                platform_results = await self._process_platform_with_apis(
                    platform_name,
                    system_prompt,
                    user_message,
                    article_id,
                    enabled_providers
                )

                all_results.extend(platform_results)
                logger.info(f"Platform {platform_name} completed - {len(platform_results)} results")

            except Exception as e:
                logger.error(f"Failed to process platform {platform_name}: {e}")
                # 繼續處理其他平台，不因單一平台失敗而中斷
                continue

        if not all_results:
            # 不拋出異常，而是記錄警告並返回空列表，讓批量處理可以繼續
            logger.warning(f"All platform processing failed for article {article_id} - no results generated")
            return []

        logger.info(f"Article processing completed - {len(all_results)} total results")
        return all_results

    async def _prepare_platform_prompt(self, platform_master: UniversalPlatformMaster,
                                      article_content: str) -> tuple[str, str]:
        """準備平台特定的分離式 prompt"""
        try:
            # 驗證文章內容
            platform_master.validate_content(article_content)

            # 準備分離的 system prompt 和 user message
            system_prompt, user_message = platform_master.prepare_messages(article_content)

            logger.debug(f"Messages prepared for platform '{platform_master.platform_name}', "
                        f"system prompt length: {len(system_prompt)}, user message length: {len(user_message)}")

            return system_prompt, user_message

        except Exception as e:
            error_msg = f"Failed to prepare prompt for platform '{platform_master.platform_name}': {e}"
            logger.error(error_msg)
            raise PlatformError(platform_master.platform_name, error_msg)

    async def _process_platform_with_apis(self, platform_name: str, system_prompt: str, user_message: str,
                                         article_id: str, enabled_providers: List[str]) -> List[ProcessResult]:
        """使用所有啟用的 API 處理單一平台"""

        # 創建並行任務
        tasks = []
        for provider in enabled_providers:
            task = self._call_api_for_platform(provider, system_prompt, user_message, platform_name, article_id)
            tasks.append((provider, task))

        # 並行執行所有 API 調用
        try:
            results = await asyncio.gather(*[task for _, task in tasks], return_exceptions=True)

            # 處理結果
            platform_results = []
            for (provider, _), result in zip(tasks, results):
                if isinstance(result, Exception):
                    logger.error(f"API call failed - Platform: {platform_name}, Provider: {provider}, Error: {result}")
                    # 不拋出異常，允許其他 API 繼續工作
                    continue

                if result:  # 如果有成功的結果
                    platform_results.append(result)

            return platform_results

        except Exception as e:
            logger.error(f"Failed to process platform {platform_name} with APIs: {e}")
            raise PlatformError(platform_name, f"API processing failed: {e}")

    async def _call_api_for_platform(self, provider: str, system_prompt: str, user_message: str,
                                    platform_name: str, article_id: str) -> ProcessResult:
        """調用單一 API 處理單一平台"""
        try:
            logger.debug(f"Calling {provider} API for platform {platform_name}")

            # 調用 API
            response = await self.api_manager.call_api(provider, system_prompt, user_message)

            if response.success:
                # 創建處理結果
                result = ProcessResult(
                    article_id=article_id,
                    platform=platform_name,
                    provider=provider,
                    content=response.content,
                    token_usage=response.token_usage,
                    file_path="",  # 將由 OutputManager 設定
                    timestamp=datetime.now(),
                    processing_time=response.processing_time
                )

                logger.info(f"API call successful - {provider}/{platform_name}, "
                           f"tokens: {response.token_usage.total_tokens}")

                return result
            else:
                error_msg = f"API call failed: {response.error_message}"
                logger.error(f"Provider {provider} failed for platform {platform_name}: {error_msg}")
                raise APIError(provider, error_msg)

        except Exception as e:
            error_msg = f"API call exception for {provider}/{platform_name}: {e}"
            logger.error(error_msg)
            raise APIError(provider, error_msg)

    def _validate_article_input(self, article_content: str, article_id: str) -> None:
        """驗證文章輸入"""
        if not article_content or not article_content.strip():
            raise PlatformError("validation", "Article content is empty")

        if not article_id or not article_id.strip():
            raise PlatformError("validation", "Article ID is empty")

        # 基本長度檢查
        content_length = len(article_content.strip())
        if content_length < 50:
            raise PlatformError("validation", f"Article content too short: {content_length} characters")

        if content_length > 100000:  # 100K 字元限制
            logger.warning(f"Article content very long: {content_length} characters")

    async def process_batch(self, articles: List[ArticleInput]) -> Dict[str, List[ProcessResult]]:
        """批量處理多篇文章

        Args:
            articles: 文章列表

        Returns:
            Dict[str, List[ProcessResult]]: 以文章 ID 為 key 的結果字典
        """
        logger.info(f"Starting batch processing - {len(articles)} articles")

        batch_results = {}

        for i, article in enumerate(articles, 1):
            logger.info(f"Processing article {i}/{len(articles)}: {article.id}")

            try:
                results = await self.process_article(article.content, article.id)
                batch_results[article.id] = results
                logger.info(f"Article {article.id} completed - {len(results)} results")

            except Exception as e:
                logger.error(f"Failed to process article {article.id}: {e}")
                batch_results[article.id] = []  # 記錄失敗但繼續處理

        logger.info(f"Batch processing completed - {len(batch_results)} articles processed")
        return batch_results

    def get_platform_info(self) -> Dict[str, Dict[str, Any]]:
        """取得所有平台的資訊"""
        info = {}
        for platform_name, master in self.platform_masters.items():
            info[platform_name] = master.get_platform_info()
        return info

    def get_system_summary(self) -> str:
        """取得系統摘要資訊"""
        enabled_platforms = list(self.platform_masters.keys())
        enabled_apis = self.api_manager.get_enabled_providers()

        summary = f"Platform Router - {len(enabled_platforms)} platforms, {len(enabled_apis)} APIs\n"
        summary += f"Platforms: {', '.join(enabled_platforms)}\n"
        summary += f"APIs: {', '.join(enabled_apis)}\n"
        summary += f"Config: {self.config_manager.config_path}"

        return summary