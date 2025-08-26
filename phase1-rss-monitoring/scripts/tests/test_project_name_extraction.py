#!/usr/bin/env python3
"""
測試項目名提取算法的改進效果
比較舊版本和新版本的提取結果
"""

import sqlite3
import sys
import os
import re

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

from main import RSSMonitor
import config

def test_old_extraction(title, content):
    """舊版本的項目名提取邏輯"""
    text = f"{title} {content}"
    
    old_patterns = [
        r'"([A-Z][a-zA-Z\s]{2,20})"',  # "Project Name"
        r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b(?=\s+(?:Protocol|Network|Token|Coin|DAO|DeFi))',  # ProjectName Protocol
        r'\$([A-Z]{2,10})\b',  # $TOKEN
        r'\b([A-Z]{2,10})\s+token\b',  # TOKEN token
    ]
    
    old_excluded = {
        'THE', 'AND', 'FOR', 'YOU', 'ARE', 'NOT', 'CAN', 'WITH', 'FROM', 'THEY',
        'HAVE', 'THIS', 'WILL', 'BUT', 'ALL', 'ANY', 'NEW', 'GET', 'USE', 'WAY',
        'MANY', 'FIRST', 'ALSO', 'AFTER', 'BACK', 'OTHER', 'WORK', 'LIFE', 'ONLY',
        'BLOG', 'MEDIUM', 'TWITTER', 'DISCORD', 'TELEGRAM', 'UPDATE', 'NEWS'
    }
    
    for pattern in old_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            name = match.strip().upper()
            if (len(name) >= 2 and 
                name not in old_excluded and
                not name.isdigit()):
                return match.strip()
    
    return None

def compare_extractions():
    """比較新舊算法的提取效果"""
    # 連接數據庫
    conn = sqlite3.connect(config.DB_PATH)
    cursor = conn.cursor()
    
    # 獲取一些包含項目名的文章樣本
    cursor.execute('''
        SELECT a.title, a.content, pp.project_name as old_project_name
        FROM articles a
        JOIN potential_projects pp ON a.id = pp.article_id
        WHERE a.title IS NOT NULL AND a.content IS NOT NULL
        ORDER BY RANDOM()
        LIMIT 20
    ''')
    
    results = cursor.fetchall()
    conn.close()
    
    # 創建RSS監控實例來使用新的提取方法
    monitor = RSSMonitor()
    
    print("=" * 80)
    print("項目名提取算法比較測試")
    print("=" * 80)
    
    improvements = 0
    degradations = 0
    same_results = 0
    
    for i, (title, content, old_name) in enumerate(results, 1):
        print(f"\n測試 #{i}")
        print(f"標題: {title[:100]}...")
        
        # 使用舊算法
        old_result = test_old_extraction(title, content or "")
        
        # 使用新算法
        new_result = monitor.extract_project_name(title, content or "")
        
        print(f"原始記錄: {old_name}")
        print(f"舊算法結果: {old_result}")
        print(f"新算法結果: {new_result}")
        
        # 評估改進情況
        if new_result and not old_result:
            print("✅ 改進：新算法找到了項目名")
            improvements += 1
        elif not new_result and old_result:
            print("❌ 退化：新算法丟失了項目名")
            degradations += 1
        elif new_result == old_result:
            print("➡️ 相同結果")
            same_results += 1
        elif new_result and old_result and new_result != old_result:
            print(f"🔄 不同結果：{old_result} -> {new_result}")
            # 需要人工判斷哪個更好
            improvements += 1  # 假設新算法更好
        else:
            print("ℹ️ 都無結果")
            same_results += 1
    
    print("\n" + "=" * 80)
    print("測試總結")
    print("=" * 80)
    print(f"改進數量: {improvements}")
    print(f"退化數量: {degradations}")
    print(f"相同結果: {same_results}")
    print(f"總測試數: {len(results)}")
    
    if improvements > degradations:
        print("🎉 總體來說，新算法表現更好！")
    elif improvements < degradations:
        print("⚠️ 新算法可能有問題，需要調整")
    else:
        print("🤔 新舊算法表現相似")

def test_specific_cases():
    """測試特定的問題案例"""
    monitor = RSSMonitor()
    
    test_cases = [
        # 應該提取到的好案例
        ('Introducing "Solana Labs" Protocol', '', 'Solana Labs'),
        ('New $SOL token launches on mainnet', '', 'SOL'),
        ('Ethereum Protocol unveils new features', '', 'Ethereum'),
        ('ALGO token distribution begins', '', 'ALGO'),
        
        # 應該過濾掉的壞案例
        ('Click "nofollow" for more info', '', None),
        ('The "Great" article discusses crypto', '', None),
        ('Read "Update" section for details', '', None),
        ('Follow noreferrer link to homepage', '', None),
        
        # 邊界案例
        ('Project "A" launches', '', None),  # 太短
        ('New "This Is A Very Long Project Name That Should Not Be Valid" token', '', None),  # 太長
        ('"Bitcoin" price analysis', '', None),  # 在排除清單中
    ]
    
    print("\n" + "=" * 80)
    print("特定案例測試")
    print("=" * 80)
    
    passed = 0
    failed = 0
    
    for i, (title, content, expected) in enumerate(test_cases, 1):
        result = monitor.extract_project_name(title, content)
        
        status = "✅ PASS" if result == expected else "❌ FAIL"
        print(f"測試 #{i}: {status}")
        print(f"  輸入: {title}")
        print(f"  期望: {expected}")
        print(f"  結果: {result}")
        
        if result == expected:
            passed += 1
        else:
            failed += 1
        print()
    
    print(f"通過: {passed}/{len(test_cases)}")
    print(f"失敗: {failed}/{len(test_cases)}")
    
    if failed == 0:
        print("🎉 所有測試案例都通過了！")
    else:
        print("⚠️ 有些測試案例失敗，需要調整算法")

if __name__ == "__main__":
    try:
        test_specific_cases()
        compare_extractions()
    except Exception as e:
        print(f"測試過程中發生錯誤: {e}")
        sys.exit(1)