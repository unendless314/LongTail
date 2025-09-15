#!/usr/bin/env python3
"""
GeminiClient 简单测试脚本
用于验证 GeminiClient 的基本功能（本文件在無網路/缺乏外部依賴時將被跳過）
"""

import sys
import pytest
pytestmark = pytest.mark.skip(reason="Skip file in CI: requires external SDK and async plugin")
import asyncio
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime

# 添加 src 目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from config_manager import ConfigManager
from logging_utils import setup_phase14_logging, get_logger
from gemini_client import GeminiClient, ContentResult
from url_loader import URLRecord


# 创建测试用的 URLRecord
@dataclass
class TestURLRecord:
    """测试用的 URLRecord，避免依赖数据库"""
    id: int
    url: str
    title: str
    published: datetime
    result: str
    confidence: str


import pytest


@pytest.mark.skip(reason="Skip async API smoke test in CI without pytest-asyncio/network")
async def test_gemini_client():
    """测试 GeminiClient 的基本功能"""

    try:
        # 1. 加载配置
        print("📋 Loading configuration...")
        config_manager = ConfigManager("config/settings.yaml")

        # 测试配置读取
        gemini_config = config_manager.get_gemini_config()
        print(f"🔧 Generation config: {gemini_config.get('generation_config', {})}")

        # 2. 初始化日志系统
        print("📝 Setting up logging...")
        setup_phase14_logging(
            config_manager=config_manager,
            enable_file_logging=False,  # 测试时不启用文件日志
            console_level='INFO'
        )

        logger = get_logger(__name__)
        logger.info("Test script started")

        # 3. 检查 API Key
        gemini_config = config_manager.get_gemini_config()
        if not gemini_config.get('api_key'):
            logger.error("❌ GEMINI_API_KEY not found in environment variables")
            print("Please set GEMINI_API_KEY in your .env file")
            return False

        # 4. 初始化 GeminiClient
        print("🤖 Initializing GeminiClient...")
        gemini_client = GeminiClient(gemini_config)

        # 5. 创建测试 URL 记录
        test_url = TestURLRecord(
            id=1,
            url="https://blog.anthropic.com",  # 使用一个可靠的测试网站
            title="Anthropic Blog",
            published=datetime.now(),
            result="relevant",
            confidence="high"
        )

        print(f"🌐 Testing with URL: {test_url.url}")

        # 6. 测试内容提取
        print("⏳ Extracting content (this may take a while)...")
        result = await gemini_client.extract_content(test_url)

        # 7. 检查结果
        print("\n📊 Test Results:")
        print("=" * 50)
        print(f"URL ID: {result.url_id}")
        print(f"Success: {result.success}")

        if result.success:
            print("✅ Content extraction successful!")
            print(f"Content length: {len(result.content)} characters")

            # 显示内容前 200 个字符
            preview = result.content[:200] + "..." if len(result.content) > 200 else result.content
            print(f"Content preview:\n{preview}")

        else:
            print("❌ Content extraction failed!")
            print(f"Error: {result.error_message}")

        print("=" * 50)
        return result.success

    except Exception as e:
        logger = get_logger(__name__)
        logger.error(f"Test failed with error: {e}")
        print(f"❌ Test failed: {e}")
        return False


def test_error_classification():
    """测试错误分类功能"""
    print("\n🧪 Testing error classification...")

    # 创建临时 GeminiClient 实例用于测试
    config = {
        'api_key': 'test-key',
        'model': 'gemini-2.5-flash'
    }

    client = GeminiClient(config)

    # 测试不同类型的错误
    test_errors = [
        ("Authentication error", Exception("Invalid API key")),
        ("Rate limit error", Exception("Quota exceeded")),
        ("Timeout error", Exception("Request timeout")),
        ("Server error", Exception("500 Internal Server Error")),
        ("Network error", Exception("Connection failed")),
        ("404 error", Exception("404 Not Found")),
    ]

    print("Error classification tests:")
    for error_name, error in test_errors:
        error_type = client._classify_error(error)
        is_retry = client._is_retry_worthy(error_type)
        print(f"  {error_name}: {error_type} (Retry: {is_retry})")


def test_delay_calculation():
    """测试延迟计算功能"""
    print("\n⏱️  Testing delay calculation...")

    config = {
        'api_key': 'test-key',
        'model': 'gemini-2.5-flash',
        'base_delay': 2.0,
        'max_delay': 60.0,
        'jitter': 0.1
    }

    client = GeminiClient(config)

    print("Delay calculation for retries:")
    for attempt in range(5):
        delay = client._calculate_delay(attempt)
        print(f"  Attempt {attempt + 1}: {delay:.2f}s")


def test_yaml_validation():
    """测试 YAML 验证功能"""
    print("\n📝 Testing YAML validation...")

    config = {
        'api_key': 'test-key',
        'model': 'gemini-2.5-flash'
    }

    client = GeminiClient(config)

    # 测试有效的 YAML
    valid_yaml = """---
summary: "Test article summary"
keywords: ["test", "example", "demo"]
related_topics: ["testing", "validation"]
---

# Test Article

This is a test article content with more than 100 characters to pass the length validation. It contains proper structure and formatting."""

    is_valid, metadata, content = client._validate_yaml_format(valid_yaml)
    print(f"Valid YAML test: {is_valid}")

    # 测试无效的 YAML
    invalid_yaml = """# Test Article

This is content without YAML frontmatter."""

    is_valid, metadata, content = client._validate_yaml_format(invalid_yaml)
    print(f"Invalid YAML test: {is_valid} (Expected: False)")


async def main():
    """主测试函数"""
    print("🚀 Starting GeminiClient Tests\n")

    # 运行基本功能测试
    test_error_classification()
    test_delay_calculation()
    test_yaml_validation()

    # 运行实际 API 测试（需要有效的 API Key）
    print("\n" + "="*60)
    print("🔑 API Test (requires valid GEMINI_API_KEY)")
    print("="*60)

    success = await test_gemini_client()

    print(f"\n🏁 Test Summary: {'✅ PASSED' if success else '❌ FAILED'}")
    return success


if __name__ == "__main__":
    # 运行测试
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
