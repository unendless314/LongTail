#!/usr/bin/env python3
"""
Stage 1 分析工具

提供階段1篩選結果的深度分析和報告功能，包括：
- 篩選效果分析
- 品質評估指標  
- 詳細統計報告
- 錯誤分析
- 成本分析
- 匯出功能

用於優化篩選策略和評估系統效能。
"""

import sqlite3
from utils.db import connect_db
import json
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import logging

logger = logging.getLogger(__name__)

class Stage1Analytics:
    """階段1篩選結果分析器"""
    
    def __init__(self, db_path: str = "data/index.db"):
        """
        初始化分析器
        
        Args:
            db_path: 資料庫路徑
        """
        self.db_path = db_path
        
        if not self.db_path:
            raise ValueError("資料庫路徑不能為空")
    
    def get_filter_summary(self) -> Dict:
        """
        獲取篩選摘要統計
        
        Returns:
            Dict: 包含基本統計和分佈資訊
        """
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                # 基本統計
                cursor = conn.execute("""
                    SELECT 
                        COUNT(*) as total_articles,
                        SUM(CASE WHEN stage1_processed = 1 THEN 1 ELSE 0 END) as processed,
                        SUM(CASE WHEN stage1_processed = 0 OR stage1_processed IS NULL THEN 1 ELSE 0 END) as pending
                    FROM articles_index
                """)
                basic = cursor.fetchone()
                
                # 結果分佈
                cursor = conn.execute("""
                    SELECT stage1_result, COUNT(*) as count
                    FROM articles_index 
                    WHERE stage1_processed = 1 AND stage1_result IS NOT NULL
                    GROUP BY stage1_result
                """)
                results_dist = {row['stage1_result']: row['count'] for row in cursor.fetchall()}
                
                # 信心度分佈
                cursor = conn.execute("""
                    SELECT stage1_confidence, COUNT(*) as count
                    FROM articles_index 
                    WHERE stage1_processed = 1 AND stage1_confidence IS NOT NULL
                    GROUP BY stage1_confidence
                """)
                confidence_dist = {row['stage1_confidence']: row['count'] for row in cursor.fetchall()}
                
                # 計算比率
                processed = basic['processed']
                relevant_count = results_dist.get('relevant', 0)
                
                return {
                    'total_articles': basic['total_articles'],
                    'processed_articles': processed,
                    'pending_articles': basic['pending'],
                    'processing_rate': processed / max(basic['total_articles'], 1),
                    'results_distribution': results_dist,
                    'confidence_distribution': confidence_dist,
                    'relevant_count': relevant_count,
                    'relevant_rate': relevant_count / max(processed, 1),
                    'filter_efficiency': relevant_count / max(processed, 1)  # 篩選效率
                }
                
        except Exception as e:
            logger.error(f"獲取篩選摘要失敗: {e}")
            return self._get_empty_summary()
    
    def get_source_analysis(self) -> Dict:
        """
        按 RSS 源分析篩選效果
        
        Returns:
            Dict: 按源分組的統計資料
        """
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                cursor = conn.execute("""
                    SELECT 
                        s.title as source_title,
                        s.xml_url as source_url,
                        COUNT(*) as total_articles,
                        SUM(CASE WHEN a.stage1_processed = 1 THEN 1 ELSE 0 END) as processed,
                        SUM(CASE WHEN a.stage1_result = 'relevant' THEN 1 ELSE 0 END) as relevant,
                        SUM(CASE WHEN a.stage1_result = 'irrelevant' THEN 1 ELSE 0 END) as irrelevant,
                        SUM(CASE WHEN a.stage1_result = 'uncertain' THEN 1 ELSE 0 END) as uncertain,
                        SUM(CASE WHEN a.stage1_result = 'error' THEN 1 ELSE 0 END) as errors
                    FROM articles_index a
                    LEFT JOIN sources s ON a.source_id = s.id
                    GROUP BY a.source_id
                    HAVING processed > 0
                    ORDER BY relevant DESC, processed DESC
                """)
                
                source_analysis = []
                for row in cursor:
                    processed = row['processed']
                    source_data = {
                        'source_title': row['source_title'] or 'Unknown',
                        'source_url': row['source_url'] or '',
                        'total_articles': row['total_articles'],
                        'processed_articles': processed,
                        'relevant_articles': row['relevant'],
                        'irrelevant_articles': row['irrelevant'],
                        'uncertain_articles': row['uncertain'],
                        'error_articles': row['errors'],
                        'relevant_rate': row['relevant'] / max(processed, 1),
                        'error_rate': row['errors'] / max(processed, 1)
                    }
                    source_analysis.append(source_data)
                
                return {
                    'total_sources': len(source_analysis),
                    'sources': source_analysis,
                    'top_relevant_sources': sorted(source_analysis, key=lambda x: x['relevant_rate'], reverse=True)[:10],
                    'high_error_sources': [s for s in source_analysis if s['error_rate'] > 0.1]
                }
                
        except Exception as e:
            logger.error(f"RSS 源分析失敗: {e}")
            return {'total_sources': 0, 'sources': [], 'top_relevant_sources': [], 'high_error_sources': []}
    
    def get_temporal_analysis(self, days: int = 30) -> Dict:
        """
        時間分析 - 最近N天的篩選趨勢
        
        Args:
            days: 分析天數
            
        Returns:
            Dict: 時間趨勢資料
        """
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                # 按日期分組統計
                cursor = conn.execute("""
                    SELECT 
                        DATE(stage1_processed_at) as process_date,
                        COUNT(*) as processed_count,
                        SUM(CASE WHEN stage1_result = 'relevant' THEN 1 ELSE 0 END) as relevant_count,
                        SUM(CASE WHEN stage1_result = 'error' THEN 1 ELSE 0 END) as error_count
                    FROM articles_index 
                    WHERE stage1_processed_at >= datetime('now', '-{} days')
                    AND stage1_processed = 1
                    GROUP BY DATE(stage1_processed_at)
                    ORDER BY process_date DESC
                """.format(days))
                
                daily_stats = []
                total_processed = 0
                total_relevant = 0
                
                for row in cursor:
                    day_data = {
                        'date': row['process_date'],
                        'processed_count': row['processed_count'],
                        'relevant_count': row['relevant_count'],
                        'error_count': row['error_count'],
                        'relevant_rate': row['relevant_count'] / max(row['processed_count'], 1)
                    }
                    daily_stats.append(day_data)
                    total_processed += row['processed_count']
                    total_relevant += row['relevant_count']
                
                return {
                    'analysis_period_days': days,
                    'daily_stats': daily_stats,
                    'total_processed': total_processed,
                    'total_relevant': total_relevant,
                    'average_daily_processed': total_processed / max(len(daily_stats), 1),
                    'average_relevant_rate': total_relevant / max(total_processed, 1)
                }
                
        except Exception as e:
            logger.error(f"時間分析失敗: {e}")
            return {'analysis_period_days': days, 'daily_stats': [], 'total_processed': 0, 'total_relevant': 0}
    
    def get_quality_metrics(self) -> Dict:
        """
        獲取品質評估指標
        
        Returns:
            Dict: 品質指標集合
        """
        summary = self.get_filter_summary()
        
        # 基本品質指標
        total_processed = summary['processed_articles']
        relevant_count = summary['relevant_count']
        error_count = summary['results_distribution'].get('error', 0)
        
        # 信心度分析
        confidence_dist = summary['confidence_distribution']
        high_confidence = confidence_dist.get('high', 0)
        
        quality_metrics = {
            # 效率指標
            'filter_efficiency': relevant_count / max(total_processed, 1),  # 篩選效率
            'processing_success_rate': (total_processed - error_count) / max(total_processed, 1),  # 處理成功率
            'high_confidence_rate': high_confidence / max(total_processed, 1),  # 高信心度比率
            
            # 穩定性指標
            'error_rate': error_count / max(total_processed, 1),  # 錯誤率
            'uncertain_rate': summary['results_distribution'].get('uncertain', 0) / max(total_processed, 1),
            
            # 目標達成指標 (假設目標篩選率 10-20%)
            'target_filter_rate_min': 0.10,
            'target_filter_rate_max': 0.20,
            'meets_target_range': 0.10 <= (relevant_count / max(total_processed, 1)) <= 0.20,
            
            # 品質等級評估
            'overall_quality_score': self._calculate_quality_score(summary)
        }
        
        return quality_metrics
    
    def _calculate_quality_score(self, summary: Dict) -> float:
        """
        計算總體品質分數 (0-100)
        
        考慮因素：
        - 篩選效率 (30%)
        - 處理成功率 (25%) 
        - 高信心度比率 (25%)
        - 目標範圍符合度 (20%)
        """
        total_processed = summary['processed_articles']
        if total_processed == 0:
            return 0.0
        
        # 篩選效率分數
        filter_rate = summary['relevant_count'] / total_processed
        efficiency_score = min(filter_rate / 0.15 * 100, 100)  # 15% 為滿分
        
        # 處理成功率分數
        error_count = summary['results_distribution'].get('error', 0)
        success_rate = (total_processed - error_count) / total_processed
        success_score = success_rate * 100
        
        # 高信心度分數
        high_conf = summary['confidence_distribution'].get('high', 0)
        confidence_score = (high_conf / total_processed) * 100
        
        # 目標範圍分數
        target_score = 100 if 0.10 <= filter_rate <= 0.20 else max(0, 100 - abs(filter_rate - 0.15) * 500)
        
        # 加權總分
        total_score = (
            efficiency_score * 0.30 +
            success_score * 0.25 +
            confidence_score * 0.25 +
            target_score * 0.20
        )
        
        return min(total_score, 100.0)
    
    def export_filter_report(self, output_path: str) -> bool:
        """
        匯出完整篩選報告
        
        Args:
            output_path: 輸出檔案路徑
            
        Returns:
            bool: 匯出是否成功
        """
        try:
            # 收集所有分析資料
            report = {
                'report_generated_at': datetime.now().isoformat(),
                'summary': self.get_filter_summary(),
                'quality_metrics': self.get_quality_metrics(),
                'source_analysis': self.get_source_analysis(),
                'temporal_analysis': self.get_temporal_analysis(30),
                'detailed_results': self._get_detailed_results()
            }
            
            # 匯出 JSON 報告
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2, default=str)
            
            logger.info(f"篩選報告已匯出至: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"匯出篩選報告失敗: {e}")
            return False
    
    def _get_detailed_results(self, limit: int = 100) -> Dict:
        """獲取詳細結果樣本用於分析"""
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                # 按類別獲取樣本
                samples = {}
                for result_type in ['relevant', 'irrelevant', 'uncertain', 'error']:
                    cursor = conn.execute("""
                        SELECT id, title, url, stage1_result, stage1_confidence, 
                               published, stage1_processed_at
                        FROM articles_index 
                        WHERE stage1_result = ?
                        ORDER BY stage1_processed_at DESC
                        LIMIT ?
                    """, (result_type, limit // 4))
                    
                    samples[result_type] = [dict(row) for row in cursor.fetchall()]
                
                return samples
                
        except Exception as e:
            logger.error(f"獲取詳細結果失敗: {e}")
            return {}
    
    def _get_empty_summary(self) -> Dict:
        """返回空的摘要統計"""
        return {
            'total_articles': 0,
            'processed_articles': 0,
            'pending_articles': 0,
            'processing_rate': 0.0,
            'results_distribution': {},
            'confidence_distribution': {},
            'relevant_count': 0,
            'relevant_rate': 0.0,
            'filter_efficiency': 0.0
        }


def main():
    """測試 Stage1Analytics"""
    import logging
    logging.basicConfig(level=logging.INFO)
    
    print("🧪 測試 Stage1Analytics")
    print("=" * 60)
    
    try:
        analytics = Stage1Analytics("data/index.db")
        
        # 測試篩選摘要
        print("\\n1️⃣ 測試篩選摘要")
        summary = analytics.get_filter_summary()
        print(f"   總文章: {summary['total_articles']}")
        print(f"   已處理: {summary['processed_articles']}")
        print(f"   相關文章: {summary['relevant_count']} ({summary['relevant_rate']:.1%})")
        print(f"   結果分佈: {summary['results_distribution']}")
        
        # 測試品質指標
        print("\\n2️⃣ 測試品質指標")
        quality = analytics.get_quality_metrics()
        print(f"   篩選效率: {quality['filter_efficiency']:.1%}")
        print(f"   處理成功率: {quality['processing_success_rate']:.1%}")
        print(f"   錯誤率: {quality['error_rate']:.1%}")
        print(f"   品質分數: {quality['overall_quality_score']:.1f}/100")
        print(f"   符合目標範圍: {quality['meets_target_range']}")
        
        # 測試源分析
        print("\\n3️⃣ 測試源分析")
        source_analysis = analytics.get_source_analysis()
        print(f"   分析源數量: {source_analysis['total_sources']}")
        print(f"   高錯誤率源: {len(source_analysis['high_error_sources'])}")
        
        if source_analysis['top_relevant_sources']:
            top_source = source_analysis['top_relevant_sources'][0]
            print(f"   最佳源: {top_source['source_title'][:30]}... ({top_source['relevant_rate']:.1%})")
        
        # 測試時間分析
        print("\\n4️⃣ 測試時間分析")
        temporal = analytics.get_temporal_analysis(7)
        print(f"   分析天數: {len(temporal['daily_stats'])} 天")
        print(f"   總處理: {temporal['total_processed']} 篇")
        print(f"   平均相關率: {temporal['average_relevant_rate']:.1%}")
        
        # 測試報告匯出
        print("\\n5️⃣ 測試報告匯出")
        output_path = "temp/stage1_test_report.json"
        success = analytics.export_filter_report(output_path)
        print(f"   報告匯出: {'成功' if success else '失敗'}")
        if success:
            print(f"   報告路徑: {output_path}")
        
        print("\\n✅ Stage1Analytics 測試完成")
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
