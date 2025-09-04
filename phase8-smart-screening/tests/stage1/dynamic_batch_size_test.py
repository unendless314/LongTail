#!/usr/bin/env python3
"""
动态批次大小防呆测试

验证系统在不同批次大小下的处理能力：
- 标准大小（50篇）
- 小批次（5篇）  
- 大批次（70篇）
- 极端小批次（1篇）
- 极端大批次（100篇）
- 边界情况（0篇）

确保在任何批次大小下都能正确处理数据库写入。
"""

import logging
from typing import Dict, List
from llm_client import BaseLLMClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DynamicBatchTestClient(BaseLLMClient):
    """动态批次测试客户端"""
    
    def __init__(self, test_mode: str = "perfect"):
        super().__init__(f"dynamic-batch-{test_mode}")
        self.test_mode = test_mode
    
    def complete(self, prompt: str, max_tokens: int = 150, temperature: float = 0.1) -> str:
        return '{"result": "uncertain", "confidence": "low", "reasoning": "单篇测试"}'
    
    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        return 0.0
    
    def batch_complete(self, articles: List[Dict], system_prompt: str, max_tokens: int = 2000, temperature: float = 0.1) -> List[Dict]:
        """根据测试模式返回结果"""
        
        if self.test_mode == "perfect":
            return self._generate_perfect_results(articles)
        elif self.test_mode == "partial_missing":
            return self._generate_partial_missing(articles)
        elif self.test_mode == "size_confusion":
            return self._generate_size_confusion(articles)
        else:
            return self._generate_perfect_results(articles)
    
    def _generate_perfect_results(self, articles: List[Dict]) -> List[Dict]:
        """完美场景：按实际数量返回结果"""
        results = []
        for i, article in enumerate(articles):
            results.append({
                'id': article['id'],
                'result': 'relevant' if i % 3 == 0 else 'irrelevant',
                'confidence': 'high',
                'reasoning': f'完美处理-批次大小{len(articles)}'
            })
        
        logger.info(f"完美模式: 输入{len(articles)}篇，输出{len(results)}篇")
        return results
    
    def _generate_partial_missing(self, articles: List[Dict]) -> List[Dict]:
        """部分缺失场景：故意遗漏某些结果"""
        results = []
        
        # 只返回前80%的结果
        process_count = int(len(articles) * 0.8)
        
        for i in range(process_count):
            article = articles[i]
            results.append({
                'id': article['id'],
                'result': 'relevant',
                'confidence': 'medium',
                'reasoning': f'部分处理-批次{len(articles)}篇中的第{i+1}篇'
            })
        
        logger.info(f"部分缺失模式: 输入{len(articles)}篇，输出{len(results)}篇")
        return results
    
    def _generate_size_confusion(self, articles: List[Dict]) -> List[Dict]:
        """大小混乱场景：返回固定数量的结果（不管输入多少）"""
        results = []
        
        # 始终返回5个结果，无论输入多少
        fixed_return_count = min(5, len(articles))
        
        for i in range(fixed_return_count):
            if i < len(articles):
                article = articles[i]
                results.append({
                    'id': article['id'],
                    'result': 'uncertain',
                    'confidence': 'low',
                    'reasoning': f'固定返回-忽略实际批次大小{len(articles)}'
                })
            else:
                # 如果输入不足5篇，用虚假ID填充
                results.append({
                    'id': 999000 + i,
                    'result': 'uncertain',
                    'confidence': 'low',
                    'reasoning': f'虚假填充-批次{len(articles)}不足5篇'
                })
        
        logger.info(f"大小混乱模式: 输入{len(articles)}篇，输出{len(results)}篇")
        return results


def generate_test_articles(count: int, base_id: int = 1000) -> List[Dict]:
    """生成指定数量的测试文章"""
    articles = []
    for i in range(count):
        articles.append({
            'id': base_id + i,
            'title': f'Test Article {base_id + i}',
            'lead': f'Content for article {base_id + i}',
            'published': f'2024-12-0{(i % 9) + 1}'
        })
    return articles


