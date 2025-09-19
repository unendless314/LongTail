#!/usr/bin/env python3
"""
Phase 17 LLM篩選模塊 - ConfigManager 單元測試
測試配置管理系統的各種場景
"""

import sys
import os
import tempfile
import yaml
from pathlib import Path
from unittest.mock import patch

# 添加 src 目錄到 Python path
sys.path.append(str(Path(__file__).parent / "src"))

from src.config_manager import ConfigManager


def create_test_config_dir():
    """創建測試配置目錄"""
    temp_dir = Path(tempfile.mkdtemp())

    # 創建 settings.yaml
    settings = {
        'chatgpt': {
            'model': 'gpt-5-mini',
            'max_completion_tokens': 8000,
            'temperature': 1.0,
            'max_retries': 3
        },
        'processing': {
            'batch_size': 50,
            'enable_progress_callback': True
        },
        'database': {
            'connection_timeout': 30,
            'max_retries': 3
        },
        'output': {
            'enable_detailed_logging': False
        }
    }

    with open(temp_dir / "settings.yaml", 'w') as f:
        yaml.dump(settings, f, default_flow_style=False)

    # 創建 prompts 目錄
    prompts_dir = temp_dir / "prompts"
    prompts_dir.mkdir()

    # 創建 system.txt
    with open(prompts_dir / "system.txt", 'w') as f:
        f.write("你是專業 Web3 內容分析師。請分析文章是否描述新加密貨幣項目發布。")

    # 創建 user.txt
    with open(prompts_dir / "user.txt", 'w') as f:
        f.write("{articles}")

    return temp_dir


def test_config_loading():
    """測試基本配置載入"""
    print("=== 測試基本配置載入 ===")

    test_config_dir = create_test_config_dir()

    try:
        # 設置測試環境變數
        test_env = {
            'OPENAI_API_KEY': 'test-api-key',
            'OPENAI_TIMEOUT': '120',
            'DB_PATH': '/test/db/path.db',
            'LOG_LEVEL': 'INFO',
            'LOG_DIR': 'test_logs'
        }

        with patch.dict(os.environ, test_env):
            config_manager = ConfigManager(config_dir=str(test_config_dir))
            config = config_manager.get_config(validate_api_key=False)

            # 驗證配置值
            assert config.chatgpt_model == 'gpt-5-mini'
            assert config.chatgpt_max_tokens == 8000
            assert config.chatgpt_temperature == 1.0
            assert config.batch_size == 50
            assert config.db_path == '/test/db/path.db'
            assert config.log_level == 'INFO'
            assert config.log_dir == 'test_logs'

            print("✅ 基本配置載入測試通過")
            print(f"  - 模型: {config.chatgpt_model}")
            print(f"  - 批次大小: {config.batch_size}")
            print(f"  - 數據庫路徑: {config.db_path}")
            return True

    except Exception as e:
        print(f"❌ 配置載入測試失敗: {e}")
        return False
    finally:
        # 清理測試目錄
        import shutil
        shutil.rmtree(test_config_dir)


def test_prompt_loading():
    """測試提示詞載入"""
    print("\n=== 測試提示詞載入 ===")

    test_config_dir = create_test_config_dir()

    try:
        test_env = {
            'OPENAI_API_KEY': 'test-api-key',
            'DB_PATH': '/test/db/path.db'
        }

        with patch.dict(os.environ, test_env):
            config_manager = ConfigManager(config_dir=str(test_config_dir))
            config = config_manager.get_config(validate_api_key=False)

            # 驗證提示詞載入
            assert "Web3 內容分析師" in config.system_prompt
            assert "{articles}" in config.user_template

            print("✅ 提示詞載入測試通過")
            print(f"  - System prompt 長度: {len(config.system_prompt)}")
            print(f"  - User template: {config.user_template}")
            return True

    except Exception as e:
        print(f"❌ 提示詞載入測試失敗: {e}")
        return False
    finally:
        import shutil
        shutil.rmtree(test_config_dir)


def test_missing_api_key_validation():
    """測試缺少 API key 的驗證"""
    print("\n=== 測試 API key 驗證 ===")

    test_config_dir = create_test_config_dir()

    try:
        # 測試沒有 API key 的情況
        test_env = {
            'DB_PATH': '/test/db/path.db',
            'OPENAI_API_KEY': ''  # 明確設置為空
        }

        with patch.dict(os.environ, test_env):
            config_manager = ConfigManager(config_dir=str(test_config_dir))

            # 測試 validate_api_key=True 應該拋出異常
            try:
                config = config_manager.get_config(validate_api_key=True)
                print("❌ 應該拋出 API key 缺失異常")
                return False
            except ValueError as e:
                if "OPENAI_API_KEY" in str(e):
                    print("✅ 正確捕獲 API key 缺失錯誤")
                else:
                    print(f"❌ 錯誤類型不符: {e}")
                    return False
            except Exception as e:
                print(f"❌ 意外的異常類型: {type(e)} - {e}")
                return False

            # 測試 validate_api_key=False 應該成功
            config = config_manager.get_config(validate_api_key=False)
            assert config.chatgpt_model == 'gpt-5-mini'
            print("✅ validate_api_key=False 模式正常工作")
            return True

    except Exception as e:
        print(f"❌ API key 驗證測試失敗: {e}")
        return False
    finally:
        import shutil
        shutil.rmtree(test_config_dir)


