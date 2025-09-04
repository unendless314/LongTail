# 階段1篩選模組

## 模組職責
基於文章標題、摘要、發布資訊進行語意分析，快速篩選出與「新加密貨幣項目發布」相關的文章。

## 核心功能

### 1. 標題級篩選器

```python
import json
from typing import Dict, List, Optional
from datetime import datetime

class Stage1Filter:
    def __init__(self, llm_client, db_path: str):
        self.llm_client = llm_client
        self.db_path = db_path
    
    def filter_articles(self, articles_batch: List[Dict]) -> List[Dict]:
        """批次處理文章篩選"""
        results = []
        
        for article in articles_batch:
            try:
                # 建構篩選提示
                prompt = self._build_filter_prompt(article)
                
                # LLM 分析
                response = self.llm_client.complete(prompt)
                result = self._parse_response(response)
                
                # 記錄結果
                filter_result = {
                    'article_id': article['id'],
                    'stage1_result': result['result'],
                    'stage1_confidence': result['confidence'],
                    'reasoning': result.get('reasoning', ''),
                    'processed_at': datetime.now()
                }
                
                results.append(filter_result)
                
            except Exception as e:
                # 處理單篇文章錯誤
                error_result = {
                    'article_id': article['id'],
                    'stage1_result': 'error',
                    'stage1_confidence': 'unknown',
                    'reasoning': f'處理錯誤: {str(e)}',
                    'processed_at': datetime.now()
                }
                results.append(error_result)
                print(f"處理文章 {article['id']} 時發生錯誤: {e}")
        
        return results
    
    def _build_filter_prompt(self, article: Dict) -> str:
        """建構篩選提示詞"""
        
        # 提取網站域名
        import urllib.parse
        parsed_url = urllib.parse.urlparse(article['url'])
        site_domain = parsed_url.netloc
        
        # 格式化發布時間
        published_str = "未知"
        if article.get('published'):
            published_str = article['published'].strftime('%Y-%m-%d')
        
        prompt = f"""你是一個專業的 Web3 內容分析師。請分析以下文章是否描述新加密貨幣項目的發布或啟動。

文章資訊：
- 標題：{article['title']}
- 網站：{site_domain}
- 發布時間：{published_str}
- 摘要：{article.get('lead', '')[:200]}

判斷標準：
- relevant: 明確描述新項目/代幣發布、IDO/ICO 公告、項目啟動等
- irrelevant: 技術討論、市場分析、教育內容、舊項目更新等
- uncertain: 可能相關但資訊不足以確定

請以 JSON 格式回應：
{{
  "result": "relevant|irrelevant|uncertain",
  "confidence": "high|medium|low|unknown",
  "reasoning": "簡短說明判斷理由（中文，50字以內）"
}}"""

        return prompt
    
    def _parse_response(self, response: str) -> Dict:
        """解析 LLM 回應"""
        try:
            # 清理回應文字（移除可能的 markdown 標記）
            cleaned_response = response.strip()
            if cleaned_response.startswith('```json'):
                cleaned_response = cleaned_response[7:]
            if cleaned_response.endswith('```'):
                cleaned_response = cleaned_response[:-3]
            cleaned_response = cleaned_response.strip()
            
            result = json.loads(cleaned_response)
            
            # 驗證必要欄位
            if 'result' not in result or 'confidence' not in result:
                raise ValueError("回應缺少必要欄位")
            
            # 驗證值的有效性
            valid_results = ['relevant', 'irrelevant', 'uncertain']
            valid_confidences = ['high', 'medium', 'low', 'unknown']
            
            if result['result'] not in valid_results:
                result['result'] = 'uncertain'
            
            if result['confidence'] not in valid_confidences:
                result['confidence'] = 'unknown'
            
            return result
            
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            print(f"解析 LLM 回應失敗: {e}")
            return {
                'result': 'uncertain',
                'confidence': 'unknown',
                'reasoning': f'解析錯誤: {str(e)}'
            }
```

### 2. 批次處理管理

```python
import sqlite3
from typing import Generator, List

