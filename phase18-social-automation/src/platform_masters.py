"""
通用平台處理器

實現配置驅動的平台內容處理，支援：
- 動態 prompt 載入和格式化
- 零程式碼平台擴展
- 統一的平台處理接口
- 完整的錯誤處理和驗證
"""

import os
import logging
from typing import Dict, Any, List
from pathlib import Path

from .exceptions import PlatformError


logger = logging.getLogger(__name__)


class UniversalPlatformMaster:
    """通用平台處理器 - 支援任意平台的動態配置"""

    def __init__(self, platform_name: str, config: Dict[str, Any]):
        """
        初始化平台處理器

        Args:
            platform_name: 平台名稱（如 "Twitter", "LinkedIn", "IG"）
            config: 平台配置字典，包含 system_prompt_file 和 enabled 等

        Raises:
            PlatformError: 配置錯誤或檔案載入失敗
        """
        self.platform_name = platform_name
        self.config = config
        self.enabled = config.get('enabled', True)

        # 載入 system prompt 模板
        try:
            prompt_file = config['system_prompt_file']
            self.prompt_template = self._load_prompt(prompt_file)
            logger.info(f"Platform master '{platform_name}' initialized successfully")
        except Exception as e:
            error_msg = f"Failed to initialize platform master '{platform_name}': {e}"
            logger.error(error_msg)
            raise PlatformError(platform_name, error_msg, prompt_file=config.get('system_prompt_file'))

    def prepare_prompt(self, article_content: str) -> str:
        """
        準備平台 prompt - 將文章內容插入到 prompt 模板中

        Args:
            article_content: 文章內容（Markdown 格式）

        Returns:
            str: 完整的 prompt，可直接用於 API 調用

        Raises:
            PlatformError: Prompt 格式化失敗
        """
        try:
            # 使用安全的字串替換方法，避免文章中的大括號被誤認為格式化佔位符
            formatted_prompt = self.prompt_template.replace("{article_content}", article_content)

            logger.debug(f"Prompt prepared for platform '{self.platform_name}', "
                        f"article length: {len(article_content)}, "
                        f"prompt length: {len(formatted_prompt)}")

            return formatted_prompt

        except KeyError as e:
            error_msg = f"Prompt template missing placeholder: {e}"
            logger.error(f"Platform '{self.platform_name}' - {error_msg}")
            raise PlatformError(self.platform_name, error_msg)

        except Exception as e:
            error_msg = f"Failed to format prompt for platform '{self.platform_name}': {e}"
            logger.error(error_msg)
            raise PlatformError(self.platform_name, error_msg)

    def prepare_messages(self, article_content: str) -> tuple[str, str]:
        """
        準備分離的 system prompt 和 user content

        Args:
            article_content: 文章內容（Markdown 格式）

        Returns:
            tuple[str, str]: (system_prompt, user_message)

        Raises:
            PlatformError: Prompt 處理失敗
        """
        try:
            # 檢查 prompt 模板中是否包含 {article_content} 佔位符
            if "{article_content}" not in self.prompt_template:
                # 如果沒有佔位符，整個模板作為 system prompt
                system_prompt = self.prompt_template
                user_message = article_content
            else:
                # 分離 system prompt 和 user content
                # 找到 {article_content} 佔位符的位置
                parts = self.prompt_template.split("{article_content}")

                if len(parts) == 2:
                    # 正常情況：只有一個 {article_content} 佔位符
                    system_prompt = parts[0].strip()
                    suffix = parts[1].strip()

                    # user_message 就是文章內容
                    # 如果模板中 {article_content} 後面還有內容，將其作為 user_message 的前綴
                    if suffix:
                        user_message = f"{article_content}\n\n{suffix}"
                    else:
                        user_message = article_content
                else:
                    # 異常情況：多個 {article_content} 佔位符，回退到舊方法
                    logger.warning(f"Platform '{self.platform_name}' has multiple {{article_content}} placeholders, "
                                 f"falling back to combined prompt")
                    system_prompt = self.prompt_template.replace("{article_content}", "").strip()
                    user_message = article_content

            logger.debug(f"Messages prepared for platform '{self.platform_name}', "
                        f"system prompt length: {len(system_prompt)}, "
                        f"user message length: {len(user_message)}")

            return system_prompt, user_message

        except Exception as e:
            error_msg = f"Failed to prepare messages for platform '{self.platform_name}': {e}"
            logger.error(error_msg)
            raise PlatformError(self.platform_name, error_msg)

    def get_output_filename(self, article_id: str) -> str:
        """
        生成輸出檔名

        Args:
            article_id: 文章 ID（如 "2370"）

        Returns:
            str: 格式化的檔名（如 "2370_Twitter.md"）
        """
        filename = f"{article_id}_{self.platform_name}.md"
        logger.debug(f"Generated filename: {filename}")
        return filename

    def get_platform_info(self) -> Dict[str, Any]:
        """
        取得平台資訊

        Returns:
            Dict[str, Any]: 平台配置和狀態資訊
        """
        return {
            "platform_name": self.platform_name,
            "enabled": self.enabled,
            "prompt_file": self.config.get('system_prompt_file'),
            "prompt_loaded": hasattr(self, 'prompt_template'),
            "prompt_length": len(self.prompt_template) if hasattr(self, 'prompt_template') else 0,
            "config": self.config
        }

    def validate_content(self, article_content: str) -> bool:
        """
        驗證文章內容是否適合處理

        Args:
            article_content: 文章內容

        Returns:
            bool: 是否通過驗證

        Raises:
            PlatformError: 內容驗證失敗
        """
        try:
            # 檢查內容是否為空
            if not article_content or not article_content.strip():
                raise PlatformError(self.platform_name, "Article content is empty")

            # 檢查內容長度（避免過短或過長）
            content_length = len(article_content.strip())
            if content_length < 50:
                raise PlatformError(self.platform_name, f"Article content too short: {content_length} characters")

            if content_length > 50000:  # 50K 字元限制
                logger.warning(f"Article content very long: {content_length} characters")

            # 檢查是否包含基本的文字內容（非純空白或符號）
            import re
            text_content = re.sub(r'[^\w\s]', '', article_content)
            if len(text_content.strip()) < 20:
                raise PlatformError(self.platform_name, "Article content appears to contain insufficient text")

            logger.debug(f"Content validation passed for platform '{self.platform_name}', "
                        f"length: {content_length}")
            return True

        except PlatformError:
            raise
        except Exception as e:
            error_msg = f"Content validation failed for platform '{self.platform_name}': {e}"
            logger.error(error_msg)
            raise PlatformError(self.platform_name, error_msg)

    def _load_prompt(self, prompt_file: str) -> str:
        """
        載入 system prompt 檔案

        Args:
            prompt_file: Prompt 檔案路徑（絕對路徑）

        Returns:
            str: Prompt 模板內容

        Raises:
            PlatformError: 檔案載入失敗
        """
        try:
            prompt_path = Path(prompt_file)

            if not prompt_path.exists():
                raise FileNotFoundError(f"Prompt file not found: {prompt_file}")

            if not prompt_path.is_file():
                raise ValueError(f"Prompt path is not a file: {prompt_file}")

            # 讀取檔案內容
            with open(prompt_path, 'r', encoding='utf-8') as f:
                content = f.read()

            if not content.strip():
                raise ValueError(f"Prompt file is empty: {prompt_file}")

            # 檢查是否包含必要的佔位符
            if '{article_content}' not in content:
                raise ValueError(f"Prompt file missing '{{article_content}}' placeholder: {prompt_file}")

            logger.debug(f"Loaded prompt file: {prompt_file}, length: {len(content)}")
            return content

        except Exception as e:
            error_msg = f"Failed to load prompt file '{prompt_file}': {e}"
            logger.error(error_msg)
            raise PlatformError(self.platform_name if hasattr(self, 'platform_name') else "Unknown", error_msg, prompt_file=prompt_file)

    def is_enabled(self) -> bool:
        """檢查平台是否已啟用"""
        return self.enabled

    def get_prompt_preview(self, max_length: int = 200) -> str:
        """
        取得 prompt 預覽（用於調試和驗證）

        Args:
            max_length: 預覽的最大長度

        Returns:
            str: Prompt 模板的前段預覽
        """
        if not hasattr(self, 'prompt_template'):
            return "Prompt not loaded"

        preview = self.prompt_template[:max_length]
        if len(self.prompt_template) > max_length:
            preview += "..."

        return preview

    def __str__(self) -> str:
        """字串表示"""
        status = "enabled" if self.enabled else "disabled"
        return f"UniversalPlatformMaster(platform='{self.platform_name}', status={status})"

    def __repr__(self) -> str:
        """詳細表示"""
        return (f"UniversalPlatformMaster(platform_name='{self.platform_name}', "
                f"enabled={self.enabled}, "
                f"prompt_loaded={hasattr(self, 'prompt_template')})")