def test_default_values():
    """測試預設值回退機制"""
    print("\n=== 測試預設值回退 ===")

    test_config_dir = create_test_config_dir()

    try:
        # 只設置必要的環境變數，其他使用預設值
        test_env = {
            'OPENAI_API_KEY': 'test-api-key',
            'DB_PATH': '/test/db/path.db'
            # 其他環境變數使用預設值
        }

        with patch.dict(os.environ, test_env, clear=True):
            config_manager = ConfigManager(config_dir=str(test_config_dir))
            config = config_manager.get_config(validate_api_key=False)

            # 驗證預設值
            assert config.chatgpt_timeout == 120  # 預設超時
            assert config.log_level == 'INFO'     # 預設日誌等級
            assert config.log_dir == 'logs'       # 預設日誌目錄
            assert config.db_timeout == 30        # 預設數據庫超時

            print("✅ 預設值回退測試通過")
            print(f"  - 預設超時: {config.chatgpt_timeout}秒")
            print(f"  - 預設日誌等級: {config.log_level}")
            print(f"  - 預設日誌目錄: {config.log_dir}")
            return True

    except Exception as e:
        print(f"❌ 預設值回退測試失敗: {e}")
        return False
    finally:
        import shutil
        shutil.rmtree(test_config_dir)


def test_missing_config_files():
    """測試缺少配置文件的處理"""
    print("\n=== 測試缺少配置文件處理 ===")

    # 創建空的配置目錄
    temp_dir = Path(tempfile.mkdtemp())

    try:
        test_env = {
            'OPENAI_API_KEY': 'test-api-key',
            'DB_PATH': '/test/db/path.db'
        }

        with patch.dict(os.environ, test_env):
            # 測試缺少 settings.yaml
            try:
                config_manager = ConfigManager(config_dir=str(temp_dir))
                config_manager.get_config(validate_api_key=False)
                print("❌ 應該拋出配置文件缺失異常")
                return False
            except FileNotFoundError as e:
                if "settings.yaml" in str(e):
                    print("✅ 正確捕獲配置文件缺失錯誤")
                else:
                    print(f"❌ 錯誤類型不符: {e}")
                    return False

        return True

    except Exception as e:
        print(f"❌ 缺少配置文件測試失敗: {e}")
        return False
    finally:
        import shutil
        shutil.rmtree(temp_dir)


def test_invalid_yaml_format():
    """測試無效 YAML 格式處理"""
    print("\n=== 測試無效 YAML 格式處理 ===")

    temp_dir = Path(tempfile.mkdtemp())

    try:
        # 創建無效的 YAML 文件
        with open(temp_dir / "settings.yaml", 'w') as f:
            f.write("invalid: yaml: content: [\n")  # 故意寫入無效 YAML

        test_env = {
            'OPENAI_API_KEY': 'test-api-key',
            'DB_PATH': '/test/db/path.db'
        }

        with patch.dict(os.environ, test_env):
            try:
                config_manager = ConfigManager(config_dir=str(temp_dir))
                config_manager.get_config(validate_api_key=False)
                print("❌ 應該拋出 YAML 解析異常")
                return False
            except yaml.YAMLError:
                print("✅ 正確捕獲 YAML 解析錯誤")
                return True
            except Exception as e:
                print(f"❌ 錯誤類型不符，期望 YAMLError: {type(e)}")
                return False

    except Exception as e:
        print(f"❌ 無效 YAML 測試失敗: {e}")
        return False
    finally:
        import shutil
        shutil.rmtree(temp_dir)


def main():
    """運行所有 ConfigManager 測試"""
    print("ConfigManager 單元測試")
    print("=" * 50)

    tests = [
        test_config_loading,
        test_prompt_loading,
        test_missing_api_key_validation,
        test_default_values,
        test_missing_config_files,
        test_invalid_yaml_format
    ]

    passed = 0
    total = len(tests)

    for test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            print(f"❌ 測試 {test_func.__name__} 出現異常: {e}")

    print("\n" + "=" * 50)
    print(f"ConfigManager 測試結果: {passed}/{total} 通過")

    if passed == total:
        print("🎉 所有 ConfigManager 測試通過！")
        return True
    else:
        print("⚠️ 部分測試失敗，請檢查 ConfigManager 實現")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)