#!/usr/bin/env python3
"""
Phase 8 configuration wrapper.

This thin module preserves the legacy import surface:
  from config import Config, ConfigError, get_config, setup_api_keys, config

Internals live in config_pkg/ to keep this file small and focused.
CLI entry remains available: python3 config.py --init/--setup/--check
"""

import argparse

from config_pkg.core import Config, ConfigError, get_config as _core_get_config
from config_pkg import cli_tools as _cli


def get_config() -> Config:
    return _core_get_config()


# Global config instance for backwards compatibility
config = None
try:
    config = Config()
except ConfigError:
    # Defer error raising to actual usage sites
    pass


def setup_api_keys():
    return _cli.setup_api_keys()


def main():
    parser = argparse.ArgumentParser(description='Phase 8 配置管理工具')
    parser.add_argument('--setup', action='store_true', help='互動式設定 API keys')
    parser.add_argument('--check', action='store_true', help='檢查配置狀態和驗證')
    parser.add_argument('--init', action='store_true', help='初始化配置檔案（從 sample 複製）')
    args = parser.parse_args()

    if args.setup:
        _cli.setup_api_keys()
    elif args.init:
        _cli.init_env_file()
    elif args.check:
        _cli.check_status()
    else:
        print("💡 Phase 8 Smart Screening 配置管理")
        print("使用說明:")
        print("  python3 config.py --init    # 初始化配置檔案")
        print("  python3 config.py --setup   # 互動式設定 API keys")
        print("  python3 config.py --check   # 檢查配置狀態和驗證")


if __name__ == "__main__":
    main()