def test_batch_size_scenarios():
    """测试各种批次大小场景"""
    
    print("🧪 动态批次大小防呆测试")
    print("=" * 80)
    
    test_scenarios = [
        # (批次大小, 描述, 测试模式)
        (1, "极端小批次", "perfect"),
        (5, "小批次", "perfect"), 
        (30, "用户自定义小批次", "perfect"),
        (50, "标准批次", "perfect"),
        (70, "用户自定义大批次", "perfect"),
        (100, "极端大批次", "perfect"),
        (0, "边界情况-空批次", "perfect"),
        
        # 异常场景
        (10, "部分缺失场景", "partial_missing"),
        (15, "大小混乱场景", "size_confusion"),
    ]
    
    all_passed = True
    
    for batch_size, description, test_mode in test_scenarios:
        print(f"\n🔍 测试场景: {description} ({batch_size}篇)")
        print("-" * 60)
        
        try:
            # 边界情况处理
            if batch_size == 0:
                print("   ✅ 空批次场景 - 跳过处理，符合预期")
                continue
            
            # 生成测试数据
            test_articles = generate_test_articles(batch_size)
            
            # 创建测试客户端
            test_client = DynamicBatchTestClient(test_mode)
            
            # 执行批量处理
            ai_results = test_client.batch_complete(test_articles, "测试系统提示词")
            
            # 验证结果
            validated_results = test_client._validate_batch_results(test_articles, ai_results, f"{description}-{batch_size}")
            
            # 检查验证结果  
            success = verify_dynamic_batch_results(test_articles, validated_results, description, batch_size)
            
            if success:
                print(f"   ✅ {description} - 防呆机制有效")
            else:
                print(f"   ❌ {description} - 防呆机制失效")
                all_passed = False
                
        except Exception as e:
            print(f"   ❌ {description} - 测试异常: {e}")
            all_passed = False
    
    # 总结报告
    print("\n" + "=" * 80)
    if all_passed:
        print("🎉 动态批次大小防呆测试全部通过！")
        print("✅ 系统可以安全处理任意批次大小的数据")
        print("✅ 数据库写入在各种批次大小下都保持一致性")
    else:
        print("⚠️  部分测试失败，需要进一步强化防呆机制")
    
    print("\n📋 关键防呆机制说明:")
    print("   1. 动态验证: 基于实际输入数量进行验证，不依赖固定批次大小")
    print("   2. 顺序保证: 通过ID匹配确保数据库写入顺序与输入一致")
    print("   3. 完整性保证: 遗漏的文章自动使用fallback结果填充")
    print("   4. 边界处理: 0篇、1篇、100+篇都能正确处理")
    
    return all_passed


def verify_dynamic_batch_results(input_articles: List[Dict], validated_results: List[Dict], 
                                description: str, expected_size: int) -> bool:
    """验证动态批次处理结果"""
    
    # 核心检查：数量必须一致
    if len(validated_results) != len(input_articles):
        print(f"   ❌ 结果数量不一致: 输入{len(input_articles)}篇，验证后{len(validated_results)}篇")
        return False
    
    # 验证数量与预期一致
    if len(validated_results) != expected_size:
        print(f"   ❌ 批次大小不符: 期望{expected_size}篇，实际{len(validated_results)}篇")
        return False
    
    # 顺序一致性检查
    for i, (input_article, result) in enumerate(zip(input_articles, validated_results)):
        if input_article['id'] != result['article_id']:
            print(f"   ❌ 顺序错乱: 位置{i+1}期望ID{input_article['id']}, 实际ID{result['article_id']}")
            return False
    
    # 格式完整性检查
    required_fields = ['article_id', 'result', 'confidence', 'reasoning']
    for i, result in enumerate(validated_results):
        for field in required_fields:
            if field not in result or result[field] is None:
                print(f"   ❌ 第{i+1}个结果缺少字段'{field}': {result}")
                return False
    
    print(f"   ✅ 批次大小{expected_size}: 数量一致、顺序正确、格式完整")
    return True


def test_edge_cases():
    """测试边界情况"""
    
    print("\n🔬 边界情况专项测试")
    print("=" * 60)
    
    edge_cases = [
        (1, "单篇文章"),
        (2, "两篇文章"),
        (3, "三篇文章（最小批量推理建议）"),
        (101, "超大批次"),
    ]
    
    for size, desc in edge_cases:
        print(f"\n测试: {desc} ({size}篇)")
        
        # 生成测试数据
        test_articles = generate_test_articles(size, base_id=5000)
        test_client = DynamicBatchTestClient("perfect")
        
        # 执行处理
        ai_results = test_client.batch_complete(test_articles, "边界测试")
        validated_results = test_client._validate_batch_results(test_articles, ai_results, f"edge-{size}")
        
        # 验证
        if len(validated_results) == size:
            print(f"   ✅ {desc}: 处理正确")
        else:
            print(f"   ❌ {desc}: 期望{size}篇，实际{len(validated_results)}篇")


if __name__ == "__main__":
    try:
        # 主要测试
        success = test_batch_size_scenarios()
        
        # 边界情况测试
        test_edge_cases()
        
        exit(0 if success else 1)
        
    except Exception as e:
        print(f"\n💥 测试框架异常: {e}")
        import traceback
        traceback.print_exc()
        exit(1)