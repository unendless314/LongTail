#!/usr/bin/env python3
"""
Phase8 智能筛选 - 测试套件总览

快速展示所有可用测试及其功能
"""

import os
from pathlib import Path

def show_test_summary():
    """显示测试套件总览"""
    
    print("🧪 Phase8 智能筛选 - 测试套件总览")
    print("=" * 80)
    
    test_categories = {
        "🔬 智能筛选核心测试": {
            "stage1/batch_mode_test.py": {
                "description": "批量推理 vs 逐一处理效果对比",
                "key_metrics": "93.7%速度提升, 准确性一致",
                "api_required": False
            },
            "stage1/data_consistency_test.py": {
                "description": "数据一致性压力测试 (7种异常场景)",
                "key_metrics": "100%数据完整性保障",
                "api_required": False
            },
            "stage1/dynamic_batch_size_test.py": {
                "description": "动态批次大小防呆测试",
                "key_metrics": "1-100篇任意大小处理",
                "api_required": False
            },
            "stage1/real_data_test.py": {
                "description": "真实OpenAI/Claude API测试",
                "key_metrics": "成本统计, 响应时间测量",
                "api_required": True
            }
        },
        "🗃️ 基础设施测试": {
            "rss_sources/rss_integration_test.py": {
                "description": "RSS源管理和文章抓取",
                "key_metrics": "600+源处理, OPML解析",
                "api_required": False
            },
            "storage/storage_integration_test.py": {
                "description": "双重存储系统验证",
                "key_metrics": "SQLite+文件系统一致性",
                "api_required": False
            }
        },
        "🔗 集成测试": {
            "integration/integration_test.py": {
                "description": "端到端完整流程测试",
                "key_metrics": "RSS→筛选→入库全链路",
                "api_required": True
            }
        }
    }
    
    total_tests = 0
    api_tests = 0
    
    for category, tests in test_categories.items():
        print(f"\n{category}")
        print("-" * 60)
        
        for test_file, info in tests.items():
            total_tests += 1
            if info["api_required"]:
                api_tests += 1
                
            api_icon = "🔑" if info["api_required"] else "🆓"
            print(f"  {api_icon} {test_file}")
            print(f"     📋 {info['description']}")
            print(f"     📊 {info['key_metrics']}")
            
            # 检查文件是否存在
            test_path = Path(__file__).parent / test_file
            if test_path.exists():
                print(f"     ✅ 文件存在")
            else:
                print(f"     ❌ 文件缺失")
    
    # 统计信息
    print(f"\n📈 测试套件统计")
    print("=" * 60)
    print(f"总测试数量: {total_tests}")
    print(f"免费测试: {total_tests - api_tests} (无需API密钥)")
    print(f"付费测试: {api_tests} (需要API密钥)")
    
    # API密钥状态检查
    print(f"\n🔑 API密钥状态")
    print("-" * 30)
    openai_key = os.getenv('OPENAI_API_KEY')
    claude_key = os.getenv('ANTHROPIC_API_KEY')
    
    if openai_key:
        print("✅ OPENAI_API_KEY: 已设置")
    else:
        print("❌ OPENAI_API_KEY: 未设置")
        
    if claude_key:
        print("✅ ANTHROPIC_API_KEY: 已设置")
    else:
        print("❌ ANTHROPIC_API_KEY: 未设置")
    
    # 运行建议
    print(f"\n🏃 运行建议")
    print("-" * 30)
    
    if openai_key or claude_key:
        print("🎉 可运行所有测试:")
        print("   ./run_tests.sh")
    else:
        print("🔧 可运行免费测试:")
        print("   python3 stage1/batch_mode_test.py")
        print("   python3 stage1/data_consistency_test.py") 
        print("   python3 stage1/dynamic_batch_size_test.py")
        print("   python3 rss_sources/rss_integration_test.py")
        print("   python3 storage/storage_integration_test.py")
        print("")
        print("💡 设置API密钥后可运行完整测试:")
        print("   export OPENAI_API_KEY='your-key'")
        print("   ./run_tests.sh")
    
    print(f"\n📚 详细文档: tests/README.md")
    print("=" * 80)


if __name__ == "__main__":
    show_test_summary()