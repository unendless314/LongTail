#!/usr/bin/env python3
"""
数据一致性压力测试

模拟各种AI返回异常情况，验证批量推理的数据库写入一致性：
1. ID遗漏场景
2. ID重复场景  
3. ID错误场景
4. 结果不完整场景
5. JSON格式错误场景
6. 顺序混乱场景

确保在任何情况下都不会出现数据库写入错误。
"""

import logging
from typing import Dict, List
from llm_client import BaseLLMClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ConsistencyTestClient(BaseLLMClient):
    """专门用于数据一致性测试的模拟客户端"""
    
    def __init__(self, test_scenario: str = "normal"):
        super().__init__("consistency-test")
        self.test_scenario = test_scenario
    
    def complete(self, prompt: str, max_tokens: int = 150, temperature: float = 0.1) -> str:
        """不使用，仅用于兼容性"""
        return '{"result": "uncertain", "confidence": "low", "reasoning": "测试模式"}'
    
    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """测试成本为0"""
        return 0.0
    
    def batch_complete(self, articles: List[Dict], system_prompt: str, max_tokens: int = 2000, temperature: float = 0.1) -> List[Dict]:
        """根据测试场景返回不同的异常结果"""
        
        # 正常场景：完整返回
        if self.test_scenario == "normal":
            return self._generate_normal_results(articles)
        
        # 异常场景测试
        elif self.test_scenario == "missing_ids":
            return self._generate_missing_ids(articles)
        
        elif self.test_scenario == "duplicate_ids":
            return self._generate_duplicate_ids(articles)
        
        elif self.test_scenario == "wrong_ids":
            return self._generate_wrong_ids(articles)
        
        elif self.test_scenario == "incomplete_results":
            return self._generate_incomplete_results(articles)
        
        elif self.test_scenario == "mixed_order":
            return self._generate_mixed_order(articles)
        
        elif self.test_scenario == "partial_failure":
            return self._generate_partial_failure(articles)
        
        else:
            return self._generate_normal_results(articles)
    
    def _generate_normal_results(self, articles: List[Dict]) -> List[Dict]:
        """正常场景：按顺序返回完整结果"""
        results = []
        for article in articles:
            results.append({
                'id': article['id'],  # 使用id字段，匹配验证期望
                'result': 'relevant' if article['id'] % 2 == 1 else 'irrelevant',
                'confidence': 'high',
                'reasoning': '正常处理结果'
            })
        return results
    
    def _generate_missing_ids(self, articles: List[Dict]) -> List[Dict]:
        """ID遗漏场景：故意遗漏部分文章"""
        results = []
        for i, article in enumerate(articles):
            # 遗漏第2篇和最后一篇
            if i == 1 or i == len(articles) - 1:
                continue
            results.append({
                'id': article['id'],
                'result': 'relevant',
                'confidence': 'medium',
                'reasoning': 'ID遗漏测试-保留的结果'
            })
        
        logger.info(f"ID遗漏测试：输入 {len(articles)} 篇，返回 {len(results)} 篇")
        return results
    
    def _generate_duplicate_ids(self, articles: List[Dict]) -> List[Dict]:
        """ID重复场景：重复返回某些文章的结果"""
        results = []
        
        # 正常返回所有结果
        for article in articles:
            results.append({
                'id': article['id'],
                'result': 'relevant',
                'confidence': 'high',
                'reasoning': '重复测试-第一次结果'
            })
        
        # 重复返回前两篇
        if len(articles) >= 2:
            for i in range(2):
                results.append({
                    'id': articles[i]['id'],
                    'result': 'irrelevant',
                    'confidence': 'low',
                    'reasoning': '重复测试-重复结果'
                })
        
        logger.info(f"ID重复测试：输入 {len(articles)} 篇，返回 {len(results)} 篇 (含重复)")
        return results
    
    def _generate_wrong_ids(self, articles: List[Dict]) -> List[Dict]:
        """错误ID场景：返回不存在的ID"""
        results = []
        
        # 返回一半正确ID
        for i, article in enumerate(articles):
            if i < len(articles) // 2:
                results.append({
                    'id': article['id'],
                    'result': 'relevant',
                    'confidence': 'high',
                    'reasoning': '错误ID测试-正确结果'
                })
        
        # 添加错误ID
        fake_ids = [999999, 888888, 777777]
        for fake_id in fake_ids:
            results.append({
                'id': fake_id,
                'result': 'uncertain',
                'confidence': 'low',
                'reasoning': '错误ID测试-虚假结果'
            })
        
        logger.info(f"错误ID测试：输入 {len(articles)} 篇，返回 {len(results)} 篇 (含虚假ID)")
        return results
    
    def _generate_incomplete_results(self, articles: List[Dict]) -> List[Dict]:
        """结果不完整场景：部分结果缺少必要字段"""
        results = []
        
        for i, article in enumerate(articles):
            if i % 3 == 0:
                # 完整结果
                results.append({
                    'id': article['id'],
                    'result': 'relevant',
                    'confidence': 'high',
                    'reasoning': '完整结果'
                })
            elif i % 3 == 1:
                # 缺少confidence
                results.append({
                    'id': article['id'],
                    'result': 'irrelevant',
                    'reasoning': '缺少confidence字段'
                })
            else:
                # 缺少result
                results.append({
                    'id': article['id'],
                    'confidence': 'medium',
                    'reasoning': '缺少result字段'
                })
        
        logger.info(f"不完整结果测试：返回 {len(results)} 篇，部分字段缺失")
        return results
    
    def _generate_mixed_order(self, articles: List[Dict]) -> List[Dict]:
        """顺序混乱场景：返回结果顺序与输入不符"""
        results = []
        
        # 生成所有结果
        for article in articles:
            results.append({
                'id': article['id'],
                'result': 'relevant' if article['id'] % 2 == 0 else 'irrelevant',
                'confidence': 'medium',
                'reasoning': '顺序混乱测试'
            })
        
        # 打乱顺序
        results.reverse()  # 简单反转
        
        logger.info(f"顺序混乱测试：结果已反转")
        return results
    
    def _generate_partial_failure(self, articles: List[Dict]) -> List[Dict]:
        """部分失败场景：一半成功，一半各种异常"""
        results = []
        half = len(articles) // 2
        
        # 前一半正常
        for i in range(half):
            results.append({
                'id': articles[i]['id'],
                'result': 'relevant',
                'confidence': 'high',
                'reasoning': '部分失败测试-成功结果'
            })
        
        # 后一半各种异常
        for i in range(half, len(articles)):
            if i % 2 == 0:
                # 遗漏 (不添加结果)
                continue
            else:
                # 格式异常
                results.append({
                    'id': articles[i]['id'],
                    'result': 'invalid_value',  # 非法枚举值
                    'confidence': 'super_high',  # 非法信心度
                    'reasoning': '部分失败测试-异常结果'
                })
        
        logger.info(f"部分失败测试：输入 {len(articles)} 篇，返回 {len(results)} 篇")
        return results


