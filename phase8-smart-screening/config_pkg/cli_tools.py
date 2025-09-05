#!/usr/bin/env python3
"""
CLI-related helpers for configuration management.

Separated from core Config logic to keep the top-level config.py small.
"""

import shutil
from pathlib import Path

from .core import Config, ConfigError


def setup_api_keys():
    """互動式 API key 設定"""
    print("🔑 API Key 設定")
    print("=" * 40)

    try:
        cfg = Config()
    except ConfigError as e:
        print(f"{e}")
        return

    providers = [
        ('OPENAI_API_KEY', 'OpenAI'),
        ('CLAUDE_API_KEY', 'Claude')
    ]

    # 讀取現有 .env 內容
    env_lines = []
    if cfg.env_file.exists():
        with open(cfg.env_file, 'r', encoding='utf-8') as f:
            env_lines = f.readlines()

    updated = False

    for env_key, display_name in providers:
        current_key = cfg.get_env(env_key)

        if current_key and current_key not in [f'{env_key.lower().replace("_", "-")}-here', 'your-api-key-here']:
            status = "✅ 已設定"
            masked_key = current_key[:8] + "..." + current_key[-4:] if len(current_key) > 12 else "***"
            print(f"\n{display_name} API Key: {status}")
            print(f"   當前: {masked_key}")
        else:
            status = "❌ 未設定"
            print(f"\n{display_name} API Key: {status}")

        choice = input(f"是否設定/更新 {display_name} API key? (y/n): ").strip().lower()

        if choice == 'y':
            new_key = input(f"請輸入 {display_name} API key: ").strip()
            if new_key:
                found = False
                for i, line in enumerate(env_lines):
                    if line.strip().startswith(f'{env_key}='):
                        env_lines[i] = f'{env_key}={new_key}\n'
                        found = True
                        break
                if not found:
                    env_lines.append(f'{env_key}={new_key}\n')

                updated = True
                print(f"✅ {display_name} API key 已設定")
            else:
                print("❌ 空的 API key，跳過")

    if updated:
        with open(cfg.env_file, 'w', encoding='utf-8') as f:
            f.writelines(env_lines)
        print("\n💾 配置已儲存到 .env")
        try:
            cfg.reload()
            print("🔄 已重新載入配置")
        except Exception:
            pass
        print("🔒 請妥善保管您的 API keys")


def init_env_file():
    """初始化配置檔案（從 sample 複製）"""
    env_file = Path(".env")
    sample_file = Path(".env.sample")
    if env_file.exists():
        choice = input(f"⚠️  {env_file} 已存在，是否覆蓋? (y/n): ").strip().lower()
        if choice != 'y':
            print("❌ 已取消")
            return
    if sample_file.exists():
        shutil.copy(sample_file, env_file)
        print(f"✅ 已從 {sample_file} 創建 {env_file}")
        print("💡 請編輯檔案並填入您的 API keys")
    else:
        print(f"❌ 找不到範例檔案: {sample_file}")


def check_status():
    """檢查配置狀態和驗證"""
    print("🔍 配置狀態檢查")
    print("=" * 30)
    try:
        cfg = Config()
        print("📁 配置檔案: ✅ 載入成功")
        for provider in ['openai', 'claude']:
            try:
                key = cfg.get_api_key(provider)
                masked = key[:8] + "..." + key[-4:] if len(key) > 12 else "***"
                print(f"🔑 {provider.upper()}: ✅ {masked}")
            except ConfigError:
                print(f"🔑 {provider.upper()}: ❌ 未設定")
        sections = [
            ('LLM', lambda: cfg.get_llm_config('openai')),
            ('處理', lambda: cfg.get_processing_config('stage1')),
            ('RSS', lambda: cfg.get_rss_config()),
            ('存儲', lambda: cfg.get_storage_config()),
            ('安全', lambda: cfg.get_security_config()),
            ('性能', lambda: cfg.get_performance_config())
        ]
        for label, func in sections:
            try:
                func()
                print(f"⚙️  {label}設定: ✅")
            except ConfigError as e:
                print(f"⚙️  {label}設定: ❌")
                print(f"   {str(e).split('💡')[0].replace('❌ ', '').strip()}")
        print("\n🎉 配置檢查完成")
    except ConfigError as e:
        print(f"❌ 配置檢查失敗")
        print(f"{e}")
