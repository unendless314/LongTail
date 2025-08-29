#!/usr/bin/env python3
"""
測試新的 AI 模組架構
"""

import sys
import os
from pathlib import Path

# 添加 src 到路徑
sys.path.append(str(Path(__file__).parent / 'src'))

from src.ai.factory import create_title_analyzer, create_project_analyzer
from src.core.models import Article
from datetime import datetime

def test_ai_modules():
    """測試 AI 模組功能"""
    print("🧪 開始測試 AI 模組...")
    
    # 創建測試文章
    test_articles = [
        Article(
            id=1,
            title="New DeFi Protocol Launches on Ethereum with $10M Funding",
            url="https://example.com/article1",
            source="CoinDesk",
            publish_time=datetime.now()
        ),
        Article(
            id=2, 
            title="Bitcoin Price Analysis for Q4 2024",
            url="https://example.com/article2",
            source="CoinTelegraph",
            publish_time=datetime.now()
        ),
        Article(
            id=3,
            title="Introducing ZKSync Protocol: The Future of Layer 2",
            url="https://example.com/article3",
            source="TheBlock",
            publish_time=datetime.now()
        )
    ]
    
    # 為測試添加內容
    test_articles[0].content = "A revolutionary DeFi protocol has launched..."
    test_articles[1].content = "Bitcoin shows strong momentum..."
    test_articles[2].content = "ZKSync revolutionizes scaling..."
    
    # 測試標題分析器
    print("\n🔍 測試標題分析器...")
    title_analyzer = create_title_analyzer(mock_mode=True, batch_size=10)
    
    title_response = title_analyzer.analyze(test_articles, threshold=7.0)
    print(f"✅ 標題分析完成:")
    print(f"   成功: {title_response.success}")
    print(f"   處理數量: {title_response.items_processed}")
    print(f"   Token 使用: {title_response.total_tokens}")
    print(f"   估計成本: ${title_response.estimated_cost:.4f}")
    print(f"   響應時間: {title_response.response_time:.2f}秒")
    
    # 檢查文章是否被正確標記
    high_score_articles = [a for a in test_articles if hasattr(a, 'relevance_score') and a.relevance_score >= 7.0]
    print(f"   高分文章: {len(high_score_articles)} 篇")
    
    for article in high_score_articles:
        print(f"     - {article.title[:50]}... (評分: {article.relevance_score:.1f})")
    
    # 測試項目分析器
    print("\n🔬 測試項目分析器...")
    project_analyzer = create_project_analyzer(mock_mode=True, batch_size=5)
    
    project_response = project_analyzer.analyze(high_score_articles, min_confidence=0.7)
    print(f"✅ 項目分析完成:")
    print(f"   成功: {project_response.success}")
    print(f"   發現項目: {len(project_response.content)}")
    print(f"   Token 使用: {project_response.total_tokens}")
    print(f"   估計成本: ${project_response.estimated_cost:.4f}")
    print(f"   響應時間: {project_response.response_time:.2f}秒")
    
    # 顯示發現的項目
    for project in project_response.content[:3]:  # 只顯示前3個
        print(f"   項目: {project.name}")
        print(f"     類型: {project.category}")
        print(f"     信心度: {project.confidence_score:.2f}")
        print(f"     網站: {project.official_website}")
    
    # 統計摘要
    print("\n📊 分析器統計:")
    title_stats = title_analyzer.get_stats()
    project_stats = project_analyzer.get_stats()
    
    print(f"   標題分析器: {title_stats['call_count']} 次調用, ${title_stats['total_cost']:.4f}")
    print(f"   項目分析器: {project_stats['call_count']} 次調用, ${project_stats['total_cost']:.4f}")
    print(f"   總成本: ${title_stats['total_cost'] + project_stats['total_cost']:.4f}")
    
    print("\n🎉 AI 模組測試完成！")
    return True

if __name__ == "__main__":
    try:
        test_ai_modules()
        print("✅ 所有測試通過")
        sys.exit(0)
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)