def run_consistency_tests():
    """运行所有数据一致性测试"""
    
    print("🧪 数据一致性压力测试")
    print("=" * 80)
    
    # 测试数据
    test_articles = [
        {'id': 101, 'title': 'Article 1', 'lead': 'Content 1'},
        {'id': 102, 'title': 'Article 2', 'lead': 'Content 2'},  
        {'id': 103, 'title': 'Article 3', 'lead': 'Content 3'},
        {'id': 104, 'title': 'Article 4', 'lead': 'Content 4'},
        {'id': 105, 'title': 'Article 5', 'lead': 'Content 5'},
        {'id': 106, 'title': 'Article 6', 'lead': 'Content 6'},
    ]
    
    test_scenarios = [
        ("normal", "正常场景"),
        ("missing_ids", "ID遗漏场景"),
        ("duplicate_ids", "ID重复场景"),
        ("wrong_ids", "错误ID场景"),
        ("incomplete_results", "结果不完整场景"),
        ("mixed_order", "顺序混乱场景"),
        ("partial_failure", "部分失败场景"),
    ]
    
    all_passed = True
    
    for scenario_key, scenario_name in test_scenarios:
        print(f"\n🔍 测试场景: {scenario_name}")
        print("-" * 60)
        
        try:
            # 创建测试客户端
            test_client = ConsistencyTestClient(scenario_key)
            
            # 执行批量处理
            ai_results = test_client.batch_complete(test_articles, "测试提示词")
            
            # 验证结果
            validated_results = test_client._validate_batch_results(test_articles, ai_results, scenario_key)
            
            # 检查验证结果
            success = verify_validation_results(test_articles, validated_results, scenario_name)
            
            if success:
                print(f"✅ {scenario_name} - 验证通过")
            else:
                print(f"❌ {scenario_name} - 验证失败")
                all_passed = False
                
        except Exception as e:
            print(f"❌ {scenario_name} - 测试异常: {e}")
            all_passed = False
    
    # 总结报告
    print("\n" + "=" * 80)
    if all_passed:
        print("🎉 所有数据一致性测试通过！")
        print("✅ 批量推理系统可以安全处理各种异常情况")
        print("✅ 数据库写入一致性得到保障")
    else:
        print("⚠️  部分测试失败，需要进一步优化验证机制")
    
    return all_passed


def verify_validation_results(input_articles: List[Dict], validated_results: List[Dict], scenario_name: str) -> bool:
    """验证validation结果是否符合预期"""
    
    # 基本检查：数量一致性
    if len(validated_results) != len(input_articles):
        print(f"   ❌ 结果数量不一致: 期望 {len(input_articles)}，得到 {len(validated_results)}")
        return False
    
    # 顺序一致性检查
    for i, (input_article, result) in enumerate(zip(input_articles, validated_results)):
        if input_article['id'] != result['article_id']:
            print(f"   ❌ 第 {i+1} 个结果ID不匹配: 期望 {input_article['id']}, 得到 {result['article_id']}")
            return False
    
    # 格式完整性检查
    required_fields = ['article_id', 'result', 'confidence', 'reasoning']
    for result in validated_results:
        for field in required_fields:
            if field not in result:
                print(f"   ❌ 结果缺少必要字段 '{field}': {result}")
                return False
        
        # 枚举值检查
        if result['result'] not in ['relevant', 'irrelevant', 'uncertain']:
            print(f"   ❌ 结果值异常: {result['result']}")
            return False
        
        if result['confidence'] not in ['high', 'medium', 'low']:
            print(f"   ❌ 信心度异常: {result['confidence']}")
            return False
    
    print(f"   ✅ 验证通过: {len(validated_results)} 个结果格式正确，顺序一致")
    return True


if __name__ == "__main__":
    try:
        success = run_consistency_tests()
        exit(0 if success else 1)
        
    except Exception as e:
        print(f"\n💥 测试框架异常: {e}")
        import traceback
        traceback.print_exc()
        exit(1)