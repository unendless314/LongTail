#!/usr/bin/env python3
"""
從 Phase 8 匯出已篩選的 URL 清單到 CSV
"""

import sqlite3
import csv
import os
from datetime import datetime

def export_urls_to_csv():
    """匯出 Phase 8 篩選結果到 CSV"""
    
    # Phase 8 資料庫路徑
    db_path = "../phase8-smart-screening/data/index.db"
    if not os.path.exists(db_path):
        print("❌ Phase 8 數據庫不存在:", db_path)
        return
    
    # 連接數據庫
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 查詢已篩選的相關文章
    query = """
    SELECT 
        a.title,
        a.url,
        a.lead,
        a.stage1_result,
        a.stage1_confidence,
        s.title as source_title,
        a.published
    FROM articles_index a
    JOIN sources s ON a.source_id = s.id
    WHERE a.stage1_processed = 1 
    AND a.stage1_result IN ('relevant', 'uncertain')
    ORDER BY a.stage1_result, a.stage1_confidence DESC, a.published DESC
    """
    
    cursor.execute(query)
    results = cursor.fetchall()
    
    # 準備 CSV 檔案
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_file = f"data/input/phase8_filtered_urls_{timestamp}.csv"
    os.makedirs("data/input", exist_ok=True)
    
    # 寫入 CSV
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'title', 'url', 'lead', 'ai_result', 'confidence', 
            'source', 'published'
        ])
        writer.writerows(results)
    
    conn.close()
    
    print(f"✅ 成功匯出 {len(results)} 個 URL 到: {csv_file}")
    print(f"   - relevant: {len([r for r in results if r[3] == 'relevant'])}")
    print(f"   - uncertain: {len([r for r in results if r[3] == 'uncertain'])}")

if __name__ == "__main__":
    export_urls_to_csv()