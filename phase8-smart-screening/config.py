#!/usr/bin/env python3
"""
系統配置管理
完全基於 .env 配置檔案，支援驗證和自動初始化
"""

import os
import shutil
import logging
from pathlib import Path
from typing import Dict, Optional, Any, Union

logger = logging.getLogger(__name__)


class ConfigError(Exception):
    """配置錯誤異常"""
    pass


class Config:
    """配置管理類 - 基於 .env 配置"""
    
    def __init__(self):
        self.env_file = Path(".env")
        self.sample_file = Path(".env.sample")
        self._load_config()
    
    def _load_config(self):
        """載入環境變數配置，必要時自動初始化"""
        # 如果 .env 不存在，從 sample 複製
        if not self.env_file.exists():
            if self.sample_file.exists():
                print(f"📋 .env 不存在，從 {self.sample_file} 複製...")
                shutil.copy(self.sample_file, self.env_file)
                print("✅ 已創建 .env，請填入您的 API keys")
            else:
                raise ConfigError(
                    f"❌ 配置檔案不存在: {self.env_file} 和 {self.sample_file} 都找不到"
                )
        
        # 載入 .env 檔案
        self._load_env_file()
        
        # 驗證配置
        self._validate_config()
    
    def _load_env_file(self):
        """載入 .env 檔案到環境變數"""
        try:
            with open(self.env_file, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    
                    # 跳過空行和註釋
                    if not line or line.startswith('#'):
                        continue
                    
                    # 解析 KEY=VALUE
                    if '=' not in line:
                        continue
                    
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    # 去除行尾註釋（但保留值中的 # 號）
                    if '#' in value:
                        # 檢查是否在引號內
                        in_quotes = False
                        quote_char = None
                        for i, char in enumerate(value):
                            if char in ['"', "'"] and (i == 0 or value[i-1] != '\\'):
                                if not in_quotes:
                                    in_quotes = True
                                    quote_char = char
                                elif char == quote_char:
                                    in_quotes = False
                                    quote_char = None
                            elif char == '#' and not in_quotes:
                                value = value[:i].strip()
                                break
                    
                    # 處理引號
                    if value.startswith('"') and value.endswith('"'):
                        value = value[1:-1]
                    elif value.startswith("'") and value.endswith("'"):
                        value = value[1:-1]
                    
                    # 設定環境變數
                    os.environ[key] = value
                    
        except Exception as e:
            raise ConfigError(f"❌ 讀取 .env 檔案失敗: {e}")
    
    def _validate_config(self):
        """驗證配置完整性和正確性"""
        errors = []
        
        # 檢查 API keys（支援別名）
        openai_key = self.get_env('OPENAI_API_KEY')
        claude_key = self.get_env('CLAUDE_API_KEY') or self.get_env('ANTHROPIC_API_KEY')
        
        if not openai_key and not claude_key:
            errors.append("至少需要設定一個 API key (OPENAI_API_KEY 或 CLAUDE_API_KEY)")
        
        # 檢查 OpenAI API key 格式
        if openai_key and not openai_key.startswith('sk-'):
            errors.append("OPENAI_API_KEY 格式錯誤，應該以 'sk-' 開頭")
        
        # 檢查是否為預設值
        if openai_key == 'sk-your-openai-api-key-here':
            errors.append("OPENAI_API_KEY 尚未設定，請替換為真實的 API key")
        
        if claude_key == 'your-claude-api-key-here':
            errors.append("CLAUDE_API_KEY 尚未設定，請替換為真實的 API key")
        
        # 檢查數值參數
        numeric_params = [
            ('OPENAI_MAX_TOKENS', 1, 100000),
            ('CLAUDE_MAX_TOKENS', 1, 100000),
            ('OPENAI_TEMPERATURE', 0.0, 1.0),
            ('CLAUDE_TEMPERATURE', 0.0, 1.0),
            ('STAGE1_BATCH_SIZE', 1, 1000),
            ('STAGE2_BATCH_SIZE', 1, 100),
            ('RSS_REQUEST_TIMEOUT', 1, 300),
            ('RSS_MAX_RETRIES', 0, 10),
            ('DAILY_TOKEN_LIMIT', 1000, 10000000),
            ('DAILY_COST_LIMIT_USD', 0.1, 1000.0)
        ]
        
        for param, min_val, max_val in numeric_params:
            value = self.get_env(param)
            if value:
                try:
                    num_val = float(value) if '.' in str(min_val) or '.' in str(max_val) else int(value)
                    if not (min_val <= num_val <= max_val):
                        errors.append(f"{param}={value} 超出範圍 [{min_val}, {max_val}]")
                except ValueError:
                    errors.append(f"{param}={value} 不是有效的數值")
        
        if errors:
            raise ConfigError(
                f"❌ 配置驗證失敗:\n" +
                "\n".join(f"  • {error}" for error in errors) +
                f"\n💡 請修改 {self.env_file} 後重試"
            )
    
    def get_env(self, key: str, default: Any = None) -> Optional[str]:
        """獲取環境變數值"""
        return os.environ.get(key, default)
    
    def get_env_bool(self, key: str, default: bool = False) -> bool:
        """獲取布林環境變數"""
        value = self.get_env(key, str(default)).lower()
        return value in ('true', '1', 'yes', 'on')
    
    def get_env_int(self, key: str, default: int = 0) -> int:
        """獲取整數環境變數"""
        value = self.get_env(key, str(default))
        try:
            return int(value)
        except ValueError:
            return default
    
    def get_env_float(self, key: str, default: float = 0.0) -> float:
        """獲取浮點數環境變數"""
        value = self.get_env(key, str(default))
        try:
            return float(value)
        except ValueError:
            return default
    
    def get_api_key(self, provider: str) -> str:
        """
        獲取 API key
        
        Args:
            provider: 'openai' 或 'claude'
            
        Returns:
            str: API key
            
        Raises:
            ConfigError: 如果 API key 未設定或無效
        """
        if provider.lower() == 'openai':
            key = self.get_env('OPENAI_API_KEY')
            if not key:
                raise ConfigError(
                    f"❌ 未設定 OPENAI_API_KEY\n"
                    f"💡 請在 {self.env_file} 中設定您的 OpenAI API key"
                )
            if key == 'sk-your-openai-api-key-here':
                raise ConfigError(
                    f"❌ OPENAI_API_KEY 尚未設定\n"
                    f"💡 請將 .env 中的 '{key}' 替換為您的真實 API key"
                )
            return key
            
        elif provider.lower() == 'claude':
            # 支援兩種環境變數名稱
            key = self.get_env('CLAUDE_API_KEY') or self.get_env('ANTHROPIC_API_KEY')
            if not key:
                raise ConfigError(
                    f"❌ 未設定 CLAUDE_API_KEY/ANTHROPIC_API_KEY\n"
                    f"💡 請在 {self.env_file} 中設定您的 Claude/Anthropic API key"
                )
            if key in ('your-claude-api-key-here', 'your-api-key-here'):
                raise ConfigError(
                    f"❌ CLAUDE/ANTHROPIC API KEY 尚未設定\n"
                    f"💡 請將 .env 中的預設值替換為您的真實 API key"
                )
            return key
        else:
            raise ConfigError(f"❌ 未知的提供商: {provider}")
    
    def get_llm_config(self, provider: str) -> Dict[str, Any]:
        """獲取 LLM 配置"""
        if provider.lower() == 'openai':
            return {
                'model': self.get_env('OPENAI_MODEL', 'gpt-4o-mini'),
                'max_tokens': self.get_env_int('OPENAI_MAX_TOKENS', 200),
                'temperature': self.get_env_float('OPENAI_TEMPERATURE', 1.0),
                'rate_limit': self.get_env_int('OPENAI_RATE_LIMIT', 60)
            }
        elif provider.lower() == 'claude':
            return {
                'model': self.get_env('CLAUDE_MODEL', 'claude-3-haiku-20240307'),
                'max_tokens': self.get_env_int('CLAUDE_MAX_TOKENS', 200),
                'temperature': self.get_env_float('CLAUDE_TEMPERATURE', 0.1),
                'rate_limit': self.get_env_int('CLAUDE_RATE_LIMIT', 60)
            }
        elif provider.lower() == 'mock':
            return {
                'model': 'mock-llm-v1',
                'max_tokens': 200,
                'temperature': 0.1,
                'rate_limit': 0  # 無限制
            }
        else:
            raise ConfigError(f"❌ 未知的 LLM 提供商: {provider}")
    
    def get_processing_config(self, stage: str = "stage1") -> Dict[str, Any]:
        """獲取處理配置"""
        if stage.lower() == 'stage1':
            return {
                'batch_size': self.get_env_int('STAGE1_BATCH_SIZE', 50),
                'max_retries': self.get_env_int('STAGE1_MAX_RETRIES', 1),
                'timeout_seconds': self.get_env_int('STAGE1_TIMEOUT_SECONDS', 120)
            }
        elif stage.lower() == 'stage2':
            return {
                'batch_size': self.get_env_int('STAGE2_BATCH_SIZE', 10),
                'max_retries': self.get_env_int('STAGE2_MAX_RETRIES', 2),
                'timeout_seconds': self.get_env_int('STAGE2_TIMEOUT_SECONDS', 300)
            }
        else:
            raise ConfigError(f"❌ 未知的處理階段: {stage}")
    
    def get_rss_config(self) -> Dict[str, Any]:
        """獲取 RSS 抓取配置"""
        return {
            'request_timeout': self.get_env_int('RSS_REQUEST_TIMEOUT', 30),
            'request_delay': self.get_env_int('RSS_REQUEST_DELAY', 1),
            'max_retries': self.get_env_int('RSS_MAX_RETRIES', 3),
            'backoff_base': self.get_env_int('RSS_BACKOFF_BASE', 2),
            'max_errors': self.get_env_int('RSS_MAX_ERRORS', 10),
            'user_agent': self.get_env('RSS_USER_AGENT', 'Phase8-RSS-Fetcher/1.0'),
            'progress_interval': self.get_env_int('RSS_PROGRESS_INTERVAL', 10),
            'update_hours': self.get_env_int('RSS_UPDATE_HOURS', 24),
            'time_estimate_factor': self.get_env_int('RSS_TIME_ESTIMATE_FACTOR', 3),
            'title_max_length': self.get_env_int('RSS_TITLE_MAX_LENGTH', 500),
            'lead_max_length': self.get_env_int('RSS_LEAD_MAX_LENGTH', 1000)
        }
    
    def get_storage_config(self) -> Dict[str, Any]:
        """獲取存儲配置"""
        return {
            'database_path': self.get_env('DATABASE_PATH', 'data/index.db'),
            'content_base_path': self.get_env('CONTENT_BASE_PATH', 'data/content'),
            'results_path': self.get_env('RESULTS_PATH', 'data/results'),
            'backup_enabled': self.get_env_bool('BACKUP_ENABLED', True)
        }
    
    def get_logging_config(self) -> Dict[str, Any]:
        """獲取日誌配置"""
        return {
            'level': self.get_env('LOG_LEVEL', 'INFO'),
            'file': self.get_env('LOG_FILE', 'logs/system.log'),
            'max_size_mb': self.get_env_int('LOG_MAX_SIZE_MB', 10),
            'backup_count': self.get_env_int('LOG_BACKUP_COUNT', 5)
        }
    
    def get_security_config(self) -> Dict[str, Any]:
        """獲取安全配置"""
        return {
            'hide_api_keys_in_logs': self.get_env_bool('HIDE_API_KEYS_IN_LOGS', True),
            'token_usage_alerts': {
                'enabled': self.get_env_bool('TOKEN_USAGE_ALERTS_ENABLED', True),
                'daily_limit': self.get_env_int('DAILY_TOKEN_LIMIT', 100000),
                'cost_limit_usd': self.get_env_float('DAILY_COST_LIMIT_USD', 10.0)
            }
        }
    
    def get_performance_config(self) -> Dict[str, Any]:
        """獲取性能配置"""
        return {
            'max_concurrent_requests': self.get_env_int('MAX_CONCURRENT_REQUESTS', 5),
            'request_delay_ms': self.get_env_int('REQUEST_DELAY_MS', 100),
            'memory_limit_mb': self.get_env_int('MEMORY_LIMIT_MB', 1024)
        }
    
    def get_prompt_config(self) -> Dict[str, str]:
        """獲取系統提示詞配置"""
        return {
            'stage1_prompt_file': self.get_env('STAGE1_SYSTEM_PROMPT_FILE', 'prompts/stage1_system.txt'),
            'stage2_prompt_file': self.get_env('STAGE2_SYSTEM_PROMPT_FILE', 'prompts/stage2_system.txt')
        }
    
    def load_system_prompt(self, prompt_file_path: str, default_prompt: str = "") -> str:
        """
        載入系統提示詞，支援檔案載入和 fallback
        
        Args:
            prompt_file_path: 提示詞檔案路徑
            default_prompt: 預設提示詞 (fallback)
            
        Returns:
            str: 載入的系統提示詞
        """
        try:
            # 嘗試從檔案讀取
            if prompt_file_path and Path(prompt_file_path).exists():
                with open(prompt_file_path, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    if content:  # 檔案不為空
                        return content
                    else:
                        logger.warning(f"提示詞檔案為空: {prompt_file_path}")
            else:
                logger.info(f"提示詞檔案不存在: {prompt_file_path}，使用預設提示詞")
            
            # 使用預設提示詞 (fallback)
            if default_prompt:
                return default_prompt
            else:
                raise ConfigError(f"提示詞檔案不存在且沒有提供預設值: {prompt_file_path}")
                
        except Exception as e:
            logger.error(f"載入提示詞檔案失敗 {prompt_file_path}: {e}")
            if default_prompt:
                return default_prompt
            else:
                raise ConfigError(f"載入提示詞失敗: {e}")


# 全局配置實例
def get_config() -> Config:
    """獲取配置實例（支援錯誤處理）"""
    try:
        return Config()
    except ConfigError as e:
        print(f"\n{e}\n")
        raise


# 向後兼容
config = None
try:
    config = Config()
except ConfigError:
    # 在導入時不報錯，等到實際使用時再報錯
    pass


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
            # 隱藏顯示已存在的 key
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
                # 更新 .env 檔案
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
        # 寫回 .env 檔案
        with open(cfg.env_file, 'w', encoding='utf-8') as f:
            f.writelines(env_lines)
        print("\n💾 配置已儲存到 .env")
        print("🔒 請妥善保管您的 API keys")


def main():
    """主函數 - 配置管理工具"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Phase 8 配置管理工具')
    parser.add_argument('--setup', action='store_true', help='互動式設定 API keys')
    parser.add_argument('--check', action='store_true', help='檢查配置狀態和驗證')
    parser.add_argument('--init', action='store_true', help='初始化配置檔案（從 sample 複製）')
    
    args = parser.parse_args()
    
    if args.setup:
        setup_api_keys()
    elif args.init:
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
    elif args.check:
        print("🔍 配置狀態檢查")
        print("=" * 30)
        
        try:
            cfg = Config()
            print("📁 配置檔案: ✅ 載入成功")
            
            # 檢查 API keys
            for provider in ['openai', 'claude']:
                try:
                    key = cfg.get_api_key(provider)
                    masked = key[:8] + "..." + key[-4:] if len(key) > 12 else "***"
                    print(f"🔑 {provider.upper()}: ✅ {masked}")
                except ConfigError:
                    print(f"🔑 {provider.upper()}: ❌ 未設定")
            
            # 檢查配置區塊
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
            
    else:
        print("💡 Phase 8 Smart Screening 配置管理")
        print("使用說明:")
        print("  python3 config.py --init    # 初始化配置檔案")
        print("  python3 config.py --setup   # 互動式設定 API keys")
        print("  python3 config.py --check   # 檢查配置狀態和驗證")


if __name__ == "__main__":
    main()
