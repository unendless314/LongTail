#!/usr/bin/env python3
"""
基準數據集導出工具
將檢測結果導出為CSV格式，便於人工標注和分析
"""

import sqlite3
import csv
import json
import os
import sys
from datetime import datetime

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
import config

def export_baseline_to_csv(output_path: str = "evaluation_data/baseline_dataset.csv") -> None:
    """將基準數據集導出為CSV格式"""
    
    # 確保輸出目錄存在
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    conn = sqlite3.connect(config.DB_PATH)
    cursor = conn.cursor()
    
    # 獲取帶有完整信息的檢測結果
    cursor.execute('''
        SELECT 
            pp.id as detection_id,
            pp.article_id,
            pp.project_name,
            pp.keywords_matched,
            pp.confidence,
            pp.detected_at,
            a.title as article_title,
            a.url as article_url,
            a.content,
            a.published,
            s.title as source_title,
            s.url as source_url
        FROM potential_projects pp
        JOIN articles a ON pp.article_id = a.id
        JOIN sources s ON a.source_id = s.id
        ORDER BY pp.confidence DESC, pp.detected_at DESC
    ''')
    
    results = cursor.fetchall()
    
    # 定義CSV欄位
    fieldnames = [
        'detection_id', 'article_id', 'project_name', 'keywords_matched', 
        'confidence', 'detected_at', 'article_title', 'article_url',
        'content_preview', 'article_published', 'source_title', 'source_url',
        'manual_label', 'label_notes', 'label_timestamp'
    ]
    
    # 寫入CSV文件
    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for row in results:
            (detection_id, article_id, project_name, keywords_matched, confidence, 
             detected_at, article_title, article_url, content, published, 
             source_title, source_url) = row
            
            # 截取內容預覽
            content_preview = (content[:200] + "...") if content and len(content) > 200 else content
            
            writer.writerow({
                'detection_id': detection_id,
                'article_id': article_id,
                'project_name': project_name or 'Unknown',
                'keywords_matched': keywords_matched,
                'confidence': confidence,
                'detected_at': detected_at,
                'article_title': article_title,
                'article_url': article_url,
                'content_preview': content_preview,
                'article_published': published,
                'source_title': source_title,
                'source_url': source_url,
                'manual_label': '',  # 待標注
                'label_notes': '',   # 待標注
                'label_timestamp': ''  # 待標注
            })
    
    conn.close()
    
    print(f"✅ 基準數據集已導出到: {output_path}")
    print(f"📊 導出了 {len(results)} 個檢測結果")
    
    return output_path

