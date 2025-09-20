"""
Platform Masters 單元測試

測試 UniversalPlatformMaster 和 PlatformMasterFactory 的功能：
- Prompt 載入和格式化
- 平台配置處理
- 錯誤處理和驗證
- 零程式碼平台擴展
- 工廠模式批量創建
"""

import os
import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch, Mock

from src.platform_masters import UniversalPlatformMaster, PlatformMasterFactory
from src.exceptions import PlatformError


@pytest.fixture
def sample_prompt_content():
    """範例 prompt 內容"""
    return """你是專業的內容創作專家。

## 任務目標
將提供的文章轉換為優質內容。

## 創作要求
- 保持專業性
- 確保內容品質

---

請基於以下內容進行創作：

{article_content}"""


@pytest.fixture
def sample_article_content():
    """範例文章內容"""
    return """# 加密貨幣市場分析

## 市場概況
加密貨幣市場近期表現活躍，比特幣價格創新高。

## 技術分析
從技術面來看，多項指標顯示上升趨勢持續。

## 結論
投資者應保持謹慎並做好風險管理。"""


@pytest.fixture
def platform_config():
    """平台配置"""
    return {
        'system_prompt_file': '/test/path/prompt.txt',
        'enabled': True
    }


@pytest.fixture
def temp_prompt_file(sample_prompt_content):
    """創建臨時 prompt 檔案"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write(sample_prompt_content)
        temp_path = f.name

    yield temp_path

    # 清理
    try:
        os.unlink(temp_path)
    except FileNotFoundError:
        pass


@pytest.fixture
def real_prompt_files():
    """使用真實的 prompt 檔案進行整合測試"""
    # 檢查真實 prompt 檔案是否存在
    project_root = Path(__file__).parent.parent
    prompt_files = {
        'Twitter': project_root / 'prompts' / 'twitter_master.txt',
        'LinkedIn': project_root / 'prompts' / 'linkedin_master.txt',
        'IG': project_root / 'prompts' / 'ig_master.txt'
    }

    # 檢查檔案是否存在
    existing_files = {}
    for platform, path in prompt_files.items():
        if path.exists():
            existing_files[platform] = str(path)

    return existing_files


class TestUniversalPlatformMaster:
    """UniversalPlatformMaster 測試"""

    def test_init_success(self, temp_prompt_file):
        """測試成功初始化"""
        config = {
            'system_prompt_file': temp_prompt_file,
            'enabled': True
        }

        master = UniversalPlatformMaster('TestPlatform', config)

        assert master.platform_name == 'TestPlatform'
        assert master.enabled is True
        assert hasattr(master, 'prompt_template')
        assert '{article_content}' in master.prompt_template

    def test_init_file_not_found(self):
        """測試檔案不存在的情況"""
        config = {
            'system_prompt_file': '/nonexistent/path/prompt.txt',
            'enabled': True
        }

        with pytest.raises(PlatformError) as exc_info:
            UniversalPlatformMaster('TestPlatform', config)

        assert "Failed to initialize platform master" in str(exc_info.value)

    def test_init_missing_placeholder(self):
        """測試 prompt 檔案缺少必要佔位符"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write("This prompt is missing the required placeholder.")
            temp_path = f.name

        try:
            config = {
                'system_prompt_file': temp_path,
                'enabled': True
            }

            with pytest.raises(PlatformError) as exc_info:
                UniversalPlatformMaster('TestPlatform', config)

            assert "missing '{article_content}' placeholder" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_prepare_prompt_success(self, temp_prompt_file, sample_article_content):
        """測試成功準備 prompt"""
        config = {
            'system_prompt_file': temp_prompt_file,
            'enabled': True
        }

        master = UniversalPlatformMaster('TestPlatform', config)
        result = master.prepare_prompt(sample_article_content)

        assert sample_article_content in result
        assert '你是專業的內容創作專家' in result
        assert '{article_content}' not in result  # 佔位符應該被替換

    def test_prepare_prompt_error_handling(self, temp_prompt_file):
        """測試 prompt 準備的錯誤處理"""
        config = {
            'system_prompt_file': temp_prompt_file,
            'enabled': True
        }

        master = UniversalPlatformMaster('TestPlatform', config)

        # 測試空內容
        with pytest.raises(PlatformError):
            master.validate_content("")

        # 測試內容過短
        with pytest.raises(PlatformError):
            master.validate_content("短")

    def test_get_output_filename(self, temp_prompt_file):
        """測試檔名生成"""
        config = {
            'system_prompt_file': temp_prompt_file,
            'enabled': True
        }

        master = UniversalPlatformMaster('TestPlatform', config)
        filename = master.get_output_filename('2370')

        assert filename == '2370_TestPlatform.md'

    def test_get_platform_info(self, temp_prompt_file):
        """測試平台資訊取得"""
        config = {
            'system_prompt_file': temp_prompt_file,
            'enabled': True
        }

        master = UniversalPlatformMaster('TestPlatform', config)
        info = master.get_platform_info()

        assert info['platform_name'] == 'TestPlatform'
        assert info['enabled'] is True
        assert info['prompt_loaded'] is True
        assert info['prompt_length'] > 0
        assert 'config' in info

    def test_validate_content_success(self, temp_prompt_file, sample_article_content):
        """測試內容驗證成功"""
        config = {
            'system_prompt_file': temp_prompt_file,
            'enabled': True
        }

        master = UniversalPlatformMaster('TestPlatform', config)
        result = master.validate_content(sample_article_content)

        assert result is True

    def test_validate_content_failures(self, temp_prompt_file):
        """測試內容驗證失敗情況"""
        config = {
            'system_prompt_file': temp_prompt_file,
            'enabled': True
        }

        master = UniversalPlatformMaster('TestPlatform', config)

        # 空內容
        with pytest.raises(PlatformError, match="empty"):
            master.validate_content("")

        # 內容過短
        with pytest.raises(PlatformError, match="too short"):
            master.validate_content("短文")

        # 純符號內容（足夠長但無實際文字）
        with pytest.raises(PlatformError, match="insufficient text"):
            master.validate_content("!@#$%^&*()_+{}|:<>?!@#$%^&*()_+{}|:<>?!@#$%^&*()_+")

    def test_is_enabled(self, temp_prompt_file):
        """測試啟用狀態檢查"""
        # 啟用的平台
        enabled_config = {
            'system_prompt_file': temp_prompt_file,
            'enabled': True
        }
        enabled_master = UniversalPlatformMaster('TestPlatform', enabled_config)
        assert enabled_master.is_enabled() is True

        # 停用的平台
        disabled_config = {
            'system_prompt_file': temp_prompt_file,
            'enabled': False
        }
        disabled_master = UniversalPlatformMaster('TestPlatform', disabled_config)
        assert disabled_master.is_enabled() is False

    def test_get_prompt_preview(self, temp_prompt_file):
        """測試 prompt 預覽功能"""
        config = {
            'system_prompt_file': temp_prompt_file,
            'enabled': True
        }

        master = UniversalPlatformMaster('TestPlatform', config)
        preview = master.get_prompt_preview(50)

        assert len(preview) <= 53  # 50 + "..."
        assert preview.startswith('你是專業的內容創作專家')

    def test_string_representations(self, temp_prompt_file):
        """測試字串表示方法"""
        config = {
            'system_prompt_file': temp_prompt_file,
            'enabled': True
        }

        master = UniversalPlatformMaster('TestPlatform', config)

        str_repr = str(master)
        assert 'TestPlatform' in str_repr
        assert 'enabled' in str_repr

        repr_str = repr(master)
        assert 'UniversalPlatformMaster' in repr_str
        assert 'TestPlatform' in repr_str