class PlatformMasterFactory:
    """平台處理器工廠類 - 簡化平台處理器的創建"""

    @staticmethod
    def create_platform_master(platform_name: str, config: Dict[str, Any]) -> UniversalPlatformMaster:
        """
        創建平台處理器實例

        Args:
            platform_name: 平台名稱
            config: 平台配置

        Returns:
            UniversalPlatformMaster: 平台處理器實例

        Raises:
            PlatformError: 創建失敗
        """
        try:
            return UniversalPlatformMaster(platform_name, config)
        except Exception as e:
            error_msg = f"Failed to create platform master for '{platform_name}': {e}"
            logger.error(error_msg)
            raise PlatformError(platform_name, error_msg)

    @staticmethod
    def create_all_enabled_masters(platforms_config: Dict[str, Dict[str, Any]]) -> Dict[str, UniversalPlatformMaster]:
        """
        批量創建所有啟用的平台處理器

        Args:
            platforms_config: 所有平台的配置字典

        Returns:
            Dict[str, UniversalPlatformMaster]: 平台名稱到處理器的映射

        Raises:
            PlatformError: 批量創建失敗
        """
        masters = {}
        failed_platforms = []

        for platform_name, platform_config in platforms_config.items():
            if not platform_config.get('enabled', False):
                logger.debug(f"Skipping disabled platform: {platform_name}")
                continue

            try:
                master = PlatformMasterFactory.create_platform_master(platform_name, platform_config)
                masters[platform_name] = master
                logger.info(f"Created platform master for: {platform_name}")
            except Exception as e:
                logger.error(f"Failed to create platform master for {platform_name}: {e}")
                failed_platforms.append(platform_name)

        if failed_platforms and not masters:
            # 所有平台都失敗了
            raise PlatformError("BatchOperation", f"Failed to create any platform masters. Failed platforms: {failed_platforms}")

        if failed_platforms:
            # 部分平台失敗，記錄警告但繼續
            logger.warning(f"Some platforms failed to initialize: {failed_platforms}")

        logger.info(f"Successfully created {len(masters)} platform masters: {list(masters.keys())}")
        return masters

    @staticmethod
    def get_enabled_platforms(platforms_config: Dict[str, Dict[str, Any]]) -> List[str]:
        """
        從配置中取得已啟用的平台名稱

        Args:
            platforms_config: 平台配置字典

        Returns:
            List[str]: 已啟用的平台名稱列表
        """
        enabled_platforms = []
        for platform_name, config in platforms_config.items():
            if config.get('enabled', False):
                enabled_platforms.append(platform_name)

        logger.debug(f"Found {len(enabled_platforms)} enabled platforms: {enabled_platforms}")
        return enabled_platforms

    @staticmethod
    def get_all_platforms(platforms_config: Dict[str, Dict[str, Any]]) -> List[str]:
        """
        從配置中取得所有平台名稱（不論是否啟用）

        Args:
            platforms_config: 平台配置字典

        Returns:
            List[str]: 所有平台名稱列表
        """
        all_platforms = list(platforms_config.keys())
        logger.debug(f"Found {len(all_platforms)} total platforms: {all_platforms}")
        return all_platforms