#!/usr/bin/env python3
"""
配置系統單元測試

測試重點：
- .env 解析邊界情況 
- API key 驗證邏輯
- 配置分組功能
- 錯誤處理機制

這個測試檔案是為了支持 config.py 的短期無悔重構而創建，
確保重構過程中不破壞現有功能。
"""

import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional, Tuple

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from config import Config, ConfigError


class TestConfigParsing(unittest.TestCase):
    """測試配置解析功能"""
    
    def setUp(self):
        """設置測試環境"""
        # 創建臨時 .env 檔案用於測試
        self.temp_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()
        os.chdir(self.temp_dir)
        
        # 備份原始環境變數
        self.original_env = {}
        config_keys = [
            'OPENAI_API_KEY', 'CLAUDE_API_KEY', 'ANTHROPIC_API_KEY',
            'OPENAI_MODEL', 'CLAUDE_MODEL', 'STAGE1_BATCH_SIZE'
        ]
        for key in config_keys:
            if key in os.environ:
                self.original_env[key] = os.environ[key]
                del os.environ[key]
    
    def tearDown(self):
        """清理測試環境"""
        # 恢復原始目錄
        os.chdir(self.original_cwd)
        
        # 恢復原始環境變數
        for key, value in self.original_env.items():
            os.environ[key] = value
        
        # 清理可能設定的測試環境變數
        test_keys = [
            'OPENAI_API_KEY', 'CLAUDE_API_KEY', 'ANTHROPIC_API_KEY',
            'TEST_KEY', 'QUOTED_KEY', 'COMMENT_KEY'
        ]
        for key in test_keys:
            if key in os.environ:
                del os.environ[key]
    
    def create_env_file(self, content: str):
        """創建測試用的 .env 檔案"""
        with open('.env', 'w', encoding='utf-8') as f:
            f.write(content)
    
    def test_basic_env_parsing(self):
        """測試基本的 .env 解析功能"""
        env_content = '''
# 測試配置
OPENAI_API_KEY=sk-test123
CLAUDE_API_KEY=cl-test456
STAGE1_BATCH_SIZE=25
'''
        self.create_env_file(env_content)
        
        config = Config()
        
        self.assertEqual(os.environ.get('OPENAI_API_KEY'), 'sk-test123')
        self.assertEqual(os.environ.get('CLAUDE_API_KEY'), 'cl-test456') 
        self.assertEqual(os.environ.get('STAGE1_BATCH_SIZE'), '25')
    
    def test_quoted_values_parsing(self):
        """測試引號內值的解析"""
        env_content = '''
OPENAI_API_KEY=sk-test123
QUOTED_KEY="value with spaces"
SINGLE_QUOTED='single quoted value'
QUOTED_WITH_HASH="value with # inside"
'''
        self.create_env_file(env_content)
        
        config = Config()
        
        self.assertEqual(os.environ.get('QUOTED_KEY'), 'value with spaces')
        self.assertEqual(os.environ.get('SINGLE_QUOTED'), 'single quoted value')
        self.assertEqual(os.environ.get('QUOTED_WITH_HASH'), 'value with # inside')
    
    def test_comment_handling(self):
        """測試註釋處理"""
        env_content = '''
OPENAI_API_KEY=sk-test123
# 這是註釋行
TEST_KEY=value # 行尾註釋
COMMENT_KEY="quoted value" # 這個註釋應該被忽略
HASH_IN_VALUE="value with # symbol" # 引號內的 # 應該保留
'''
        self.create_env_file(env_content)
        
        config = Config()
        
        self.assertEqual(os.environ.get('TEST_KEY'), 'value')
        self.assertEqual(os.environ.get('COMMENT_KEY'), 'quoted value')
        self.assertEqual(os.environ.get('HASH_IN_VALUE'), 'value with # symbol')
    
    def test_whitespace_handling(self):
        """測試空白字符處理"""
        env_content = '''
OPENAI_API_KEY=sk-test123
  TRIMMED_KEY  =  trimmed value  
EMPTY_VALUE=
SPACES_KEY=value with spaces
'''
        self.create_env_file(env_content)
        
        config = Config()
        
        self.assertEqual(os.environ.get('TRIMMED_KEY'), 'trimmed value')
        self.assertEqual(os.environ.get('EMPTY_VALUE'), '')
        self.assertEqual(os.environ.get('SPACES_KEY'), 'value with spaces')
    
    def test_api_key_validation(self):
        """測試 API key 驗證邏輯"""
        # 測試有效的 OpenAI key
        env_content = '''
OPENAI_API_KEY=sk-proj-validkey123
'''
        self.create_env_file(env_content)
        
        config = Config()
        key = config.get_api_key('openai')
        self.assertTrue(key.startswith('sk-'))
        
        # 測試 Claude key 別名
        env_content = '''
ANTHROPIC_API_KEY=sk-ant-validkey456
'''
        self.create_env_file(env_content)
        
        config = Config()
        key = config.get_api_key('claude')
        self.assertEqual(key, 'sk-ant-validkey456')
    
    def test_config_groups(self):
        """測試配置分組功能"""
        env_content = '''
OPENAI_API_KEY=sk-test123
OPENAI_MODEL=gpt-4o-mini
OPENAI_MAX_TOKENS=300
STAGE1_BATCH_SIZE=30
'''
        self.create_env_file(env_content)
        
        config = Config()
        
        # 測試 LLM 配置
        llm_config = config.get_llm_config('openai')
        self.assertEqual(llm_config['model'], 'gpt-4o-mini')
        self.assertEqual(llm_config['max_tokens'], 300)
        
        # 測試處理配置
        processing_config = config.get_processing_config('stage1')
        self.assertEqual(processing_config['batch_size'], 30)
    
    def test_parse_env_line_method(self):
        """測試 _parse_env_line() 方法的直接功能"""
        # 創建最小的測試環境
        env_content = '''
OPENAI_API_KEY=sk-test123
'''
        self.create_env_file(env_content)
        config = Config()
        
        # 測試基本解析
        result = config._parse_env_line('KEY=value')
        self.assertEqual(result, ('KEY', 'value'))
        
        # 測試引號處理
        result = config._parse_env_line('QUOTED="value with spaces"')
        self.assertEqual(result, ('QUOTED', 'value with spaces'))
        
        # 測試註釋過濾
        result = config._parse_env_line('KEY=value # comment')
        self.assertEqual(result, ('KEY', 'value'))
        
        # 測試引號內的井號保留
        result = config._parse_env_line('KEY="value # inside" # comment')
        self.assertEqual(result, ('KEY', 'value # inside'))
        
        # 測試忽略的行
        self.assertIsNone(config._parse_env_line('# comment line'))
        self.assertIsNone(config._parse_env_line(''))
        self.assertIsNone(config._parse_env_line('   '))
        self.assertIsNone(config._parse_env_line('invalid_line_without_equals'))
        
        # 測試空白處理
        result = config._parse_env_line('  TRIMMED  =  value  ')
        self.assertEqual(result, ('TRIMMED', 'value'))
    
    def test_config_reload(self):
        """測試配置重載功能"""
        # 創建初始配置
        initial_env = '''
OPENAI_API_KEY=sk-initial123
STAGE1_BATCH_SIZE=30
'''
        self.create_env_file(initial_env)
        config = Config()
        
        # 驗證初始配置
        self.assertEqual(config.get_processing_config('stage1')['batch_size'], 30)
        
        # 更新 .env 檔案
        updated_env = '''
OPENAI_API_KEY=sk-updated456
STAGE1_BATCH_SIZE=60
'''
        self.create_env_file(updated_env)
        
        # 重載配置
        result = config.reload()
        self.assertTrue(result)
        
        # 驗證配置已更新
        self.assertEqual(config.get_processing_config('stage1')['batch_size'], 60)
        self.assertEqual(os.environ.get('OPENAI_API_KEY'), 'sk-updated456')


class TestConfigErrorHandling(unittest.TestCase):
    """測試配置錯誤處理"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()
        os.chdir(self.temp_dir)
    
    def tearDown(self):
        os.chdir(self.original_cwd)
    
    def test_missing_env_file(self):
        """測試缺失 .env 檔案的處理"""
        # 確保沒有 .env 和 .env.sample 檔案
        if os.path.exists('.env'):
            os.remove('.env')
        if os.path.exists('.env.sample'):
            os.remove('.env.sample')
        
        with self.assertRaises(ConfigError):
            Config()


def run_config_tests():
    """運行配置測試套件"""
    print("🧪 開始配置系統測試")
    print("=" * 50)
    
    # 使用現代的測試發現機制
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加測試類別
    suite.addTests(loader.loadTestsFromTestCase(TestConfigParsing))
    suite.addTests(loader.loadTestsFromTestCase(TestConfigErrorHandling))
    
    # 運行測試
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 報告結果
    if result.wasSuccessful():
        print("\n✅ 所有配置測試通過")
        return True
    else:
        print(f"\n❌ 測試失敗: {len(result.failures)} 個失敗, {len(result.errors)} 個錯誤")
        return False


if __name__ == "__main__":
    success = run_config_tests()
    sys.exit(0 if success else 1)