class TestPlatformMasterFactory:
    """PlatformMasterFactory 測試"""

    def test_create_platform_master_success(self, temp_prompt_file):
        """測試成功創建平台處理器"""
        config = {
            'system_prompt_file': temp_prompt_file,
            'enabled': True
        }

        master = PlatformMasterFactory.create_platform_master('TestPlatform', config)

        assert isinstance(master, UniversalPlatformMaster)
        assert master.platform_name == 'TestPlatform'

    def test_create_platform_master_failure(self):
        """測試創建平台處理器失敗"""
        config = {
            'system_prompt_file': '/nonexistent/file.txt',
            'enabled': True
        }

        with pytest.raises(PlatformError):
            PlatformMasterFactory.create_platform_master('TestPlatform', config)

    def test_create_all_enabled_masters_success(self, temp_prompt_file):
        """測試批量創建啟用的平台處理器"""
        # 創建多個臨時 prompt 檔案
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write("Template 1: {article_content}")
            temp_file_1 = f.name

        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write("Template 2: {article_content}")
            temp_file_2 = f.name

        try:
            platforms_config = {
                'Platform1': {
                    'system_prompt_file': temp_file_1,
                    'enabled': True
                },
                'Platform2': {
                    'system_prompt_file': temp_file_2,
                    'enabled': True
                },
                'Platform3': {
                    'system_prompt_file': temp_prompt_file,
                    'enabled': False  # 停用
                }
            }

            masters = PlatformMasterFactory.create_all_enabled_masters(platforms_config)

            # 應該只創建啟用的平台
            assert len(masters) == 2
            assert 'Platform1' in masters
            assert 'Platform2' in masters
            assert 'Platform3' not in masters

            # 驗證每個處理器
            for master in masters.values():
                assert isinstance(master, UniversalPlatformMaster)
                assert master.is_enabled()

        finally:
            os.unlink(temp_file_1)
            os.unlink(temp_file_2)

    def test_create_all_enabled_masters_partial_failure(self, temp_prompt_file):
        """測試部分平台創建失敗的情況"""
        platforms_config = {
            'GoodPlatform': {
                'system_prompt_file': temp_prompt_file,
                'enabled': True
            },
            'BadPlatform': {
                'system_prompt_file': '/nonexistent/file.txt',
                'enabled': True
            }
        }

        # 應該成功創建好的平台，警告壞的平台
        masters = PlatformMasterFactory.create_all_enabled_masters(platforms_config)

        assert len(masters) == 1
        assert 'GoodPlatform' in masters
        assert 'BadPlatform' not in masters

    def test_create_all_enabled_masters_total_failure(self):
        """測試所有平台都創建失敗的情況"""
        platforms_config = {
            'BadPlatform1': {
                'system_prompt_file': '/nonexistent/file1.txt',
                'enabled': True
            },
            'BadPlatform2': {
                'system_prompt_file': '/nonexistent/file2.txt',
                'enabled': True
            }
        }

        with pytest.raises(PlatformError, match="Failed to create any platform masters"):
            PlatformMasterFactory.create_all_enabled_masters(platforms_config)

    @pytest.mark.parametrize("enabled_count,disabled_count", [
        (0, 0),    # 空配置
        (1, 0),    # 只有啟用的平台
        (0, 3),    # 只有停用的平台
        (2, 1),    # 混合情況：少量
        (5, 3),    # 混合情況：中等數量
        (10, 0),   # 大量啟用平台
    ])
    def test_get_enabled_platforms_logic(self, enabled_count, disabled_count):
        """測試get_enabled_platforms函數邏輯，支援任意數量和命名的平台"""
        # 動態生成測試配置
        config = {}
        expected_enabled = []

        # 創建啟用的平台（任意命名）
        for i in range(enabled_count):
            platform_name = f"EnabledPlatform_{i}_{hash(str(i)) % 1000}"  # 確保名稱唯一
            config[platform_name] = {
                'enabled': True,
                'system_prompt_file': f'prompt_{i}.txt'  # 任意檔名
            }
            expected_enabled.append(platform_name)

        # 創建停用的平台（任意命名）
        for i in range(disabled_count):
            platform_name = f"DisabledPlatform_{i}_{hash(str(i+1000)) % 1000}"
            config[platform_name] = {
                'enabled': False,
                'system_prompt_file': f'another_prompt_{i}.txt'  # 任意檔名
            }

        # 測試函數邏輯
        result = PlatformMasterFactory.get_enabled_platforms(config)

        # 驗證結果
        assert isinstance(result, list)
        assert len(result) == enabled_count

        # 驗證所有啟用的平台都在結果中
        for platform in expected_enabled:
            assert platform in result

        # 驗證沒有停用的平台在結果中
        for platform_name in config:
            if not config[platform_name].get('enabled', False):
                assert platform_name not in result

    @pytest.mark.parametrize("total_platforms", [0, 1, 5, 20])
    def test_get_all_platforms_logic(self, total_platforms):
        """測試get_all_platforms函數邏輯，支援任意數量的平台"""
        # 動態生成測試配置
        config = {}
        expected_all = []

        for i in range(total_platforms):
            platform_name = f"Platform_{i}_{hash(str(i)) % 1000}"
            config[platform_name] = {
                'enabled': i % 2 == 0,  # 隨機啟用/停用
                'system_prompt_file': f'file_{i}.txt'
            }
            expected_all.append(platform_name)

        # 測試函數邏輯
        result = PlatformMasterFactory.get_all_platforms(config)

        # 驗證結果
        assert isinstance(result, list)
        assert len(result) == total_platforms

        # 驗證所有平台都在結果中（不論啟用狀態）
        for platform in expected_all:
            assert platform in result

    def test_enabled_platforms_edge_cases(self):
        """測試邊緣情況：配置格式異常"""
        # 測試缺少enabled字段的情況
        config_missing_enabled = {
            'Platform1': {'system_prompt_file': 'test.txt'},  # 缺少enabled
            'Platform2': {'enabled': True, 'system_prompt_file': 'test.txt'}
        }

        result = PlatformMasterFactory.get_enabled_platforms(config_missing_enabled)
        # 只有明確enabled:true的平台應該被包含
        assert len(result) == 1
        assert 'Platform2' in result
        assert 'Platform1' not in result

    def test_platform_name_flexibility(self):
        """測試平台名稱的靈活性：支援任意命名格式"""
        config = {
            'Twitter': {'enabled': True, 'system_prompt_file': 'twitter.txt'},
            'linkedin-pro': {'enabled': True, 'system_prompt_file': 'linkedin.txt'},
            'IG_Stories': {'enabled': True, 'system_prompt_file': 'ig.txt'},
            'My Custom Platform 123': {'enabled': True, 'system_prompt_file': 'custom.txt'},
            '抖音': {'enabled': True, 'system_prompt_file': 'douyin.txt'},  # 中文平台名
            'platform.with.dots': {'enabled': False, 'system_prompt_file': 'dots.txt'}
        }

        enabled = PlatformMasterFactory.get_enabled_platforms(config)
        all_platforms = PlatformMasterFactory.get_all_platforms(config)

        # 驗證各種命名格式都被正確處理
        assert len(enabled) == 5  # 5個啟用的平台
        assert len(all_platforms) == 6  # 6個總平台
        assert 'Twitter' in enabled
        assert 'linkedin-pro' in enabled
        assert 'IG_Stories' in enabled
        assert 'My Custom Platform 123' in enabled
        assert '抖音' in enabled
        assert 'platform.with.dots' not in enabled  # 停用的不應在啟用列表中
        assert 'platform.with.dots' in all_platforms  # 但應在總列表中


