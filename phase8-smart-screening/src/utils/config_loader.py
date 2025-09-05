#!/usr/bin/env python3
"""
統一配置導入工具

提供一致的配置訪問介面，自動處理路徑和導入問題。
解決所有模組中配置導入不一致的問題。
"""

import sys
import os
from pathlib import Path
from typing import Any

# 全域配置快取
_config = None
_config_module = None


def get_project_root() -> Path:
    """
    獲取項目根目錄
    
    從當前文件往上查找 config.py 和 CLAUDE.md 確定項目根目錄
    """
    current = Path(__file__).parent
    
    # 從 src/utils/ 往上兩層到項目根目錄
    while current.parent != current:
        if (current / "config.py").exists() and (current / "CLAUDE.md").exists():
            return current
        current = current.parent
    
    # 如果找不到，使用相對路徑推測
    return Path(__file__).parent.parent.parent


def load_config_module():
    """
    載入配置模組，確保路徑正確
    
    Returns:
        config module: 配置模組對象
    """
    global _config_module
    
    if _config_module is not None:
        return _config_module
    
    # 獲取項目根目錄
    project_root = get_project_root()
    
    # 確保項目根目錄在 Python 路徑中
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    
    try:
        import config
        _config_module = config
        return config
    except ImportError as e:
        raise ImportError(f"無法導入配置模組: {e}")


def get_config():
    """
    獲取配置實例
    
    Returns:
        Config: 配置對象實例
    """
    global _config
    
    if _config is not None:
        return _config
    
    config_module = load_config_module()
    
    try:
        # 嘗試獲取全域配置實例
        if hasattr(config_module, 'config'):
            _config = config_module.config
        else:
            # 如果沒有全域實例，創建新的
            _config = config_module.Config()
        
        return _config
        
    except Exception as e:
        raise ImportError(f"無法初始化配置: {e}")


def get_config_error():
    """
    獲取配置錯誤異常類別
    
    Returns:
        ConfigError: 配置錯誤異常類別
    """
    config_module = load_config_module()
    return config_module.ConfigError


def reload_config() -> bool:
    """便利函數：嘗試熱重載當前配置實例"""
    cfg = get_config()
    try:
        return bool(getattr(cfg, 'reload', lambda: False)())
    except Exception:
        return False


# 便利函數：直接獲取配置類別
def get_storage_config() -> dict:
    """獲取存儲配置"""
    return get_config().get_storage_config()


def get_llm_config(provider: str) -> dict:
    """獲取 LLM 配置"""
    return get_config().get_llm_config(provider)


def get_rss_config() -> dict:
    """獲取 RSS 配置"""
    return get_config().get_rss_config()


def get_processing_config(stage: str) -> dict:
    """獲取處理配置"""
    return get_config().get_processing_config(stage)


def get_api_key(provider: str) -> str:
    """獲取 API 金鑰"""
    return get_config().get_api_key(provider)
