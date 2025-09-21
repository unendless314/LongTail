#!/usr/bin/env python3
"""
篩選器配置管理器

負責載入和管理 Stage1 篩選器的所有配置，包括：
- 系統提示詞載入
- Token 限制設定
- 提示詞檔案處理

從 Stage1Filter 提取出的配置管理邏輯。
"""

import logging
from pathlib import Path
from typing import Optional

try:
    from ...utils.config_loader import get_config, get_config_error
except ImportError:
    from utils.config_loader import get_config, get_config_error

ConfigError = get_config_error()
logger = logging.getLogger(__name__)


class PromptConfig:
    """篩選器配置管理器"""
    
    def __init__(self):
        """初始化配置管理器"""
        pass
    
    def load_system_prompt(self, custom_prompt: str = "") -> str:
        """
        載入系統提示詞
        
        優先級：
        1. 自定義提示詞 (custom_prompt)
        2. 配置檔案中指定的提示詞檔案
        3. 預設提示詞檔案
        4. 內建預設提示詞
        
        Args:
            custom_prompt: 自定義提示詞（可選）
            
        Returns:
            str: 系統提示詞
        """
        if custom_prompt:
            logger.debug("使用自定義系統提示詞")
            return custom_prompt
        
        try:
            # 從配置讀取提示詞設定
            config = get_config()
            prompt_config = config.get_prompt_config()
            
            # 獲取提示詞檔案路徑
            prompt_file = prompt_config.get('stage1_system_prompt_file', 'prompts/stage1_system.txt')
            
            # 預設提示詞
            default_prompt = """你是專業 Web3 內容分析師。請分析文章是否描述新加密貨幣項目發布。

判斷標準：
• relevant: 明確的新項目/代幣發布、IDO/ICO 公告、項目啟動
• irrelevant: 技術討論、市場分析、教育內容、舊項目更新
• uncertain: 可能相關但資訊不足

JSON 回應：
{"result": "relevant|irrelevant|uncertain", "confidence": "high|medium|low"}"""
            
            # 載入提示詞檔案
            return self._load_prompt_from_file(prompt_file, default_prompt)
            
        except (ConfigError, Exception) as e:
            logger.warning(f"配置載入失敗，使用預設提示詞: {e}")
            return self._get_default_system_prompt()
    
    def load_max_tokens(self, custom_max_tokens: Optional[int] = None, llm_client = None) -> int:
        """
        載入最大 token 限制設定 (DEPRECATED)
        
        ⚠️ 已廢棄：請使用 LLMParams.get_max_tokens(llm_client) 
        
        Args:
            custom_max_tokens: 自定義 token 限制（可選）
            llm_client: LLM 客戶端實例（用於推導正確配置）
            
        Returns:
            int: 最大 token 限制
        """
        if custom_max_tokens is not None:
            logger.debug(f"使用自定義 max_tokens: {custom_max_tokens}")
            return custom_max_tokens
        
        # 新邏輯：使用 LLMParams（若提供 llm_client 則優先使用）
        try:
            if llm_client is not None:
                from .llm_params import LLMParams
                return LLMParams.get_max_tokens(llm_client)
            else:
                from .llm_params import LLMParams
                return LLMParams.get_max_tokens()
        except Exception as e:
            logger.warning(f"LLMParams 獲取失敗，嘗試舊邏輯: {e}")
        
        # 舊邏輯保持向後兼容
        try:
            # 從配置讀取 token 設定
            config = get_config()
            
            # 舊邏輯（回退）：使用 OpenAI llm_config，若不存在則退回 200
            try:
                llm_config = config.get_llm_config('openai')
                max_tokens = llm_config.get('max_tokens', 200)
            except Exception:
                max_tokens = 200
            
            logger.debug(f"從配置載入 max_tokens: {max_tokens}")
            return max_tokens
            
        except (ConfigError, Exception) as e:
            logger.warning(f"配置載入失敗，使用預設 max_tokens: {e}")
            return 200  # 預設值
    
    def _load_prompt_from_file(self, prompt_file: str, default_prompt: str) -> str:
        """
        從檔案載入提示詞，失敗時使用預設提示詞
        
        Args:
            prompt_file: 提示詞檔案路徑
            default_prompt: 預設提示詞
            
        Returns:
            str: 載入的提示詞
        """
        try:
            # 嘗試讀取提示詞檔案
            prompt_path = Path(prompt_file)
            if prompt_path.exists():
                content = prompt_path.read_text(encoding='utf-8').strip()
                if content:
                    logger.debug(f"成功載入提示詞檔案: {prompt_file}")
                    return content
                else:
                    logger.warning(f"提示詞檔案為空: {prompt_file}")
            else:
                logger.warning(f"提示詞檔案不存在: {prompt_file}")
                
        except Exception as e:
            logger.error(f"讀取提示詞檔案失敗 {prompt_file}: {e}")
        
        # 使用預設提示詞
        logger.debug("使用預設系統提示詞")
        return default_prompt
    
    def _get_default_system_prompt(self) -> str:
        """獲取內建預設系統提示詞"""
        return """你是專業 Web3 內容分析師。請分析文章是否描述新加密貨幣項目發布。

判斷標準：
• relevant: 明確的新項目/代幣發布、IDO/ICO 公告、項目啟動
• irrelevant: 技術討論、市場分析、教育內容、舊項目更新
• uncertain: 可能相關但資訊不足

JSON 回應：
{"result": "relevant|irrelevant|uncertain", "confidence": "high|medium|low"}"""
