"""
Error classification and handling utilities for Phase 9 URL Crawler.
Provides consistent error types and retry decision logic.
"""

from enum import Enum
from typing import Union
import re
import unicodedata


class ErrorType(Enum):
    """Standardized error types for consistent handling across modules."""
    
    # Network and HTTP errors
    NETWORK_ERROR = "network_error"
    TIMEOUT_ERROR = "timeout_error" 
    HTTP_404_ERROR = "http_404_error"
    HTTP_403_ERROR = "http_403_error"
    HTTP_429_ERROR = "http_429_error"  # Rate limiting
    HTTP_503_ERROR = "http_503_error"
    
    # Content and parsing errors
    PARSE_ERROR = "parse_error"
    CONTENT_TOO_LARGE = "content_too_large"
    INVALID_CONTENT = "invalid_content"
    
    # LLM API errors
    API_ERROR = "api_error"
    API_RATE_LIMIT = "api_rate_limit"
    API_INVALID_REQUEST = "api_invalid_request"
    
    # Storage and filesystem errors
    STORAGE_ERROR = "storage_error"
    FILE_PERMISSION_ERROR = "file_permission_error"
    DISK_FULL_ERROR = "disk_full_error"
    
    # Configuration and validation errors
    CONFIG_ERROR = "config_error"
    VALIDATION_ERROR = "validation_error"


class FileSystemError(Exception):
    """Custom exception for storage and filesystem operations."""
    
    def __init__(self, path: str, operation: str, error_type: ErrorType, message: str):
        """
        Initialize FileSystemError with detailed context.
        
        Args:
            path: The file path involved in the operation
            operation: The operation being performed (e.g., 'write', 'create_directory')
            error_type: The specific ErrorType classification
            message: Human-readable error message
        """
        self.path = path
        self.operation = operation
        self.error_type = error_type
        self.message = message
        super().__init__(f"{operation} failed for {path}: {message}")


class RetryPolicy:
    """Defines which error types should be retried."""
    
    RETRYABLE_ERRORS = {
        ErrorType.NETWORK_ERROR,
        ErrorType.TIMEOUT_ERROR,
        ErrorType.HTTP_429_ERROR,
        ErrorType.HTTP_503_ERROR,
        ErrorType.API_RATE_LIMIT,
    }
    
    NON_RETRYABLE_ERRORS = {
        ErrorType.HTTP_404_ERROR,
        ErrorType.HTTP_403_ERROR,
        ErrorType.PARSE_ERROR,
        ErrorType.API_INVALID_REQUEST,
        ErrorType.CONFIG_ERROR,
        ErrorType.VALIDATION_ERROR,
        ErrorType.STORAGE_ERROR,
        ErrorType.FILE_PERMISSION_ERROR,
        ErrorType.DISK_FULL_ERROR,
    }
    
    @classmethod
    def should_retry(cls, error_type: Union[ErrorType, str]) -> bool:
        """Determine if an error type should be retried."""
        if isinstance(error_type, str):
            try:
                error_type = ErrorType(error_type)
            except ValueError:
                return False
        
        return error_type in cls.RETRYABLE_ERRORS


class FileNameUtils:
    """Utilities for safe filename generation and sanitization."""
    
    MAX_FILENAME_LENGTH = 200
    SAFE_CHARS_PATTERN = re.compile(r'[^\w\-_\.]')
    
    @classmethod
    def sanitize_title(cls, title: str) -> str:
        """
        Sanitize title for safe filename usage.
        
        Rules:
        1. Unicode NFKD normalization
        2. Convert to lowercase
        3. Replace spaces with hyphens
        4. Remove non-printable and unsafe characters
        5. Limit length to MAX_FILENAME_LENGTH
        6. Remove leading/trailing hyphens
        
        Args:
            title: Raw title string
            
        Returns:
            Sanitized filename-safe string
        """
        if not title:
            return "untitled"
        
        # Unicode normalization and lowercase
        normalized = unicodedata.normalize('NFKD', title).lower()
        
        # Replace spaces with hyphens
        sanitized = normalized.replace(' ', '-')
        
        # Remove unsafe characters (keep only word chars, hyphens, underscores, dots)
        sanitized = cls.SAFE_CHARS_PATTERN.sub('', sanitized)
        
        # Remove multiple consecutive hyphens
        sanitized = re.sub(r'-+', '-', sanitized)
        
        # Limit length
        if len(sanitized) > cls.MAX_FILENAME_LENGTH:
            sanitized = sanitized[:cls.MAX_FILENAME_LENGTH]
        
        # Remove leading/trailing hyphens
        sanitized = sanitized.strip('-')
        
        # Fallback if empty after sanitization
        if not sanitized:
            return "untitled"
        
        return sanitized
    
    @classmethod
    def generate_raw_filename(cls, article_id: int, project: str, title: str) -> str:
        """Generate filename for raw markdown: {id}_{project}_{safe_title}.md"""
        safe_project = cls.sanitize_title(project)
        safe_title = cls.sanitize_title(title)
        return f"{article_id}_{safe_project}_{safe_title}.md"
    
    @classmethod
    def generate_processed_filename(cls, article_id: int, project: str, title: str) -> str:
        """Generate filename for processed data: {id}_{project}_{safe_title}_processed.md"""
        safe_project = cls.sanitize_title(project)
        safe_title = cls.sanitize_title(title)
        return f"{article_id}_{safe_project}_{safe_title}_processed.md"
    
    @classmethod
    def handle_filename_collision(cls, filepath: str, strategy: str = "overwrite") -> str:
        """
        Handle filename collision based on strategy.
        
        Args:
            filepath: Target file path
            strategy: 'overwrite' | 'skip' | 'increment'
            
        Returns:
            Final filepath to use
            
        Raises:
            ValueError: If strategy is not recognized
        """
        from pathlib import Path
        
        path = Path(filepath)
        
        if strategy == "overwrite" or not path.exists():
            return filepath
        elif strategy == "skip":
            return filepath  # Caller should check existence and handle skip
        elif strategy == "increment":
            if not path.exists():
                return filepath
                
            # Find next available filename with _N suffix
            base_stem = path.stem
            suffix = path.suffix
            parent = path.parent
            
            counter = 1
            while True:
                new_name = f"{base_stem}_{counter}{suffix}"
                new_path = parent / new_name
                if not new_path.exists():
                    return str(new_path)
                counter += 1
                
                # Safety check to avoid infinite loop
                if counter > 9999:
                    raise FileSystemError(
                        str(path), 
                        "increment_filename",
                        ErrorType.STORAGE_ERROR,
                        "Too many filename collisions, reached maximum counter of 9999"
                    )
        else:
            raise ValueError(f"Unknown collision strategy: {strategy}")
    
    @classmethod 
    def map_os_error_to_error_type(cls, error: OSError) -> ErrorType:
        """Map OSError subclasses to appropriate ErrorType."""
        if isinstance(error, PermissionError):
            return ErrorType.FILE_PERMISSION_ERROR
        elif hasattr(error, 'errno') and error.errno == 28:  # ENOSPC - No space left on device
            return ErrorType.DISK_FULL_ERROR
        else:
            return ErrorType.STORAGE_ERROR


