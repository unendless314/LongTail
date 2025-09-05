#!/usr/bin/env python3
"""
批量推理模式效果对比测试

对比批量推理模式 vs 逐一处理模式的：
- 处理时间
- 成本效率 
- 准确性
- 错误处理能力
"""

import time
import logging
from typing import Dict, List
from datetime import datetime

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src'))

from stage1.llm_client import create_llm_client
from stage1.stage1_filter import Stage1Filter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 测试数据集
TEST_ARTICLES = [
    {
        'id': 1,
        'title': 'New DeFi Protocol "YieldMax" Launches with $50M IDO on Ethereum',
        'url': 'https://defi.news/yieldmax-launch',
        'lead': 'YieldMax, a revolutionary yield farming protocol, announces its Initial DEX Offering (IDO) with $50M funding round starting next Monday.',
        'published': '2024-12-01'
    },
    {
        'id': 2,
        'title': 'Bitcoin Price Analysis: Technical Indicators Show Bullish Pattern',
        'url': 'https://crypto-analysis.com/btc-technical',
        'lead': 'Bitcoin technical analysis reveals a strong bullish pattern with RSI indicating potential breakout above $45,000 resistance level.',
        'published': '2024-12-01'
    },
    {
        'id': 3,
        'title': 'Solana-Based Gaming Token "PlayCoin" Announces Token Generation Event',
        'url': 'https://gaming-crypto.com/playcoin-tge',
        'lead': 'PlayCoin (PLAY) will conduct its Token Generation Event (TGE) on December 15th, with gaming partnerships and NFT marketplace integration.',
        'published': '2024-12-01'
    },
    {
        'id': 4,
        'title': 'Crypto Education: Understanding Smart Contracts for Beginners',
        'url': 'https://crypto-edu.com/smart-contracts-guide',
        'lead': 'Complete beginner guide to understanding smart contracts, their applications, and how they work on different blockchain networks.',
        'published': '2024-12-01'
    },
    {
        'id': 5,
        'title': 'Layer 2 Solution "FastChain" Mainnet Launch Scheduled for Q1 2025',
        'url': 'https://layer2.news/fastchain-mainnet',
        'lead': 'FastChain announces mainnet launch for Q1 2025, featuring 100,000 TPS capability and cross-chain bridge functionality.',
        'published': '2024-12-01'
    },
    {
        'id': 6,
        'title': 'Weekly Crypto Market Roundup: Altcoins Show Mixed Signals',
        'url': 'https://market-news.com/weekly-roundup',
        'lead': 'This week altcoins performance analysis showing mixed signals with some DeFi tokens gaining while meme coins declined.',
        'published': '2024-11-30'
    },
    {
        'id': 7,
        'title': 'Cross-Chain DEX "OmniSwap" Beta Testing Begins with Multi-Chain Support',
        'url': 'https://defi-beta.com/omniswap-testing',
        'lead': 'OmniSwap starts beta testing phase supporting Ethereum, BSC, and Polygon with plans for token launch in early 2025.',
        'published': '2024-12-01'
    },
    {
        'id': 8,
        'title': 'Regulatory Update: EU Crypto Framework Implementation Timeline',
        'url': 'https://crypto-regulation.com/eu-framework',
        'lead': 'European Union releases detailed timeline for crypto regulation implementation affecting exchanges and DeFi protocols.',
        'published': '2024-12-01'
    }
]

