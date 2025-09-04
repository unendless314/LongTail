#!/usr/bin/env python3
"""
真实数据LLM测试脚本

使用真实的OpenAI/Claude API测试批量推理功能
"""

import os
import sys
from pathlib import Path
import logging

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from src.stage1.llm_client import create_llm_client
from src.stage1.stage1_filter import Stage1Filter
from src.stage1.stage1_batch_processor import Stage1BatchProcessor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_real_llm():
    """测试真实LLM API"""
    
    print("🚀 真实数据LLM测试")
    print("=" * 60)
    
    # 检查API密钥
    openai_key = os.getenv('OPENAI_API_KEY')
    claude_key = os.getenv('ANTHROPIC_API_KEY')
    
    if not openai_key and not claude_key:
        print("❌ 错误: 未找到API密钥")
        print("请设置环境变量：")
        print("  export OPENAI_API_KEY='your-key'")
        print("  或")  
        print("  export ANTHROPIC_API_KEY='your-key'")
        return False
    
    # 选择可用的LLM
    if openai_key:
        provider = 'openai'
        api_key = openai_key
        model = 'gpt-4o-mini'
        print(f"✅ 使用 OpenAI {model}")
    else:
        provider = 'claude'
        api_key = claude_key
        model = 'claude-3-haiku-20240307'
        print(f"✅ 使用 Claude {model}")
    
    # 创建测试数据
    test_articles = [
        {
            'id': 1001,
            'title': 'LayerZero Announces $ZRO Token Launch with Airdrop for Early Users',
            'url': 'https://example.com/layerzero-token',
            'lead': 'LayerZero, the omnichain interoperability protocol, has officially announced the launch of its native ZRO token with a major airdrop for early ecosystem participants.',
            'published': '2024-12-03'
        },
        {
            'id': 1002,
            'title': 'Bitcoin Price Analysis: Technical Indicators Signal Potential Rally',
            'url': 'https://example.com/btc-analysis',
            'lead': 'Bitcoin technical analysis reveals strong support at $42,000 with RSI showing bullish divergence, suggesting potential rally to $48,000 resistance.',
            'published': '2024-12-03'
        },
        {
            'id': 1003,
            'title': 'Ethereum Foundation Announces Grant Program for DeFi Innovation',
            'url': 'https://example.com/eth-grants',
            'lead': 'The Ethereum Foundation launches a $10M grant program focused on DeFi infrastructure improvements and developer tooling enhancements.',
            'published': '2024-12-03'
        },
        {
            'id': 1004,
            'title': 'New Solana-Based DEX "SolSwap" Launches with LP Token Distribution',
            'url': 'https://example.com/solswap-launch', 
            'lead': 'SolSwap, a new automated market maker on Solana, launches with native SOLS token distribution to liquidity providers and early supporters.',
            'published': '2024-12-03'
        },
        {
            'id': 1005,
            'title': 'Crypto Market Weekly Roundup: Altcoins Show Mixed Performance',
            'url': 'https://example.com/weekly-roundup',
            'lead': 'This weeks cryptocurrency market analysis showing mixed performance across altcoins with DeFi tokens gaining while meme coins decline.',
            'published': '2024-12-02'
        }
    ]
    
    print(f"\n📝 测试数据: {len(test_articles)} 篇文章")
    for article in test_articles:
        print(f"  - [{article['id']}] {article['title'][:50]}...")
    
    try:
        # 创建LLM客户端
        print(f"\n🔧 创建 {provider} 客户端...")
        llm_client = create_llm_client(provider, api_key, model, rate_limit=60)
        
        # 创建Stage1Filter
        stage1_filter = Stage1Filter(llm_client, ":memory:")  # 使用内存数据库测试
        
        print("\n🧠 开始LLM分析...")
        print("=" * 40)
        
        # 测试批量模式
        print("\n1️⃣ 批量推理模式测试")
        results = stage1_filter.filter_articles(test_articles, use_batch_mode=True)
        
        # 显示结果
        print(f"\n📊 分析结果 ({len(results)} 篇):")
        relevant_count = 0
        for result in results:
            status_icon = "🟢" if result['stage1_result'] == 'relevant' else "🔴" if result['stage1_result'] == 'irrelevant' else "🟡"
            print(f"  {status_icon} [{result['article_id']}] {result['stage1_result']} ({result['stage1_confidence']})")
            if result['stage1_result'] == 'relevant':
                relevant_count += 1
        
        print(f"\n📈 统计摘要:")
        print(f"  总文章数: {len(results)}")
        print(f"  相关文章: {relevant_count}")
        print(f"  相关率: {relevant_count/len(results):.1%}")
        
        # 显示LLM使用统计
        usage_stats = llm_client.get_usage_stats()
        print(f"\n💰 LLM使用统计:")
        print(f"  模型: {usage_stats['model']}")
        print(f"  请求次数: {usage_stats['requests']}")
        print(f"  总Tokens: {usage_stats['total_tokens']:,}")
        print(f"  预估成本: ${usage_stats['cost_usd']:.6f}")
        print(f"  平均响应时间: {usage_stats['avg_response_time']:.2f}秒")
        
        print("\n✅ 真实LLM测试成功!")
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_database_integration():
    """测试数据库集成"""
    print("\n🗃️ 数据库集成测试")
    print("=" * 40)
    
    # 检查数据库是否存在
    db_path = "data/index.db"
    if not Path(db_path).exists():
        print("❌ 数据库文件不存在，请先运行:")
        print("  python3 scripts/init_database.py")
        print("  python3 scripts/fetch_all.py")
        return False
    
    print("✅ 找到数据库文件")
    
    # 检查是否有待处理数据
    import sqlite3
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.execute("""
                SELECT COUNT(*) FROM articles_index 
                WHERE stage1_processed = 0 OR stage1_processed IS NULL
            """)
            pending_count = cursor.fetchone()[0]
            
            cursor = conn.execute("SELECT COUNT(*) FROM articles_index")
            total_count = cursor.fetchone()[0]
        
        print(f"📊 数据库状态:")
        print(f"  总文章数: {total_count:,}")
        print(f"  待处理: {pending_count:,}")
        print(f"  已处理: {total_count - pending_count:,}")
        
        if pending_count == 0:
            print("⚠️  没有待处理文章，如需重置可运行:")
            print("  UPDATE articles_index SET stage1_processed = 0;")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ 数据库检查失败: {e}")
        return False


if __name__ == "__main__":
    print("🧪 Phase8 智能筛选 - 真实数据测试")
    print("=" * 80)
    
    # 测试1: 真实LLM API
    llm_success = test_real_llm()
    
    # 测试2: 数据库集成  
    if llm_success:
        db_success = test_database_integration()
        
        if db_success:
            print("\n🎉 系统就绪! 可以开始真实数据处理:")
            print("  python3 src/stage1/integration_test.py")
        else:
            print("\n📋 下一步: 准备数据库")
            print("  1. python3 scripts/init_database.py")
            print("  2. python3 scripts/fetch_all.py")
    
    print("\n" + "=" * 80)