def map_http_status_to_error_type(status: int) -> ErrorType:
    """
    Map HTTP status codes to appropriate ErrorType for centralized error handling.
    
    Args:
        status: HTTP status code (e.g., 404, 403, 503, 429)
        
    Returns:
        Corresponding ErrorType for the status code
        
    Examples:
        >>> map_http_status_to_error_type(404)
        ErrorType.HTTP_404_ERROR
        >>> map_http_status_to_error_type(503)  
        ErrorType.HTTP_503_ERROR
    """
    status_mapping = {
        403: ErrorType.HTTP_403_ERROR,
        404: ErrorType.HTTP_404_ERROR,
        429: ErrorType.HTTP_429_ERROR,
        503: ErrorType.HTTP_503_ERROR,
    }
    
    # Return specific mapping or default to generic network error
    return status_mapping.get(status, ErrorType.NETWORK_ERROR)


def map_exception_to_error_type(exc: Exception) -> ErrorType:
    """
    Map exceptions to appropriate ErrorType for centralized error classification.
    
    This function centralizes the logic for converting various exceptions (especially
    from crawl4ai and network libraries) into our standardized ErrorType enum.
    
    Args:
        exc: Exception instance to classify
        
    Returns:
        Corresponding ErrorType for the exception
        
    Examples:
        >>> import requests
        >>> map_exception_to_error_type(requests.exceptions.Timeout())
        ErrorType.TIMEOUT_ERROR
        >>> map_exception_to_error_type(requests.exceptions.ConnectionError())
        ErrorType.NETWORK_ERROR
    """
    # Import errors (missing dependencies) - check first before string analysis
    if isinstance(exc, ImportError):
        return ErrorType.NETWORK_ERROR  # Import errors in crawling context treated as network issues
    
    # Specific OSError subclasses that should not be treated as file system errors
    if isinstance(exc, TimeoutError):
        return ErrorType.TIMEOUT_ERROR
    if isinstance(exc, ConnectionError):
        return ErrorType.NETWORK_ERROR
    
    # File system errors - check early before message parsing (after specific network errors)
    if isinstance(exc, OSError):
        return FileNameUtils.map_os_error_to_error_type(exc)
    
    # Convert exception type name to string for classification
    exc_type_name = exc.__class__.__name__.lower()
    
    # Timeout-related exceptions
    if 'timeout' in exc_type_name:
        return ErrorType.TIMEOUT_ERROR
    
    # Connection/network-related exceptions
    if any(keyword in exc_type_name for keyword in ['connection', 'network', 'socket']):
        return ErrorType.NETWORK_ERROR
    
    # HTTP-related exceptions - check if status code is available
    if hasattr(exc, 'response') and hasattr(exc.response, 'status_code'):
        return map_http_status_to_error_type(exc.response.status_code)
    
    # Check exception message for HTTP status codes
    exc_message = str(exc).lower()
    if '404' in exc_message or 'not found' in exc_message:
        return ErrorType.HTTP_404_ERROR
    elif '403' in exc_message or 'forbidden' in exc_message:
        return ErrorType.HTTP_403_ERROR
    elif '429' in exc_message or 'rate limit' in exc_message or 'too many requests' in exc_message:
        return ErrorType.HTTP_429_ERROR
    elif '503' in exc_message or 'service unavailable' in exc_message:
        return ErrorType.HTTP_503_ERROR
    
    # Content/parsing related
    if any(keyword in exc_type_name for keyword in ['parse', 'decode', 'json', 'xml']):
        return ErrorType.PARSE_ERROR
    
    # Default fallback for crawling context - unknown exceptions are likely network-related
    return ErrorType.NETWORK_ERROR