class Stage1BatchProcessor:
    def __init__(self, db_path: str, filter: Stage1Filter, batch_size: int = 50):
        self.db_path = db_path
        self.filter = filter
        self.batch_size = batch_size
    
    def get_pending_articles_count(self) -> int:
        """獲取待處理文章數量"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT COUNT(*) FROM articles_index 
                WHERE stage1_processed = FALSE
            """)
            return cursor.fetchone()[0]
    
    def get_pending_batches(self) -> Generator[List[Dict], None, None]:
        """生成待處理文章批次"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            offset = 0
            while True:
                cursor = conn.execute("""
                    SELECT id, title, url, lead, published, source_id
                    FROM articles_index 
                    WHERE stage1_processed = FALSE 
                    ORDER BY published DESC
                    LIMIT ? OFFSET ?
                """, (self.batch_size, offset))
                
                articles = [dict(row) for row in cursor.fetchall()]
                
                if not articles:
                    break
                
                yield articles
                offset += self.batch_size
    
    def process_batch(self, batch_id: Optional[int] = None) -> Dict:
        """處理單一批次"""
        # 記錄批次開始
        if batch_id is None:
            batch_id = self._create_batch_record()
        
        # 獲取下一批次文章
        try:
            articles_batch = next(self.get_pending_batches())
        except StopIteration:
            return {
                'status': 'no_pending_articles',
                'message': '沒有待處理的文章'
            }
        
        # 執行篩選
        start_time = datetime.now()
        filter_results = self.filter.filter_articles(articles_batch)
        end_time = datetime.now()
        
        # 更新資料庫
        success_count = self._update_database(filter_results)
        
        # 更新批次記錄
        self._complete_batch_record(
            batch_id, 
            len(articles_batch), 
            success_count,
            len(articles_batch) - success_count
        )
        
        processing_time = (end_time - start_time).total_seconds()
        
        return {
            'status': 'completed',
            'batch_id': batch_id,
            'articles_processed': len(articles_batch),
            'success_count': success_count,
            'error_count': len(articles_batch) - success_count,
            'processing_time_seconds': processing_time,
            'avg_time_per_article': processing_time / len(articles_batch) if articles_batch else 0
        }
    
    def _create_batch_record(self) -> int:
        """建立批次處理記錄"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO processing_batches 
                (stage, batch_size) 
                VALUES (1, ?)
            """, (self.batch_size,))
            return cursor.lastrowid
    
    def _update_database(self, filter_results: List[Dict]) -> int:
        """批次更新資料庫"""
        success_count = 0
        
        with sqlite3.connect(self.db_path) as conn:
            for result in filter_results:
                if result['stage1_result'] != 'error':
                    try:
                        conn.execute("""
                            UPDATE articles_index 
                            SET stage1_processed = TRUE,
                                stage1_result = ?,
                                stage1_confidence = ?,
                                stage1_processed_at = CURRENT_TIMESTAMP
                            WHERE id = ?
                        """, (
                            result['stage1_result'],
                            result['stage1_confidence'],
                            result['article_id']
                        ))
                        success_count += 1
                    except sqlite3.Error as e:
                        print(f"更新文章 {result['article_id']} 失敗: {e}")
        
        return success_count
    
    def _complete_batch_record(self, batch_id: int, processed: int, success: int, errors: int):
        """完成批次處理記錄"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE processing_batches 
                SET completed_at = CURRENT_TIMESTAMP,
                    articles_processed = ?,
                    success_count = ?,
                    error_count = ?
                WHERE id = ?
            """, (processed, success, errors, batch_id))
```

### 3. 篩選結果分析

```python
class Stage1Analytics:
    def __init__(self, db_path: str):
        self.db_path = db_path
    
    def get_filter_stats(self) -> Dict:
        """獲取篩選統計"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # 總體統計
            cursor = conn.execute("""
                SELECT 
                    COUNT(*) as total_processed,
                    COUNT(CASE WHEN stage1_result = 'relevant' THEN 1 END) as relevant_count,
                    COUNT(CASE WHEN stage1_result = 'irrelevant' THEN 1 END) as irrelevant_count,
                    COUNT(CASE WHEN stage1_result = 'uncertain' THEN 1 END) as uncertain_count
                FROM articles_index 
                WHERE stage1_processed = TRUE
            """)
            
            stats = dict(cursor.fetchone())
            
            # 信心度分佈
            cursor = conn.execute("""
                SELECT stage1_confidence, COUNT(*) as count
                FROM articles_index 
                WHERE stage1_processed = TRUE
                GROUP BY stage1_confidence
            """)
            
            confidence_dist = {row['stage1_confidence']: row['count'] 
                             for row in cursor.fetchall()}
            
            # 計算百分比
            if stats['total_processed'] > 0:
                stats['relevant_rate'] = stats['relevant_count'] / stats['total_processed']
                stats['uncertain_rate'] = stats['uncertain_count'] / stats['total_processed']
            else:
                stats['relevant_rate'] = 0
                stats['uncertain_rate'] = 0
            
            stats['confidence_distribution'] = confidence_dist
            
            return stats
    
    def get_top_relevant_articles(self, limit: int = 20) -> List[Dict]:
        """獲取最相關的文章列表"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            cursor = conn.execute("""
                SELECT id, title, url, published, stage1_confidence
                FROM articles_index 
                WHERE stage1_result = 'relevant'
                ORDER BY 
                    CASE stage1_confidence 
                        WHEN 'high' THEN 1
                        WHEN 'medium' THEN 2
                        WHEN 'low' THEN 3
                        ELSE 4
                    END,
                    published DESC
                LIMIT ?
            """, (limit,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def export_filter_report(self, output_path: str):
        """匯出篩選報告"""
        stats = self.get_filter_stats()
        top_articles = self.get_top_relevant_articles(50)
        
        report = {
            'generated_at': datetime.now().isoformat(),
            'summary': stats,
            'top_relevant_articles': top_articles,
            'recommendations': self._generate_recommendations(stats)
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2, default=str)
    
    def _generate_recommendations(self, stats: Dict) -> List[str]:
        """基於統計生成建議"""
        recommendations = []
        
        if stats['relevant_rate'] < 0.05:
            recommendations.append("篩選出的相關文章比例較低，可能需要調整篩選標準")
        
        if stats['uncertain_rate'] > 0.3:
            recommendations.append("不確定的文章比例較高，建議優化提示詞以提升判斷準確性")
        
        confidence_high_rate = stats['confidence_distribution'].get('high', 0) / stats['total_processed']
        if confidence_high_rate < 0.4:
            recommendations.append("高信心度判斷比例較低，可能需要提供更多上下文資訊")
        
        return recommendations
```

## 使用範例

### 單批次處理
```python
# 1. 初始化組件
llm_client = OpenAIClient(api_key="your_api_key")
filter = Stage1Filter(llm_client, "data/index.db")
processor = Stage1BatchProcessor("data/index.db", filter)

# 2. 檢查待處理文章
pending_count = processor.get_pending_articles_count()
print(f"待處理文章: {pending_count} 篇")

# 3. 處理一個批次
result = processor.process_batch()
print(f"批次處理結果: {result}")
```

### 完整篩選流程
```python
def run_stage1_filtering():
    """執行完整的階段1篩選"""
    processor = Stage1BatchProcessor("data/index.db", filter)
    analytics = Stage1Analytics("data/index.db")
    
    total_pending = processor.get_pending_articles_count()
    processed_batches = 0
    
    print(f"開始階段1篩選，共 {total_pending} 篇文章待處理")
    
    while True:
        # 處理批次
        result = processor.process_batch()
        
        if result['status'] == 'no_pending_articles':
            break
        
        processed_batches += 1
        print(f"批次 {processed_batches} 完成: {result['articles_processed']} 篇文章")
        
        # 等待用戶確認繼續
        user_input = input("是否繼續下一批次？(y/n): ")
        if user_input.lower() != 'y':
            break
    
    # 生成最終報告
    analytics.export_filter_report("temp/stage1_report.json")
    final_stats = analytics.get_filter_stats()
    
    print(f"\n階段1篩選完成!")
    print(f"總處理: {final_stats['total_processed']} 篇")
    print(f"相關文章: {final_stats['relevant_count']} 篇 ({final_stats['relevant_rate']:.1%})")
    print(f"報告已儲存: temp/stage1_report.json")
```

## 配置選項

```python
# stage1_config.py
STAGE1_CONFIG = {
    # 批次處理
    'BATCH_SIZE': 50,
    'MAX_CONCURRENT_REQUESTS': 3,
    
    # LLM 設定
    'MODEL': "gpt-4",
    'TEMPERATURE': 0.1,
    'MAX_TOKENS': 200,
    'REQUEST_TIMEOUT': 30,
    
    # 篩選閾值
    'RELEVANT_THRESHOLD': 0.7,
    'UNCERTAIN_THRESHOLD': 0.3,
    
    # 錯誤處理
    'MAX_RETRIES': 3,
    'RETRY_DELAY': 5,
    'SKIP_ERROR_ARTICLES': True
}
```

---
**相關模組：**
- [02-STORAGE.md](02-STORAGE.md) (讀取文章索引)
- [04-STAGE2_ANALYSIS.md](04-STAGE2_ANALYSIS.md) (處理篩選出的文章)
- [05-BATCH_PROCESSOR.md](05-BATCH_PROCESSOR.md) (統一批次管理)