"""
Phase 14 Logging Utilities
统一的日志初始化和配置管理
"""

import logging
import sys
from typing import Dict, Any, Optional
from pathlib import Path


def setup_logging(config: Dict[str, Any],
                  log_file: Optional[str] = None,
                  console_output: bool = True) -> None:
    """
    统一设置日志配置

    Args:
        config: 日志配置字典
        log_file: 可选的日志文件路径
        console_output: 是否输出到控制台
    """
    # 获取日志级别
    log_level = config.get('level', 'INFO').upper()

    # 验证日志级别
    valid_levels = {'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'}
    if log_level not in valid_levels:
        log_level = 'INFO'

    # 设置日志格式
    log_format = config.get('format',
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # 创建根日志器配置
    logging.basicConfig(
        level=getattr(logging, log_level),
        format=log_format,
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[]  # 清除默认处理器
    )

    # 获取根日志器
    root_logger = logging.getLogger()

    # 控制台输出处理器
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, log_level))
        console_formatter = logging.Formatter(log_format, datefmt='%Y-%m-%d %H:%M:%S')
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)

    # 文件输出处理器（如果指定了文件）
    if log_file:
        # 确保日志目录存在
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')
        file_handler.setLevel(getattr(logging, log_level))
        file_formatter = logging.Formatter(log_format, datefmt='%Y-%m-%d %H:%M:%S')
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)

    # 设置特定模块的日志级别
    module_levels = config.get('module_levels', {})
    for module_name, module_level in module_levels.items():
        if module_level.upper() in valid_levels:
            logging.getLogger(module_name).setLevel(getattr(logging, module_level.upper()))


def get_logger(name: str) -> logging.Logger:
    """
    获取模块日志器（推荐方式）

    Args:
        name: 日志器名称，通常使用 __name__

    Returns:
        配置好的日志器实例
    """
    return logging.getLogger(name)


def setup_phase14_logging(config_manager,
                          enable_file_logging: bool = False,
                          console_level: Optional[str] = None) -> None:
    """
    Phase 14 专用日志配置

    Args:
        config_manager: ConfigManager 实例
        enable_file_logging: 是否启用文件日志
        console_level: 控制台日志级别覆盖
    """
    logging_config = config_manager.get_logging_config()

    # 控制台级别覆盖
    if console_level:
        logging_config = logging_config.copy()
        logging_config['level'] = console_level

    # 确定日志文件路径
    log_file = None
    if enable_file_logging:
        output_config = config_manager.get_output_config()
        logs_dir = output_config.get('logs_dir', 'data/output/logs')
        log_file = f"{logs_dir}/phase14-app.log"

    # 确保 module_levels 配置存在（完全依赖配置文件）
    if 'module_levels' not in logging_config:
        logging_config['module_levels'] = {}

    # 执行日志初始化
    setup_logging(
        config=logging_config,
        log_file=log_file,
        console_output=True
    )

    # 记录初始化完成
    logger = get_logger(__name__)
    logger.info("Phase 14 logging system initialized")
    if log_file:
        logger.info(f"File logging enabled: {log_file}")


def set_quiet_mode() -> None:
    """设置安静模式（只显示 WARNING 以上级别）"""
    logging.getLogger().setLevel(logging.WARNING)


def set_verbose_mode() -> None:
    """设置详细模式（显示 DEBUG 级别）"""
    logging.getLogger().setLevel(logging.DEBUG)


def set_module_log_level(module_name: str, level: str) -> None:
    """
    设置特定模块的日志级别

    Args:
        module_name: 模块名称
        level: 日志级别
    """
    valid_levels = {'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'}
    if level.upper() in valid_levels:
        logging.getLogger(module_name).setLevel(getattr(logging, level.upper()))