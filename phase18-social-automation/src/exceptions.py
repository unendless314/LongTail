"""
Phase 18 自定義異常框架

提供統一的錯誤處理和重試機制，包括：
- 基礎異常類別
- 配置錯誤
- API 調用錯誤
- 平台處理錯誤
- 輸出錯誤
"""

from typing import Optional


class Phase18Error(Exception):
    """Phase 18 基礎異常類別"""

    def __init__(self, message: str, details: Optional[str] = None):
        self.message = message
        self.details = details
        super().__init__(self.message)

    def __str__(self) -> str:
        if self.details:
            return f"{self.message} - Details: {self.details}"
        return self.message


class ConfigError(Phase18Error):
    """配置錯誤

    當配置檔案格式錯誤、必要配置缺失或配置驗證失敗時拋出
    """

    def __init__(self, message: str, config_path: Optional[str] = None,
                 missing_key: Optional[str] = None):
        self.config_path = config_path
        self.missing_key = missing_key
        details = []
        if config_path:
            details.append(f"Config file: {config_path}")
        if missing_key:
            details.append(f"Missing key: {missing_key}")
        super().__init__(message, "; ".join(details) if details else None)


class APIError(Phase18Error):
    """API 調用錯誤

    當 API 調用失敗時拋出，包含重試相關資訊
    """

    def __init__(self, provider: str, message: str, retryable: bool = False,
                 http_status: Optional[int] = None,
                 retry_count: int = 0):
        self.provider = provider
        self.retryable = retryable
        self.http_status = http_status
        self.retry_count = retry_count

        details = [f"Provider: {provider}"]
        if http_status:
            details.append(f"HTTP Status: {http_status}")
        if retry_count > 0:
            details.append(f"Retry attempts: {retry_count}")

        super().__init__(message, "; ".join(details))

    def is_rate_limit_error(self) -> bool:
        """判斷是否為 API 速率限制錯誤"""
        return self.http_status in [429, 503] or "rate limit" in self.message.lower()

    def is_quota_exceeded_error(self) -> bool:
        """判斷是否為 API 配額超限錯誤"""
        return self.http_status == 429 or "quota" in self.message.lower()

    def is_timeout_error(self) -> bool:
        """判斷是否為超時錯誤"""
        return "timeout" in self.message.lower() or self.http_status == 408


class PlatformError(Phase18Error):
    """平台處理錯誤

    當平台特定處理失敗時拋出
    """

    def __init__(self, platform: str, message: str,
                 prompt_file: Optional[str] = None):
        self.platform = platform
        self.prompt_file = prompt_file

        details = [f"Platform: {platform}"]
        if prompt_file:
            details.append(f"Prompt file: {prompt_file}")

        super().__init__(message, "; ".join(details))


class OutputError(Phase18Error):
    """輸出錯誤

    當檔案輸出失敗時拋出
    """

    def __init__(self, message: str, file_path: Optional[str] = None,
                 operation: Optional[str] = None):
        self.file_path = file_path
        self.operation = operation

        details = []
        if operation:
            details.append(f"Operation: {operation}")
        if file_path:
            details.append(f"File path: {file_path}")

        super().__init__(message, "; ".join(details) if details else None)


class ValidationError(Phase18Error):
    """驗證錯誤

    當資料驗證失敗時拋出
    """

    def __init__(self, message: str, field: Optional[str] = None,
                 value: Optional[str] = None):
        self.field = field
        self.value = value

        details = []
        if field:
            details.append(f"Field: {field}")
        if value:
            details.append(f"Value: {value}")

        super().__init__(message, "; ".join(details) if details else None)


class ProcessingError(Phase18Error):
    """處理錯誤

    當文章處理過程中發生錯誤時拋出
    """

    def __init__(self, message: str, article_id: Optional[str] = None,
                 stage: Optional[str] = None):
        self.article_id = article_id
        self.stage = stage

        details = []
        if article_id:
            details.append(f"Article ID: {article_id}")
        if stage:
            details.append(f"Processing stage: {stage}")

        super().__init__(message, "; ".join(details) if details else None)


# 異常類別對應的 HTTP 狀態碼和重試策略
RETRYABLE_ERRORS = {
    APIError: {
        'rate_limit': True,
        'timeout': True,
        'network': True,
        'server_error': True,
        'quota_exceeded': False,  # 配額超限不應重試
        'authentication': False,  # 認證錯誤不應重試
    },
    ConfigError: False,  # 配置錯誤不應重試
    PlatformError: False,  # 平台錯誤不應重試
    OutputError: True,  # 輸出錯誤可能是暫時性的
    ValidationError: False,  # 驗證錯誤不應重試
    ProcessingError: False,  # 處理錯誤不應重試
}


def is_retryable_error(error: Exception) -> bool:
    """判斷錯誤是否可重試"""
    if isinstance(error, APIError):
        # API 錯誤有特殊的重試邏輯
        if error.is_quota_exceeded_error() or error.http_status in [401, 403]:
            return False  # 配額或認證錯誤不重試
        if error.is_rate_limit_error() or error.is_timeout_error():
            return True  # 速率限制和超時可重試
        if error.http_status and error.http_status >= 500:
            return True  # 服務器錯誤可重試
        return error.retryable

    error_type = type(error)
    return RETRYABLE_ERRORS.get(error_type, False)


def get_retry_delay(error: Exception, attempt: int, base_delay: float = 1.0) -> float:
    """計算重試延遲時間（指數退避）"""
    if isinstance(error, APIError) and error.is_rate_limit_error():
        # 速率限制錯誤使用較長的延遲
        return min(base_delay * (2 ** attempt) * 2, 60.0)

    # 標準指數退避
    return min(base_delay * (2 ** attempt), 30.0)