def test_processing_modes():
    """测试两种处理模式的效果对比"""
    
    print("🧪 批量推理模式 vs 逐一处理模式效果对比")
    print("=" * 80)
    
    # 创建测试客户端和过滤器
    print("\n🔧 初始化测试环境")
    mock_client = create_llm_client('mock', model='test-model')
    filter_instance = Stage1Filter(mock_client, ":memory:")  # 使用内存数据库
    
    test_results = {}
    
    # 测试1: 批量推理模式
    print("\n1️⃣ 测试批量推理模式")
    print("-" * 50)
    
    start_time = time.time()
    batch_results = filter_instance.filter_articles(TEST_ARTICLES, use_batch_mode=True)
    batch_time = time.time() - start_time
    
    # 分析结果
    batch_stats = analyze_results(batch_results, "批量推理")
    batch_stats['processing_time'] = batch_time
    test_results['batch_mode'] = batch_stats
    
    print(f"   处理时间: {batch_time:.2f} 秒")
    print(f"   成功处理: {batch_stats['success_count']}/{batch_stats['total_count']}")
    print(f"   相关文章: {batch_stats['relevant_count']}")
    print(f"   准确率评估: {batch_stats['accuracy_score']:.1%}")
    
    # 清理客户端统计
    mock_client = create_llm_client('mock', model='test-model')
    filter_instance = Stage1Filter(mock_client, ":memory:")
    
    # 测试2: 逐一处理模式  
    print("\n2️⃣ 测试逐一处理模式")
    print("-" * 50)
    
    start_time = time.time()
    sequential_results = filter_instance.filter_articles(TEST_ARTICLES, use_batch_mode=False)
    sequential_time = time.time() - start_time
    
    # 分析结果
    sequential_stats = analyze_results(sequential_results, "逐一处理")
    sequential_stats['processing_time'] = sequential_time
    test_results['sequential_mode'] = sequential_stats
    
    print(f"   处理时间: {sequential_time:.2f} 秒")
    print(f"   成功处理: {sequential_stats['success_count']}/{sequential_stats['total_count']}")
    print(f"   相关文章: {sequential_stats['relevant_count']}")
    print(f"   准确率评估: {sequential_stats['accuracy_score']:.1%}")
    
    # 对比分析
    print("\n📊 效果对比分析")
    print("=" * 80)
    
    speed_improvement = (sequential_time - batch_time) / sequential_time * 100
    print(f"⚡ 处理速度提升: {speed_improvement:.1f}% (从 {sequential_time:.2f}s 到 {batch_time:.2f}s)")
    
    if batch_stats['success_count'] == sequential_stats['success_count']:
        print("✅ 处理成功率: 两种模式一致")
    else:
        print(f"⚠️  处理成功率差异: 批量 {batch_stats['success_count']} vs 逐一 {sequential_stats['success_count']}")
    
    accuracy_diff = batch_stats['accuracy_score'] - sequential_stats['accuracy_score']
    if abs(accuracy_diff) < 0.05:
        print("✅ 准确性: 两种模式基本一致")
    else:
        print(f"⚠️  准确性差异: {accuracy_diff:+.1%}")
    
    # LLM 统计对比
    print("\n💰 LLM使用统计对比")
    print("-" * 50)
    
    batch_llm_stats = mock_client.get_usage_stats()
    
    # 重新创建客户端获取逐一模式统计
    sequential_client = create_llm_client('mock', model='test-model') 
    sequential_filter = Stage1Filter(sequential_client, ":memory:")
    sequential_filter.filter_articles(TEST_ARTICLES, use_batch_mode=False)
    sequential_llm_stats = sequential_client.get_usage_stats()
    
    print(f"批量模式 - 请求次数: {batch_llm_stats['requests']}, 总tokens: {batch_llm_stats['total_tokens']}, 成本: ${batch_llm_stats['cost_usd']:.6f}")
    print(f"逐一模式 - 请求次数: {sequential_llm_stats['requests']}, 总tokens: {sequential_llm_stats['total_tokens']}, 成本: ${sequential_llm_stats['cost_usd']:.6f}")
    
    requests_reduction = (sequential_llm_stats['requests'] - batch_llm_stats['requests']) / sequential_llm_stats['requests'] * 100
    print(f"📉 网络请求减少: {requests_reduction:.1f}%")
    
    if batch_llm_stats['cost_usd'] < sequential_llm_stats['cost_usd']:
        cost_saving = (sequential_llm_stats['cost_usd'] - batch_llm_stats['cost_usd']) / sequential_llm_stats['cost_usd'] * 100
        print(f"💰 成本节省: {cost_saving:.1f}%")
    
    print("\n🏆 推荐建议")
    print("-" * 50)
    
    if speed_improvement > 50 and abs(accuracy_diff) < 0.1:
        print("✅ 强烈推荐使用批量推理模式")
        print("   - 显著提升处理速度")
        print("   - 保持相同准确性")
        print("   - 减少网络请求开销")
    elif speed_improvement > 20:
        print("✅ 推荐使用批量推理模式")
        print("   - 中等程度速度提升")
        print("   - 准确性基本一致")
    else:
        print("⚠️  两种模式效果相近，可根据具体需求选择")
    
    return test_results

def analyze_results(results: List[Dict], mode_name: str) -> Dict:
    """分析处理结果"""
    
    total_count = len(results)
    success_count = len([r for r in results if r['stage1_result'] != 'error'])
    error_count = total_count - success_count
    
    relevant_count = len([r for r in results if r['stage1_result'] == 'relevant'])
    irrelevant_count = len([r for r in results if r['stage1_result'] == 'irrelevant'])
    uncertain_count = len([r for r in results if r['stage1_result'] == 'uncertain'])
    
    # 简单准确性评估 (基于测试数据已知答案)
    expected_relevant_ids = {1, 3, 5, 7}  # 预期的相关文章ID
    actual_relevant_ids = {r['article_id'] for r in results if r['stage1_result'] == 'relevant'}
    
    correct_relevant = len(expected_relevant_ids & actual_relevant_ids)
    correct_irrelevant = len({2, 4, 6, 8} & {r['article_id'] for r in results if r['stage1_result'] == 'irrelevant'})
    
    accuracy_score = (correct_relevant + correct_irrelevant) / total_count
    
    return {
        'mode_name': mode_name,
        'total_count': total_count,
        'success_count': success_count,
        'error_count': error_count,
        'relevant_count': relevant_count,
        'irrelevant_count': irrelevant_count,
        'uncertain_count': uncertain_count,
        'accuracy_score': accuracy_score,
        'expected_relevant': expected_relevant_ids,
        'actual_relevant': actual_relevant_ids
    }

if __name__ == "__main__":
    try:
        test_results = test_processing_modes()
        print("\n✅ 批量推理模式测试完成")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()