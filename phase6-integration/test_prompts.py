#!/usr/bin/env python3
"""
Prompt 測試工具

用於測試和調試 System Prompt 和 User Prompt 效果，無需執行完整 pipeline。
用戶可以：
1. 修改 config/prompts/ 下的配置文件
2. 使用這個工具快速測試效果
3. 比較不同 prompt 版本的結果

使用方法：
  python3 test_prompts.py --input data/test_cases/sample.csv
  python3 test_prompts.py --input data/test_cases/sample.csv --save-output
  python3 test_prompts.py --list-test-cases
"""

import sys
import argparse
import json
from datetime import datetime
from pathlib import Path

# 添加 src 到路徑
sys.path.append(str(Path(__file__).parent / 'src'))

# 載入環境變數
from dotenv import load_dotenv
load_dotenv()

from ai.factory import create_title_analyzer
from core.data_source import DataSourceFactory, DataSourceConfig

def main():
    parser = argparse.ArgumentParser(description='Prompt 測試工具')
    parser.add_argument('--input', '-i', help='測試數據文件路徑')
    parser.add_argument('--budget', '-b', type=float, default=5.0, help='測試預算 (預設: $5)')
    parser.add_argument('--threshold', '-t', type=float, default=7.0, help='篩選門檻 (預設: 7.0)')
    parser.add_argument('--save-output', '-s', action='store_true', help='保存輸出結果')
    parser.add_argument('--mock', '-m', action='store_true', help='使用 Mock 模式')
    parser.add_argument('--list-test-cases', '-l', action='store_true', help='列出可用的測試案例')
    
    args = parser.parse_args()
    
    if args.list_test_cases:
        list_test_cases()
        return
    
    if not args.input:
        parser.error('--input is required when not using --list-test-cases')
    
    print(f"🧪 Prompt 測試工具")
    print(f"📁 輸入檔案: {args.input}")
    print(f"💰 預算: ${args.budget}")
    print(f"🎯 門檻: {args.threshold}")
    print(f"🤖 模式: {'Mock' if args.mock else 'Real API'}")
    print("=" * 60)
    
    # 載入測試數據
    data_config = DataSourceConfig(batch_size=1000, strict_validation=False)
    data_source = DataSourceFactory.create_data_source(args.input, data_config)
    
    articles = []
    for batch in data_source.load_batches():
        articles.extend(batch)
    
    print(f"📋 載入了 {len(articles)} 篇測試文章")
    
    # 創建分析器
    analyzer = create_title_analyzer(
        mock_mode=args.mock,
        batch_size=len(articles),
        max_retries=1
    )
    
    print(f"🔄 開始分析...")
    
    # 執行分析
    response = analyzer.analyze(articles, threshold=args.threshold)
    
    if response.success:
        print(f"✅ 分析完成!")
        print(f"💰 成本: ${response.estimated_cost:.6f}")
        print(f"📊 篩選結果: {len([a for a in articles if hasattr(a, 'relevance_score') and a.relevance_score >= args.threshold])}/{len(articles)} 篇文章")
        
        # 顯示結果
        print("\n📋 詳細結果:")
        print("-" * 60)
        for article in articles:
            if hasattr(article, 'relevance_score'):
                status = "✅ 通過" if article.relevance_score >= args.threshold else "❌ 未通過"
                print(f"{status} [{article.relevance_score:.1f}] {article.title}")
                if hasattr(article, 'project_name') and article.project_name:
                    print(f"    項目: {article.project_name}")
                if hasattr(article, 'urgency_level'):
                    print(f"    緊急度: {article.urgency_level}")
        
        # 保存輸出
        if args.save_output:
            save_test_output(articles, args, response)
            
    else:
        print(f"❌ 分析失敗: {response.error_message}")
        sys.exit(1)

def list_test_cases():
    """列出可用的測試案例"""
    test_dir = Path("data/test_cases")
    if not test_dir.exists():
        print("📁 測試案例目錄不存在，請先創建 data/test_cases/")
        return
    
    test_files = list(test_dir.glob("*.csv"))
    if test_files:
        print("📋 可用的測試案例:")
        for file in test_files:
            print(f"  - {file}")
    else:
        print("📋 沒有找到測試案例文件 (*.csv)")
        print("💡 請將測試數據放在 data/test_cases/ 目錄下")

def save_test_output(articles, args, response):
    """保存測試輸出"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = Path(f"data/test_outputs/title_analysis_test_{timestamp}.json")
    
    result = {
        'test_info': {
            'input_file': args.input,
            'threshold': args.threshold,
            'budget': args.budget,
            'mock_mode': args.mock,
            'timestamp': timestamp,
        },
        'analysis_result': {
            'total_articles': len(articles),
            'articles_above_threshold': len([a for a in articles if hasattr(a, 'relevance_score') and a.relevance_score >= args.threshold]),
            'estimated_cost': response.estimated_cost,
            'success': response.success,
        },
        'articles': [
            {
                'title': article.title,
                'source': article.source,
                'relevance_score': getattr(article, 'relevance_score', None),
                'project_name': getattr(article, 'project_name', None),
                'urgency_level': getattr(article, 'urgency_level', None),
                'confidence': getattr(article, 'confidence', None),
            }
            for article in articles
        ]
    }
    
    # 確保輸出目錄存在
    output_file.parent.mkdir(exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"💾 測試結果已保存: {output_file}")

if __name__ == "__main__":
    main()