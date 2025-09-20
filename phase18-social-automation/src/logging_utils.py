"""
Phase 18 日誌和監控工具

提供統一的日誌系統和 Token 使用追蹤功能，包括：
- 日誌系統初始化
- Token 使用統計
- API 調用監控
- 效能指標收集
"""

import logging
import os
import time
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from .data_models import LoggingConfig, TokenUsage


def setup_logging(config_manager, log_level: Optional[str] = None) -> None:
    """初始化日誌系統

    Args:
        config_manager: 配置管理器或 LoggingConfig 物件
        log_level: 可選的日誌級別覆蓋
    """
    # 兼容性處理：支援直接傳入 LoggingConfig 或 ConfigManager
    if hasattr(config_manager, 'get_logging_config'):
        # ConfigManager 物件
        config = config_manager.get_logging_config()
    else:
        # LoggingConfig 物件
        config = config_manager

    # 覆蓋日誌級別（如果提供）
    if log_level:
        config.level = log_level
    # 確保日誌目錄存在
    if config.file_enabled:
        log_path = Path(config.file_path)
        log_path.parent.mkdir(parents=True, exist_ok=True)

    # 清除現有的 handlers
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # 設定基礎配置
    log_level = getattr(logging, config.level.upper(), logging.INFO)

    # 格式化器
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 控制台輸出
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # 檔案輸出 (只記錄 WARNING 以上的重要訊息)
    if config.file_enabled:
        file_handler = logging.FileHandler(config.file_path, encoding='utf-8')
        file_handler.setLevel(logging.WARNING)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # 設定根日誌級別
    root_logger.setLevel(log_level)

    # 記錄日誌系統啟動
    logger = logging.getLogger(__name__)
    logger.info(f"日誌系統已啟動 - 級別: {config.level}, 檔案輸出: {config.file_enabled}")
    if config.file_enabled:
        logger.info(f"日誌檔案: {config.file_path}")