class TestRealPromptsIntegration:
    """真實 prompt 檔案整合測試"""

    def test_real_prompts_loading(self, real_prompt_files, sample_article_content):
        """測試載入真實的 prompt 檔案"""
        if not real_prompt_files:
            pytest.skip("No real prompt files found")

        for platform, prompt_file in real_prompt_files.items():
            config = {
                'system_prompt_file': prompt_file,
                'enabled': True
            }

            # 測試創建平台處理器
            master = UniversalPlatformMaster(platform, config)
            assert master.platform_name == platform
            assert master.is_enabled()

            # 測試 prompt 準備
            result = master.prepare_prompt(sample_article_content)
            assert sample_article_content in result
            assert len(result) > len(sample_article_content)

            print(f"✅ {platform} platform master loaded successfully")

    def test_zero_code_platform_expansion(self, real_prompt_files):
        """測試零程式碼平台擴展能力"""
        if not real_prompt_files:
            pytest.skip("No real prompt files found")

        # 模擬新增一個虛擬平台
        config = {
            'NewPlatform': {
                'system_prompt_file': list(real_prompt_files.values())[0],  # 使用現有檔案
                'enabled': True
            }
        }

        # 應該能成功創建新平台處理器
        masters = PlatformMasterFactory.create_all_enabled_masters(config)
        assert 'NewPlatform' in masters

        new_master = masters['NewPlatform']
        assert new_master.platform_name == 'NewPlatform'
        assert new_master.get_output_filename('test') == 'test_NewPlatform.md'

        print("✅ Zero-code platform expansion verified")


class TestContentQuality:
    """內容品質測試"""

    def test_prompt_output_quality(self, real_prompt_files, sample_article_content):
        """測試 prompt 輸出品質"""
        if not real_prompt_files:
            pytest.skip("No real prompt files found")

        for platform, prompt_file in real_prompt_files.items():
            config = {
                'system_prompt_file': prompt_file,
                'enabled': True
            }

            master = UniversalPlatformMaster(platform, config)
            result = master.prepare_prompt(sample_article_content)

            # 品質檢查
            assert len(result) > 500  # 應該有足夠的 prompt 內容
            assert sample_article_content in result  # 應該包含原文
            assert '{article_content}' not in result  # 佔位符應該被替換

            # 檢查是否包含平台特定指導
            result_lower = result.lower()
            if platform == 'Twitter':
                assert any(keyword in result_lower for keyword in ['thread', 'twitter', '280'])
            elif platform == 'LinkedIn':
                assert any(keyword in result_lower for keyword in ['linkedin', '思想領導', 'professional'])
            elif platform == 'IG':
                assert any(keyword in result_lower for keyword in ['instagram', 'carousel', '視覺'])

            print(f"✅ {platform} prompt quality check passed")


if __name__ == '__main__':
    pytest.main([__file__, '-v'])