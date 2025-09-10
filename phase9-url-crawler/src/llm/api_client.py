"""LLMClient - LLM API 客戶端"""

import logging
import random
import time
from typing import Optional, Callable, Any

from src.config import Config
from src.models import LLMResult
from src.errors import ErrorType


class LLMClient:
    """LLM API 客戶端 - 支援 OpenAI/Anthropic 雙提供商和依賴注入"""
    
    def __init__(self, 
                 provider: Optional[str] = None, 
                 model: Optional[str] = None,
                 temperature: Optional[float] = None,
                 max_completion_tokens: Optional[int] = None,
                 api_key: Optional[str] = None,
                 config: Optional[Config] = None,
                 transport: Optional[Callable[[str, str], str]] = None):
        """初始化 LLM 客戶端
        
        Args:
            provider: LLM 提供商，None 時使用 config.LLM_PROVIDER（預設 openai）
            model: 模型名稱，None 時使用 config.LLM_MODEL（預設 gpt-5-mini）
            temperature: 溫度參數，None 時使用 config.LLM_TEMPERATURE（預設 1.0）
            max_completion_tokens: 最大輸出 token 數，None 時使用 config.LLM_MAX_TOKENS（預設 8000）
            api_key: API Key，None 時根據 provider 使用 config 對應值
            config: 配置實例，None 時創建新 Config 實例
            transport: 可注入的調用實現，用於測試時注入 stub
        """
        # 設定配置實例
        self._config = config or Config()
        
        # 參數優先序：明確參數 > Config > 預設值
        self.provider = provider or self._config.LLM_PROVIDER
        self.model = model or self._config.LLM_MODEL
        self.temperature = temperature if temperature is not None else self._config.LLM_TEMPERATURE
        self.max_completion_tokens = max_completion_tokens or self._config.LLM_MAX_TOKENS
        
        # API Key 處理：明確參數 > config 對應值
        if api_key:
            self.api_key = api_key
        else:
            self.api_key = self._config.get_api_key(self.provider)
        
        # 依賴注入：transport 用於測試時注入 stub
        self._transport = transport
        
        # 初始化內部狀態
        self._client = None  # 延遲初始化的 API 客戶端
        self._logger = logging.getLogger('phase9.llm.api_client')
        
        # 配置驗證
        self._validate_config()
    
    def _validate_config(self) -> None:
        """驗證配置參數，使用標準化 ErrorType（A3 任務）"""
        # 程式錯誤：無效 provider - 直接拋出異常
        if self.provider not in ['openai', 'anthropic']:
            raise ValueError(f"Programmer error - Unsupported provider: {self.provider}")
        
        # 配置錯誤：API Key 缺失
        if not self.api_key:
            self._logger.error(f"API key missing for provider: {self.provider}")
            raise self._create_config_error(f"API key is required for provider: {self.provider}")
        
        # 驗證錯誤：參數範圍
        if not (0 <= self.temperature <= 2):
            self._logger.error(f"Invalid temperature: {self.temperature}")
            raise self._create_validation_error(f"Temperature must be between 0 and 2, got: {self.temperature}")
        
        if self.max_completion_tokens <= 0:
            self._logger.error(f"Invalid max_completion_tokens: {self.max_completion_tokens}")
            raise self._create_validation_error(f"max_completion_tokens must be positive, got: {self.max_completion_tokens}")
        
        self._logger.debug(f"LLMClient initialized: provider={self.provider}, model={self.model}")
    
    def _create_config_error(self, message: str) -> Exception:
        """創建配置錯誤異常"""
        class ConfigError(Exception):
            def __init__(self, msg):
                super().__init__(msg)
                self.error_type = ErrorType.CONFIG_ERROR
        return ConfigError(message)
    
    def _create_validation_error(self, message: str) -> Exception:
        """創建驗證錯誤異常"""
        class ValidationError(Exception):
            def __init__(self, msg):
                super().__init__(msg)
                self.error_type = ErrorType.VALIDATION_ERROR
        return ValidationError(message)
    
    def _create_client(self):
        """延遲初始化 API 客戶端，支援延遲匯入"""
        if self._client is not None:
            return self._client
        
        try:
            if self.provider == 'openai':
                import openai
                self._client = openai.OpenAI(api_key=self.api_key)
            elif self.provider == 'anthropic':
                import anthropic
                self._client = anthropic.Anthropic(api_key=self.api_key)
            else:
                raise ValueError(f"Unsupported provider: {self.provider}")
            
            self._logger.debug(f"Created {self.provider} client")
            return self._client
        
        except ImportError as e:
            self._logger.error(f"Failed to import {self.provider} library: {e}")
            raise ValueError(f"Provider {self.provider} library not available: {e}")
    
    def call_API(self, content: str, prompt: str) -> LLMResult:
        """調用 LLM API，返回結構化數據
        
        Args:
            content: 要處理的 Markdown 內容
            prompt: 系統 prompt 指令
            
        Returns:
            LLMResult: 包含處理結果、狀態和錯誤信息
        """
        try:
            # 長度驗證
            if len(content) > self._config.MAX_CONTENT_LENGTH:
                return LLMResult(
                    processed_content="",
                    status="failed",
                    error=ErrorType.CONTENT_TOO_LARGE.value
                )
            
            # Transport stub 注入（測試用）
            if self._transport:
                response = self._transport(content, prompt)
                return LLMResult(
                    processed_content=response,
                    status="success",
                    error=None
                )
            
            # 建構訊息
            messages = self._build_messages(content, prompt)
            
            # 調用提供商特定實現
            response = self._call_impl(messages, self.max_completion_tokens, self.temperature)
            
            return LLMResult(
                processed_content=response,
                status="success",
                error=None
            )
        
        except Exception as e:
            self._logger.error(f"LLM API call failed: {e}")
            error_type = self._map_exception_to_error_type(e)
            return LLMResult(
                processed_content="",
                status="failed",
                error=error_type.value
            )
    
    def _build_messages(self, content: str, prompt: str) -> list:
        """集中化訊息構建，避免提供商適配器重複代碼
        
        Args:
            content: 用戶內容
            prompt: 系統 prompt
            
        Returns:
            標準化的訊息列表
        """
        return [
            {"role": "system", "content": prompt},
            {"role": "user", "content": content}
        ]
    
    def _call_impl(self, messages: list, max_tokens: int, temperature: float) -> str:
        """統一的提供商調用介面含 429 輕量重試（A2+C4 任務）
        
        Args:
            messages: 標準化訊息列表
            max_tokens: 最大 token 數
            temperature: 溫度參數
            
        Returns:
            LLM 回應內容字串
            
        Raises:
            Exception: 重試耗盡後的最終錯誤
        """
        max_retries = 3
        base_delay = 1  # 秒
        max_delay = 8  # 秒 (實際最大為 4秒，設 8 作為上限)
        
        for attempt in range(max_retries):
            try:
                if self.provider == 'openai':
                    return self._call_openai(messages, max_tokens, temperature)
                elif self.provider == 'anthropic':
                    return self._call_anthropic(messages, max_tokens, temperature)
                else:
                    raise ValueError(f"Unsupported provider: {self.provider}")
            
            except Exception as e:
                error_type = self._map_exception_to_error_type(e)
                
                # 只重試 429 限流錯誤
                if error_type != ErrorType.API_RATE_LIMIT or attempt == max_retries - 1:
                    raise e
                
                # 指數退避 + 抖動
                # attempt=0: 1s, attempt=1: 2s, attempt=2: 4s 
                delay = min(base_delay * (2 ** attempt), max_delay)
                jitter = random.uniform(0.9, 1.1)  # ±10% 抖動
                final_delay = delay * jitter
                
                self._logger.warning(
                    f"Rate limit hit (attempt {attempt + 1}/{max_retries}), "
                    f"retrying in {final_delay:.2f}s: {e}"
                )
                
                time.sleep(final_delay)
        
        # 不應該到達這裡，但為了安全
        raise Exception("Retry logic failed unexpectedly")
    
    def _call_openai(self, messages: list, max_tokens: int, temperature: float) -> str:
        """OpenAI 適配器實現（C2 任務詳細實現）"""
        try:
            client = self._create_client()
            
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_completion_tokens=max_tokens
            )
            
            # 安全性防護：檢查 choices 列表和內容
            if not response.choices or len(response.choices) == 0:
                self._logger.error("OpenAI returned no choices")
                raise ValueError("OpenAI returned no choices - possible API error")
            
            choice = response.choices[0]
            if not hasattr(choice, 'message') or not hasattr(choice.message, 'content'):
                self._logger.error("OpenAI choice missing message/content")
                raise ValueError("OpenAI choice structure invalid")
            
            content = choice.message.content
            if not content or content.strip() == "":
                self._logger.warning("OpenAI returned empty/whitespace content")
                raise ValueError("OpenAI returned empty content")
            
            return content
            
        except Exception as e:
            self._logger.error(f"OpenAI API call failed: {type(e).__name__}: {e}")
            raise
    
    def _call_anthropic(self, messages: list, max_tokens: int, temperature: float) -> str:
        """Anthropic 適配器實現（C3 任務詳細實現）"""
        try:
            client = self._create_client()
            
            # Anthropic 使用不同的訊息格式：system 分離
            system_prompt = messages[0]["content"]
            user_messages = [msg for msg in messages if msg["role"] != "system"]
            
            response = client.messages.create(
                model=self.model,
                system=system_prompt,
                messages=user_messages,
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            # 安全性防護：檢查 content 列表和內容
            if not response.content or len(response.content) == 0:
                self._logger.error("Anthropic returned no content blocks")
                raise ValueError("Anthropic returned no content blocks - possible API error")
            
            content_block = response.content[0]
            if not hasattr(content_block, 'text'):
                self._logger.error("Anthropic content block missing text attribute")
                raise ValueError("Anthropic content block structure invalid")
            
            content = content_block.text
            if not content or content.strip() == "":
                self._logger.warning("Anthropic returned empty/whitespace content")
                raise ValueError("Anthropic returned empty content")
                
            return content
            
        except Exception as e:
            self._logger.error(f"Anthropic API call failed: {type(e).__name__}: {e}")
            raise
    
    def _map_exception_to_error_type(self, exc: Exception) -> ErrorType:
        """映射異常到 LLM 特定 ErrorType（A3 任務實現）
        
        映射規則：
        - 400/401/403 → API_INVALID_REQUEST
        - 429 → API_RATE_LIMIT (可重試)
        - 5xx → API_ERROR (提供商錯誤)
        - connection/timeout → NETWORK_ERROR (傳輸失敗)
        """
        # 自定義配置/驗證錯誤
        if hasattr(exc, 'error_type'):
            return exc.error_type
        
        # HTTP 狀態碼檢查（OpenAI/Anthropic API）
        status_code = None
        if hasattr(exc, 'status_code'):
            status_code = exc.status_code
        elif hasattr(exc, 'response') and hasattr(exc.response, 'status_code'):
            status_code = exc.response.status_code
        
        if status_code:
            if status_code in [400, 401, 403]:
                return ErrorType.API_INVALID_REQUEST
            elif status_code == 429:
                return ErrorType.API_RATE_LIMIT
            elif status_code >= 500:
                return ErrorType.API_ERROR  # 提供商 5xx 錯誤
        
        # 異常名稱檢查
        exc_type_name = exc.__class__.__name__.lower()
        exc_message = str(exc).lower()
        
        # 連接/網路錯誤 (傳輸失敗)
        if any(keyword in exc_type_name for keyword in ['connection', 'timeout', 'network']):
            return ErrorType.NETWORK_ERROR
        
        # 訊息中的狀態碼檢查
        if '429' in exc_message or 'rate limit' in exc_message:
            return ErrorType.API_RATE_LIMIT
        elif any(code in exc_message for code in ['400', '401', '403']):
            return ErrorType.API_INVALID_REQUEST
        elif any(code in exc_message for code in ['500', '502', '503', '504']):
            return ErrorType.API_ERROR
        
        # 預設：LLM 相關錯誤視為 API 錯誤
        return ErrorType.API_ERROR
        
    def get_token_usage(self, prompt: str, completion: str = "") -> dict:
        """計算 prompt 與 completion 的 token 使用量
        
        實現文檔化的確定性規則（B1 任務）：
        - 中文字元：1.5 tokens each
        - 英文單詞：1 token per word  
        - 標點符號：0.25 tokens per char
        - 最小值：1 token

        Args:
            prompt: 輸入文本
            completion: 模型輸出文本，預設為空字串

        Returns:
            dict: {
                "prompt_tokens": int,
                "completion_tokens": int, 
                "total_tokens": int,
            }
        """
        prompt_tokens = self._count_tokens(prompt)
        completion_tokens = self._count_tokens(completion) if completion else 0
        
        return {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        }
    
    def _count_tokens(self, text: str) -> int:
        """確定性 token 計算實現（B1 任務）"""
        if not text:
            return 1  # 最小值 1
        
        cn_count = self._count_chinese_chars(text)
        en_count = self._count_english_words(text) 
        punct_count = self._count_punctuation(text)
        
        total_tokens = cn_count * 1.5 + en_count * 1 + punct_count * 0.25
        
        return max(1, int(total_tokens))  # 最小值 1
    
    def _count_chinese_chars(self, text: str) -> int:
        """計算中文字元數量（B1 helper 方法）"""
        import re
        return len(re.findall(r'[\u4e00-\u9fff]', text))
    
    def _count_english_words(self, text: str) -> int:
        """計算英文單詞數量（B1 helper 方法）"""
        import re
        words = re.findall(r'[a-zA-Z]+', text)
        return len(words)
    
    def _count_punctuation(self, text: str) -> int:
        """計算標點符號數量（B1 helper 方法）"""
        import re
        punctuation = re.findall(r'[^\w\s\u4e00-\u9fff]', text)
        return len(punctuation)