class TokenTracker:
    """Token 使用追蹤器

    追蹤和統計 API 調用的 token 使用情況，提供成本監控和效能分析
    """

    def __init__(self):
        self.api_calls = 0
        self.token_usage = {"input": 0, "output": 0}
        self.provider_stats: Dict[str, Dict[str, int]] = {}
        self.call_history: list = []
        self.start_time = time.time()
        self.logger = logging.getLogger(f"{__name__}.TokenTracker")

    def log_api_call(self, provider: str, input_tokens: int, output_tokens: int,
                     processing_time: float = 0.0, platform: Optional[str] = None) -> None:
        """記錄 API 調用和 token 使用

        Args:
            provider: API 提供者名稱 (gemini/chatgpt)
            input_tokens: 輸入 token 數量
            output_tokens: 輸出 token 數量
            processing_time: 處理時間（秒）
            platform: 平台名稱（可選）
        """
        self.api_calls += 1
        self.token_usage["input"] += input_tokens
        self.token_usage["output"] += output_tokens

        # 按提供者統計
        if provider not in self.provider_stats:
            self.provider_stats[provider] = {
                "calls": 0,
                "input": 0,
                "output": 0,
                "processing_time": 0.0
            }

        self.provider_stats[provider]["calls"] += 1
        self.provider_stats[provider]["input"] += input_tokens
        self.provider_stats[provider]["output"] += output_tokens
        self.provider_stats[provider]["processing_time"] += processing_time

        # 記錄調用歷史
        call_record = {
            "timestamp": datetime.now(),
            "provider": provider,
            "platform": platform,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "processing_time": processing_time
        }
        self.call_history.append(call_record)

        # 記錄日誌
        platform_info = f" (平台: {platform})" if platform else ""
        self.logger.info(
            f"API 調用完成{platform_info} - "
            f"提供者: {provider}, "
            f"Token: {input_tokens:,}/{output_tokens:,}, "
            f"處理時間: {processing_time:.2f}s, "
            f"總調用: {self.api_calls}"
        )

    def log_token_usage(self, token_usage: TokenUsage, provider: str,
                       processing_time: float = 0.0, platform: Optional[str] = None) -> None:
        """使用 TokenUsage 物件記錄調用

        Args:
            token_usage: TokenUsage 物件
            provider: API 提供者名稱
            processing_time: 處理時間（秒）
            platform: 平台名稱（可選）
        """
        self.log_api_call(
            provider=provider,
            input_tokens=token_usage.input_tokens,
            output_tokens=token_usage.output_tokens,
            processing_time=processing_time,
            platform=platform
        )

    def get_summary(self) -> str:
        """取得使用統計摘要"""
        total_tokens = self.token_usage["input"] + self.token_usage["output"]
        elapsed_time = time.time() - self.start_time

        return (
            f"Token 使用統計 - "
            f"總調用: {self.api_calls}, "
            f"總 Token: {total_tokens:,} "
            f"(輸入: {self.token_usage['input']:,}, "
            f"輸出: {self.token_usage['output']:,}), "
            f"運行時間: {elapsed_time:.1f}s"
        )

    def get_provider_summary(self, provider: str) -> str:
        """取得特定提供者的統計摘要"""
        if provider not in self.provider_stats:
            return f"提供者 {provider} 無調用記錄"

        stats = self.provider_stats[provider]
        total_tokens = stats["input"] + stats["output"]
        avg_processing_time = (
            stats["processing_time"] / stats["calls"]
            if stats["calls"] > 0 else 0
        )

        return (
            f"{provider} 統計 - "
            f"調用: {stats['calls']}, "
            f"Token: {total_tokens:,} "
            f"(輸入: {stats['input']:,}, 輸出: {stats['output']:,}), "
            f"平均處理時間: {avg_processing_time:.2f}s"
        )

    def get_detailed_stats(self) -> Dict[str, Any]:
        """取得詳細統計資料"""
        elapsed_time = time.time() - self.start_time

        return {
            "total_calls": self.api_calls,
            "total_tokens": {
                "input": self.token_usage["input"],
                "output": self.token_usage["output"],
                "total": self.token_usage["input"] + self.token_usage["output"]
            },
            "provider_stats": self.provider_stats.copy(),
            "elapsed_time": elapsed_time,
            "calls_per_minute": self.api_calls / (elapsed_time / 60) if elapsed_time > 0 else 0,
            "tokens_per_minute": (self.token_usage["input"] + self.token_usage["output"]) / (elapsed_time / 60) if elapsed_time > 0 else 0
        }

    def reset(self) -> None:
        """重置統計資料"""
        self.api_calls = 0
        self.token_usage = {"input": 0, "output": 0}
        self.provider_stats.clear()
        self.call_history.clear()
        self.start_time = time.time()
        self.logger.info("Token 追蹤器已重置")

    def export_history(self, file_path: str) -> None:
        """匯出調用歷史到檔案"""
        import json

        # 準備可序列化的資料
        history_data = []
        for record in self.call_history:
            history_data.append({
                "timestamp": record["timestamp"].isoformat(),
                "provider": record["provider"],
                "platform": record["platform"],
                "input_tokens": record["input_tokens"],
                "output_tokens": record["output_tokens"],
                "processing_time": record["processing_time"]
            })

        export_data = {
            "summary": self.get_detailed_stats(),
            "call_history": history_data
        }

        # 確保目錄存在
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)

        # 寫入檔案
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)

        self.logger.info(f"調用歷史已匯出至: {file_path}")


def get_logger(name: str) -> logging.Logger:
    """取得指定名稱的 logger

    Args:
        name: logger 名稱

    Returns:
        logging.Logger: 配置好的 logger
    """
    return logging.getLogger(name)


def log_system_info(config_file: str, input_folder: str,
                   enabled_apis: list, enabled_platforms: list,
                   file_count: int) -> None:
    """記錄系統啟動資訊

    Args:
        config_file: 配置檔案路徑
        input_folder: 輸入資料夾路徑
        enabled_apis: 啟用的 API 列表
        enabled_platforms: 啟用的平台列表
        file_count: 待處理檔案數量
    """
    logger = get_logger(__name__)
    logger.info(f"Phase 18 系統啟動")
    logger.info(f"配置檔案: {config_file}")
    logger.info(f"輸入資料夾: {input_folder}")
    logger.info(f"啟用的 API: {', '.join(enabled_apis)}")
    logger.info(f"啟用的平台: {', '.join(enabled_platforms)}")
    logger.info(f"待處理檔案: {file_count} 個")