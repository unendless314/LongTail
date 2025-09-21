#!/usr/bin/env python3
"""
Phase 14 主程序示例
展示统一日志初始化的正确使用方式
"""

import sys
from pathlib import Path

# 添加 src 目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from config_manager import ConfigManager
from logging_utils import setup_phase14_logging, get_logger
from url_loader import URLLoader


def main():
    """主程序示例"""
    try:
        # 1. 加载配置
        config_manager = ConfigManager("config/settings.yaml")

        # 2. 统一初始化日志系统（这是关键步骤）
        setup_phase14_logging(
            config_manager=config_manager,
            enable_file_logging=True,  # 启用文件日志
            console_level='INFO'       # 控制台日志级别
        )

        # 3. 现在可以安全地在各个模块中使用日志器
        logger = get_logger(__name__)
        logger.info("Phase 14 application starting...")

        # 4. 获取各种配置
        gemini_config = config_manager.get_gemini_config()
        query_config = config_manager.get_query_config()

        logger.info(f"Gemini model: {gemini_config.get('model')}")
        logger.info(f"Query limit: {query_config.get('limit')}")

        # 5. 演示各模块的日志输出
        db_config = config_manager.get_database_config()
        db_path = db_config.get('path')

        if db_path:
            logger.info(f"Initializing URL loader with database: {db_path}")

            # 注意：这里 URLLoader 的日志器已经在统一初始化中设置好了
            loader = URLLoader(db_path)
            logger.info("URL loader initialized successfully")
        else:
            logger.warning("No database path configured")

        # 6. 演示不同日志级别
        logger.debug("Debug message - 详细调试信息")
        logger.info("Info message - 一般信息")
        logger.warning("Warning message - 警告信息")

        logger.info("Application initialization completed successfully")

    except Exception as e:
        # 即使在异常情况下，日志系统也能正常工作
        logger = get_logger(__name__)
        logger.error(f"Application initialization failed: {e}")
        raise


if __name__ == "__main__":
    main()