def create_stratified_sample(input_csv: str, output_csv: str, samples_per_confidence: int = 20) -> None:
    """創建分層抽樣的標注樣本"""
    
    # 讀取原始數據
    data_by_confidence = {'high': [], 'medium': [], 'low': []}
    
    with open(input_csv, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            confidence = row['confidence']
            if confidence in data_by_confidence:
                data_by_confidence[confidence].append(row)
    
    # 分層抽樣
    sample_data = []
    for confidence, data in data_by_confidence.items():
        # 取前N個樣本（已按信心度和時間排序）
        samples = data[:samples_per_confidence]
        sample_data.extend(samples)
        print(f"📊 {confidence} 信心度: 選取 {len(samples)} 個樣本")
    
    # 寫入樣本文件
    if sample_data:
        with open(output_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=sample_data[0].keys())
            writer.writeheader()
            writer.writerows(sample_data)
        
        print(f"✅ 標注樣本已保存到: {output_csv}")
        print(f"📋 總樣本數: {len(sample_data)}")
    
    return len(sample_data)

def analyze_current_dataset() -> dict:
    """分析當前數據集的基本統計信息"""
    
    conn = sqlite3.connect(config.DB_PATH)
    cursor = conn.cursor()
    
    # 基本統計
    cursor.execute('''
        SELECT 
            COUNT(*) as total_detections,
            COUNT(DISTINCT project_name) as unique_projects,
            COUNT(DISTINCT article_id) as unique_articles,
            MIN(detected_at) as first_detection,
            MAX(detected_at) as last_detection
        FROM potential_projects
    ''')
    
    basic_stats = dict(zip(
        ['total_detections', 'unique_projects', 'unique_articles', 'first_detection', 'last_detection'],
        cursor.fetchone()
    ))
    
    # 信心度分佈
    cursor.execute('''
        SELECT confidence, COUNT(*) as count
        FROM potential_projects
        GROUP BY confidence
        ORDER BY 
            CASE confidence 
                WHEN 'high' THEN 1 
                WHEN 'medium' THEN 2 
                WHEN 'low' THEN 3 
            END
    ''')
    
    confidence_dist = dict(cursor.fetchall())
    
    # 前10個最常見的項目名
    cursor.execute('''
        SELECT project_name, COUNT(*) as count
        FROM potential_projects
        WHERE project_name IS NOT NULL AND project_name != ''
        GROUP BY project_name
        ORDER BY count DESC
        LIMIT 10
    ''')
    
    top_projects = dict(cursor.fetchall())
    
    # 前10個最活躍的關鍵字
    cursor.execute('''
        SELECT keywords_matched, COUNT(*) as count
        FROM potential_projects
        GROUP BY keywords_matched
        ORDER BY count DESC
        LIMIT 10
    ''')
    
    top_keywords = dict(cursor.fetchall())
    
    # 按日期統計檢測數量
    cursor.execute('''
        SELECT DATE(detected_at) as date, COUNT(*) as count
        FROM potential_projects
        GROUP BY DATE(detected_at)
        ORDER BY date DESC
        LIMIT 7
    ''')
    
    daily_counts = dict(cursor.fetchall())
    
    conn.close()
    
    return {
        'basic_stats': basic_stats,
        'confidence_distribution': confidence_dist,
        'top_projects': top_projects,
        'top_keywords': top_keywords,
        'daily_counts': daily_counts
    }

def generate_analysis_report():
    """生成數據集分析報告"""
    
    analysis = analyze_current_dataset()
    
    print("\n📊 當前數據集分析報告")
    print("=" * 60)
    
    # 基本統計
    stats = analysis['basic_stats']
    print(f"🔢 基本統計:")
    print(f"  總檢測數: {stats['total_detections']}")
    print(f"  唯一項目名: {stats['unique_projects']}")
    print(f"  涉及文章: {stats['unique_articles']}")
    print(f"  檢測期間: {stats['first_detection']} 到 {stats['last_detection']}")
    
    # 信心度分佈
    print(f"\n🎯 信心度分佈:")
    total = sum(analysis['confidence_distribution'].values())
    for confidence, count in analysis['confidence_distribution'].items():
        percentage = (count / total * 100) if total > 0 else 0
        print(f"  {confidence}: {count} ({percentage:.1f}%)")
    
    # 熱門項目
    print(f"\n🏆 前10個最常檢測項目:")
    for i, (project, count) in enumerate(analysis['top_projects'].items(), 1):
        print(f"  {i}. {project}: {count} 次")
    
    # 熱門關鍵字
    print(f"\n🔑 前5個最活躍關鍵字組合:")
    for i, (keywords, count) in enumerate(list(analysis['top_keywords'].items())[:5], 1):
        print(f"  {i}. '{keywords}': {count} 次")
    
    # 每日統計
    print(f"\n📅 近7日檢測統計:")
    for date, count in analysis['daily_counts'].items():
        print(f"  {date}: {count} 個檢測")
    
    # 保存分析結果
    analysis['generated_at'] = datetime.now().isoformat()
    
    analysis_path = f"evaluation_data/dataset_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(analysis_path, 'w', encoding='utf-8') as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2)
    
    print(f"\n📄 詳細分析已保存到: {analysis_path}")

def main():
    """主函數"""
    print("🚀 基準數據集導出工具")
    print("=" * 40)
    
    # 生成數據集分析報告
    generate_analysis_report()
    
    # 導出完整基準數據集
    full_csv_path = export_baseline_to_csv()
    
    # 創建分層抽樣的標注樣本
    sample_csv_path = "evaluation_data/labeling_sample.csv"
    sample_count = create_stratified_sample(full_csv_path, sample_csv_path, samples_per_confidence=15)
    
    print(f"\n📋 使用指南:")
    print(f"1. 完整數據集: {full_csv_path}")
    print(f"2. 標注樣本: {sample_csv_path} ({sample_count} 個樣本)")
    print(f"3. 在Excel中打開標注樣本，填寫 manual_label 欄位：")
    print(f"   - 'positive': 真實的項目檢測")
    print(f"   - 'negative': 錯誤的檢測結果")
    print(f"4. 填寫 label_notes 欄位添加備注")
    print(f"5. 填寫 label_timestamp 欄位記錄標注時間")

if __name__ == "__main__":
    main()