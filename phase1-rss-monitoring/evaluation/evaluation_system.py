#!/usr/bin/env python3
"""
RSS 監控系統 - 評估指標系統
實現精準度、召回率等指標的自動化評估框架
"""

import sqlite3
import json
import os
import sys
import logging
from typing import Dict, List, Tuple, Any, Optional
from datetime import datetime

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
import config

logger = logging.getLogger(__name__)

class ProjectEvaluationMetrics:
    """項目檢測評估指標類"""
    
    def __init__(self):
        self.db_path = config.DB_PATH
        self.baseline_data_path = "evaluation_data/baseline_dataset.json"
        self.metrics_history_path = "evaluation_data/metrics_history.json"
        
        # 確保評估數據目錄存在
        os.makedirs("evaluation_data", exist_ok=True)
        
    def create_baseline_dataset(self) -> Dict[str, Any]:
        """創建基準數據集"""
        logger.info("🎯 創建基準數據集...")
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 獲取當前檢測結果
        cursor.execute('''
            SELECT 
                pp.id,
                pp.article_id,
                pp.project_name,
                pp.keywords_matched,
                pp.confidence,
                a.title as article_title,
                a.url as article_url,
                a.content,
                s.title as source_title
            FROM potential_projects pp
            JOIN articles a ON pp.article_id = a.id
            JOIN sources s ON a.source_id = s.id
            ORDER BY pp.detected_at DESC
        ''')
        
        results = cursor.fetchall()
        
        baseline_dataset = {
            "created_at": datetime.now().isoformat(),
            "total_detections": len(results),
            "confidence_distribution": {},
            "sample_data": [],
            "manual_labels": {}  # 用於存儲人工標注
        }
        
        # 統計信心度分佈
        confidence_counts = {"high": 0, "medium": 0, "low": 0}
        
        for row in results:
            detection_id, article_id, project_name, keywords, confidence, title, url, content, source = row
            
            confidence_counts[confidence] += 1
            
            # 選擇代表性樣本（每種信心度各取10個）
            if len([s for s in baseline_dataset["sample_data"] if s["confidence"] == confidence]) < 10:
                baseline_dataset["sample_data"].append({
                    "detection_id": detection_id,
                    "article_id": article_id,
                    "project_name": project_name,
                    "keywords_matched": keywords,
                    "confidence": confidence,
                    "article_title": title,
                    "article_url": url,
                    "source_title": source,
                    "content_preview": content[:200] if content else "",
                    "manual_label": None,  # 待人工標注
                    "label_notes": ""
                })
        
        baseline_dataset["confidence_distribution"] = confidence_counts
        
        # 保存基準數據集
        with open(self.baseline_data_path, 'w', encoding='utf-8') as f:
            json.dump(baseline_dataset, f, ensure_ascii=False, indent=2)
        
        conn.close()
        
        logger.info(f"✅ 基準數據集已創建: {len(results)} 個檢測結果")
        logger.info(f"📊 信心度分佈: {confidence_counts}")
        
        return baseline_dataset
    
    def calculate_precision_recall(self, labeled_data: List[Dict]) -> Dict[str, float]:
        """計算精準度和召回率"""
        if not labeled_data:
            return {"precision": 0.0, "recall": 0.0, "f1_score": 0.0}
        
        # 統計各類別
        true_positives = len([d for d in labeled_data if d["manual_label"] == "positive" and d["predicted_label"] == "positive"])
        false_positives = len([d for d in labeled_data if d["manual_label"] == "negative" and d["predicted_label"] == "positive"])
        false_negatives = len([d for d in labeled_data if d["manual_label"] == "positive" and d["predicted_label"] == "negative"])
        
        # 計算指標
        precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0.0
        recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0.0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        
        return {
            "precision": precision,
            "recall": recall,
            "f1_score": f1_score,
            "true_positives": true_positives,
            "false_positives": false_positives,
            "false_negatives": false_negatives
        }
    
    def evaluate_confidence_levels(self) -> Dict[str, Any]:
        """評估不同信心度級別的表現"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 按信心度統計檢測結果
        cursor.execute('''
            SELECT 
                confidence,
                COUNT(*) as count,
                COUNT(DISTINCT project_name) as unique_projects
            FROM potential_projects 
            GROUP BY confidence
            ORDER BY 
                CASE confidence 
                    WHEN 'high' THEN 1 
                    WHEN 'medium' THEN 2 
                    WHEN 'low' THEN 3 
                END
        ''')
        
        confidence_stats = {}
        total_detections = 0
        
        for confidence, count, unique_projects in cursor.fetchall():
            total_detections += count
            confidence_stats[confidence] = {
                "detections": count,
                "unique_projects": unique_projects,
                "percentage": 0  # 稍後計算
            }
        
        # 計算百分比
        for confidence in confidence_stats:
            confidence_stats[confidence]["percentage"] = (
                confidence_stats[confidence]["detections"] / total_detections * 100 
                if total_detections > 0 else 0
            )
        
        conn.close()
        return confidence_stats
    
    def evaluate_keyword_effectiveness(self) -> Dict[str, Any]:
        """評估關鍵字的有效性"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 獲取所有關鍵字匹配記錄
        cursor.execute('''
            SELECT keywords_matched, confidence, COUNT(*) as count
            FROM potential_projects 
            GROUP BY keywords_matched, confidence
            ORDER BY count DESC
        ''')
        
        keyword_stats = {}
        
        for keywords, confidence, count in cursor.fetchall():
            keyword_list = [k.strip() for k in keywords.split(',')]
            
            for keyword in keyword_list:
                if keyword not in keyword_stats:
                    keyword_stats[keyword] = {
                        "total_matches": 0,
                        "high_confidence": 0,
                        "medium_confidence": 0,
                        "low_confidence": 0
                    }
                
                keyword_stats[keyword]["total_matches"] += count
                keyword_stats[keyword][f"{confidence}_confidence"] += count
        
        # 計算關鍵字效率 (高信心度匹配比例)
        for keyword in keyword_stats:
            total = keyword_stats[keyword]["total_matches"]
            high = keyword_stats[keyword]["high_confidence"]
            keyword_stats[keyword]["effectiveness_ratio"] = high / total if total > 0 else 0
        
        # 按效率排序
        sorted_keywords = sorted(
            keyword_stats.items(), 
            key=lambda x: (x[1]["effectiveness_ratio"], x[1]["total_matches"]), 
            reverse=True
        )
        
        conn.close()
        return dict(sorted_keywords[:20])  # 返回前20個最有效的關鍵字
    
    def generate_evaluation_report(self) -> Dict[str, Any]:
        """生成完整的評估報告"""
        logger.info("📊 生成評估報告...")
        
        report = {
            "generated_at": datetime.now().isoformat(),
            "database_stats": self._get_database_stats(),
            "confidence_evaluation": self.evaluate_confidence_levels(),
            "keyword_effectiveness": self.evaluate_keyword_effectiveness(),
            "detection_rate": self._calculate_detection_rate(),
            "recommendations": self._generate_recommendations()
        }
        
        return report
    
    def _get_database_stats(self) -> Dict[str, int]:
        """獲取數據庫統計信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM sources")
        total_sources = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM articles")
        total_articles = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM potential_projects")
        total_projects = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(DISTINCT project_name) FROM potential_projects WHERE project_name IS NOT NULL")
        unique_project_names = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            "total_sources": total_sources,
            "total_articles": total_articles,
            "total_project_detections": total_projects,
            "unique_project_names": unique_project_names
        }
    
    def _calculate_detection_rate(self) -> float:
        """計算檢測率（潛在項目數 / 文章數）"""
        stats = self._get_database_stats()
        return stats["total_project_detections"] / stats["total_articles"] if stats["total_articles"] > 0 else 0.0
    
    def _generate_recommendations(self) -> List[str]:
        """基於評估結果生成改進建議"""
        recommendations = []
        
        # 獲取統計數據
        confidence_stats = self.evaluate_confidence_levels()
        detection_rate = self._calculate_detection_rate()
        
        # 基於檢測率給出建議
        if detection_rate > 1.5:
            recommendations.append("檢測率較高，考慮提升關鍵字精準度以減少誤報")
        elif detection_rate < 0.8:
            recommendations.append("檢測率較低，考慮擴展關鍵字列表以提升召回率")
        
        # 基於信心度分佈給出建議
        if "high" in confidence_stats:
            high_percentage = confidence_stats["high"]["percentage"]
            if high_percentage < 30:
                recommendations.append("高信心度檢測比例偏低，建議優化關鍵字權重")
            elif high_percentage > 70:
                recommendations.append("高信心度檢測比例很好，可以考慮提升檢測閾值")
        
        return recommendations
    
    def save_metrics_history(self, metrics: Dict[str, Any]) -> None:
        """保存指標歷史記錄"""
        history = []
        
        if os.path.exists(self.metrics_history_path):
            with open(self.metrics_history_path, 'r', encoding='utf-8') as f:
                history = json.load(f)
        
        history.append(metrics)
        
        with open(self.metrics_history_path, 'w', encoding='utf-8') as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
        
        logger.info("📈 評估指標已保存到歷史記錄")

def create_manual_labeling_tool():
    """創建人工標注工具"""
    evaluator = ProjectEvaluationMetrics()
    
    if not os.path.exists(evaluator.baseline_data_path):
        evaluator.create_baseline_dataset()
    
    with open(evaluator.baseline_data_path, 'r', encoding='utf-8') as f:
        baseline = json.load(f)
    
    print("🏷️  人工標注工具")
    print("=" * 50)
    print("請對以下檢測結果進行標注：")
    print("輸入 'p' 表示正例（真實項目），'n' 表示負例（非項目），'s' 跳過，'q' 退出")
    print()
    
    labeled_count = 0
    
    for i, sample in enumerate(baseline["sample_data"]):
        if sample["manual_label"] is not None:
            continue  # 跳過已標注的
        
        print(f"📄 樣本 {i+1}/{len(baseline['sample_data'])}")
        print(f"信心度: {sample['confidence']}")
        print(f"項目名: {sample['project_name']}")
        print(f"匹配關鍵字: {sample['keywords_matched']}")
        print(f"文章標題: {sample['article_title']}")
        print(f"內容預覽: {sample['content_preview']}...")
        print(f"來源: {sample['source_title']}")
        print()
        
        while True:
            label = input("標注 (p/n/s/q): ").lower().strip()
            
            if label == 'q':
                break
            elif label == 's':
                break
            elif label in ['p', 'n']:
                sample["manual_label"] = "positive" if label == 'p' else "negative"
                sample["predicted_label"] = "positive"  # 系統檢測結果都是positive
                
                notes = input("備注 (可選): ").strip()
                if notes:
                    sample["label_notes"] = notes
                
                labeled_count += 1
                print(f"✅ 已標注: {'正例' if label == 'p' else '負例'}")
                break
            else:
                print("無效輸入，請輸入 p/n/s/q")
        
        print("-" * 50)
        
        if label == 'q':
            break
    
    # 保存標注結果
    with open(evaluator.baseline_data_path, 'w', encoding='utf-8') as f:
        json.dump(baseline, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 標注完成！共標注 {labeled_count} 個樣本")
    
    return baseline

def main():
    """主函數 - 運行評估系統"""
    evaluator = ProjectEvaluationMetrics()
    
    # 創建基準數據集
    baseline = evaluator.create_baseline_dataset()
    
    # 生成評估報告
    report = evaluator.generate_evaluation_report()
    
    # 保存評估報告
    report_path = f"evaluation_data/evaluation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    # 打印報告摘要
    print("\n📊 RSS 監控系統評估報告")
    print("=" * 50)
    
    stats = report["database_stats"]
    print(f"📈 數據庫統計:")
    print(f"  RSS 源: {stats['total_sources']}")
    print(f"  文章總數: {stats['total_articles']}")
    print(f"  項目檢測: {stats['total_project_detections']}")
    print(f"  唯一項目名: {stats['unique_project_names']}")
    print(f"  檢測率: {report['detection_rate']:.2f}")
    
    print(f"\n🎯 信心度分佈:")
    for confidence, data in report["confidence_evaluation"].items():
        print(f"  {confidence}: {data['detections']} 個 ({data['percentage']:.1f}%)")
    
    print(f"\n🔑 前5個最有效關鍵字:")
    for i, (keyword, data) in enumerate(list(report["keyword_effectiveness"].items())[:5]):
        print(f"  {i+1}. '{keyword}': {data['total_matches']} 次匹配, 效率 {data['effectiveness_ratio']:.2f}")
    
    print(f"\n💡 改進建議:")
    for rec in report["recommendations"]:
        print(f"  • {rec}")
    
    print(f"\n📄 詳細報告已保存: {report_path}")
    
    # 保存到歷史記錄
    evaluator.save_metrics_history(report)

if __name__ == "__main__":
    main()