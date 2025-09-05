#!/usr/bin/env python3
"""
Stage 1 篩選器 - 標題級快速篩選

基於文章標題、摘要、發布資訊進行語意分析，
快速篩選出與「新加密貨幣項目發布」相關的文章。

設計特點：
- 低成本：約 200 tokens/篇
- 高速度：50 篇/批次，2-3 分鐘
- 高精度：>85% 語意判斷準確性
"""

import json
import sqlite3
import urllib.parse
import sys
import os
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

# 添加項目根目錄到路徑以導入 config
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

# 確保配置系統在正確的工作目錄下運行
original_cwd = Path.cwd()
if Path.cwd().name != "phase8-smart-screening":
    os.chdir(project_root)

from config import get_config, ConfigError

logger = logging.getLogger(__name__)

class Stage1Filter:
    """階段1篩選器 - 標題級語意篩選"""
    
    def __init__(self, llm_client: Any, db_path: str = "data/index.db", system_prompt: str = "", max_tokens: int = None):
        """
        初始化篩選器
        
        Args:
            llm_client: LLM 客戶端 (OpenAI/Claude 等)
            db_path: 資料庫路徑
            system_prompt: 系統提示詞 (可選，從配置讀取)
            max_tokens: 最大 token 限制 (可選，從配置讀取)
        """
        self.llm_client = llm_client
        self.db_path = db_path
        
        # 載入系統提示詞
        self.system_prompt = self._load_system_prompt(system_prompt)
        
        # 載入 max_tokens 配置
        self.max_tokens = self._load_max_tokens(max_tokens)
        
        if not self.db_path:
            raise ValueError("資料庫路徑不能為空")
    
    def _load_system_prompt(self, custom_prompt: str = "") -> str:
        """
        載入系統提示詞，支援配置檔案和 fallback
        
        Args:
            custom_prompt: 自訂提示詞（優先使用）
            
        Returns:
            str: 載入的系統提示詞
        """
        # 1. 如果直接傳入了自訂提示詞，使用它
        if custom_prompt:
            return custom_prompt
        
        # 2. 嘗試從配置載入
        try:
            config = get_config()
            prompt_config = config.get_prompt_config()
            prompt_file = prompt_config['stage1_prompt_file']
            
            # 預設 fallback prompt
            default_prompt = """你是專業 Web3 內容分析師。請分析文章是否描述新加密貨幣項目發布。

判斷標準：
• relevant: 明確的新項目/代幣發布、IDO/ICO 公告、項目啟動
• irrelevant: 技術討論、市場分析、教育內容、舊項目更新
• uncertain: 可能相關但資訊不足

JSON 回應：
{"result": "relevant|irrelevant|uncertain", "confidence": "high|medium|low"}"""
            
            # 使用配置系統載入提示詞
            return self._load_prompt_from_file(prompt_file, default_prompt)
        
        except Exception as e:
            logger.warning(f"載入配置檔案提示詞失敗: {e}，使用預設提示詞")
            # 3. 使用預設 fallback prompt
            return """你是專業 Web3 內容分析師。請分析文章是否描述新加密貨幣項目發布。

判斷標準：
• relevant: 明確的新項目/代幣發布、IDO/ICO 公告、項目啟動
• irrelevant: 技術討論、市場分析、教育內容、舊項目更新
• uncertain: 可能相關但資訊不足

JSON 回應：
{"result": "relevant|irrelevant|uncertain", "confidence": "high|medium|low"}"""
    
    def _load_max_tokens(self, custom_max_tokens: int = None) -> int:
        """
        載入 max_tokens 配置
        
        Args:
            custom_max_tokens: 自訂 token 限制（優先使用）
            
        Returns:
            int: 載入的 max_tokens 值
        """
        # 1. 如果直接傳入了自訂值，使用它
        if custom_max_tokens is not None:
            return custom_max_tokens
        
        # 2. 嘗試從配置載入
        try:
            config = get_config()
            # 根據 LLM 客戶端類型決定使用哪個配置
            if hasattr(self.llm_client, 'model_name'):
                model_name = getattr(self.llm_client, 'model_name', '').lower()
                if 'claude' in model_name:
                    llm_config = config.get_llm_config('claude')
                else:
                    llm_config = config.get_llm_config('openai')
            else:
                # 預設使用 OpenAI 配置
                llm_config = config.get_llm_config('openai')
            
            return llm_config.get('max_tokens', 2000)
        
        except Exception as e:
            logger.warning(f"載入 max_tokens 配置失敗: {e}，使用預設值 2000")
            return 2000
    
    def _load_prompt_from_file(self, prompt_file: str, default_prompt: str) -> str:
        """
        從檔案載入提示詞
        
        Args:
            prompt_file: 提示詞檔案路徑
            default_prompt: 預設提示詞
            
        Returns:
            str: 載入的提示詞
        """
        try:
            if prompt_file and Path(prompt_file).exists():
                with open(prompt_file, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    if content:
                        logger.debug(f"成功載入提示詞檔案: {prompt_file}")
                        return content
            
            logger.debug(f"提示詞檔案不存在或為空: {prompt_file}，使用預設提示詞")
            return default_prompt
        
        except Exception as e:
            logger.warning(f"讀取提示詞檔案失敗 {prompt_file}: {e}，使用預設提示詞")
            return default_prompt
            loaded_prompt = config.load_system_prompt(prompt_file, default_prompt)
            logger.info(f"載入 Stage1 系統提示詞: {prompt_file if Path(prompt_file).exists() else 'fallback'}")
            return loaded_prompt
            
        except ConfigError as e:
            logger.error(f"載入配置失敗，使用預設提示詞: {e}")
            # 3. 配置載入失敗時的 fallback
            return """你是專業 Web3 內容分析師。請分析文章是否描述新加密貨幣項目發布。

判斷標準：
• relevant: 明確的新項目/代幣發布、IDO/ICO 公告、項目啟動
• irrelevant: 技術討論、市場分析、教育內容、舊項目更新
• uncertain: 可能相關但資訊不足

JSON 回應：
{"result": "relevant|irrelevant|uncertain", "confidence": "high|medium|low"}"""
    
    def filter_articles(self, articles_batch: List[Dict], use_batch_mode: bool = True) -> List[Dict]:
        """
        批次處理文章篩選 - 支援批量推理和逐一處理兩種模式
        
        Args:
            articles_batch: 文章清單，每個包含 id, title, url, lead, published
            use_batch_mode: 是否使用批量推理模式 (True=批量, False=逐一)
            
        Returns:
            List[Dict]: 篩選結果清單
        """
        if not articles_batch:
            logger.warning("空的文章批次")
            return []
        
        logger.info(f"開始處理 {len(articles_batch)} 篇文章批次 (模式: {'批量推理' if use_batch_mode else '逐一處理'})")
        
        # 動態選擇處理模式
        actual_batch_mode = self._should_use_batch_mode(articles_batch, use_batch_mode)
        
        if actual_batch_mode:
            return self._filter_articles_batch_mode(articles_batch)
        else:
            return self._filter_articles_sequential_mode(articles_batch)
    
    def _should_use_batch_mode(self, articles_batch: List[Dict], user_preference: bool) -> bool:
        """
        決定是否使用批量模式
        
        考慮因素：
        1. 用戶偏好
        2. 批次大小 (太小沒必要批量)
        3. LLM客戶端是否支持批量處理
        4. Token限制估算
        """
        # 用戶明確要求逐一處理
        if not user_preference:
            return False
        
        # 批次太小，逐一處理更好
        if len(articles_batch) < 3:
            logger.debug("批次過小，使用逐一處理模式")
            return False
        
        # 檢查LLM客戶端是否支持批量處理
        if not hasattr(self.llm_client, 'batch_complete'):
            logger.debug("LLM客戶端不支持批量處理，使用逐一處理模式")
            return False
        
        # 估算總token數，避免超出限制
        total_content = sum(
            len(article.get('title', '') or '') + len((article.get('lead', '') or '')[:200])
            for article in articles_batch
        )
        
        # 粗略估算：如果總內容超過8000字符可能會有token問題
        if total_content > 8000:
            logger.debug(f"內容過多 ({total_content} 字符)，使用逐一處理避免token超限")
            return False
        
        logger.debug("條件滿足，使用批量推理模式")
        return True
    
    def _filter_articles_batch_mode(self, articles_batch: List[Dict]) -> List[Dict]:
        """批量推理模式處理"""
        try:
            logger.debug(f"使用批量推理處理 {len(articles_batch)} 篇文章")
            
            # 調用LLM客戶端的批量處理方法
            batch_results = self.llm_client.batch_complete(
                articles_batch, 
                self.system_prompt,
                max_tokens=self.max_tokens,
                temperature=1.0
            )
            
            # 轉換為標準格式
            results = []
            for result in batch_results:
                filter_result = {
                    'article_id': result.get('article_id'),
                    'stage1_result': result.get('result', 'uncertain'),
                    'stage1_confidence': result.get('confidence', 'low'),
                    'processed_at': datetime.now(),
                    'tokens_used': result.get('tokens_used', 0)
                }
                results.append(filter_result)
            
            logger.info(f"批量推理完成，成功 {len([r for r in results if r['stage1_result'] != 'error'])} 篇")
            return results
            
        except Exception as e:
            logger.error(f"批量推理失敗，回退到逐一處理: {e}")
            return self._filter_articles_sequential_mode(articles_batch)
    
    def _filter_articles_sequential_mode(self, articles_batch: List[Dict]) -> List[Dict]:
        """逐一處理模式 (原有邏輯)"""
        results = []
        
        for i, article in enumerate(articles_batch):
            try:
                # 建構篩選提示
                prompt = self._build_filter_prompt(article)
                
                # LLM 分析
                logger.debug(f"處理文章 {article.get('id', 'unknown')} ({i+1}/{len(articles_batch)})")
                response = self.llm_client.complete(prompt)
                result = self._parse_response(response)
                
                # 記錄結果
                filter_result = {
                    'article_id': article['id'],
                    'stage1_result': result['result'],
                    'stage1_confidence': result['confidence'],
                    'processed_at': datetime.now(),
                    'tokens_used': self._estimate_tokens(prompt, response)
                }
                
                results.append(filter_result)
                logger.debug(f"文章 {article['id']} 結果: {result['result']} ({result['confidence']})")
                
            except Exception as e:
                # 單篇文章錯誤不影響批次處理
                error_result = {
                    'article_id': article.get('id', 'unknown'),
                    'stage1_result': 'error',
                    'stage1_confidence': 'unknown',
                    'processed_at': datetime.now(),
                    'tokens_used': 0
                }
                results.append(error_result)
                logger.error(f"處理文章 {article.get('id', 'unknown')} 時發生錯誤: {e}")
        
        logger.info(f"逐一處理完成，成功 {len([r for r in results if r['stage1_result'] != 'error'])} 篇")
        return results
    
    def _build_filter_prompt(self, article: Dict) -> str:
        """
        建構篩選提示詞
        
        設計原則：
        - 明確的判斷標準
        - 結構化的輸出格式
        - 控制 token 數量 (~200 tokens)
        """
        # 提取網站域名
        site_domain = "未知"
        try:
            if article.get('url'):
                parsed_url = urllib.parse.urlparse(article['url'])
                site_domain = parsed_url.netloc
        except Exception:
            pass
        
        # 格式化發布時間
        published_str = "未知"
        if article.get('published'):
            try:
                if isinstance(article['published'], str):
                    published_str = article['published'][:10]  # YYYY-MM-DD
                else:
                    published_str = article['published'].strftime('%Y-%m-%d')
            except Exception:
                pass
        
        # 限制摘要長度以控制 token 數量
        lead_text = article.get('lead', '')
        if len(lead_text) > 200:
            lead_text = lead_text[:200] + "..."
        
        # 使用載入的系統提示詞 + 文章資訊
        prompt = f"""{self.system_prompt}

文章資訊：
標題：{article.get('title', '')}
網站：{site_domain}
時間：{published_str}
摘要：{lead_text}"""
        
        return prompt
    
    def _parse_response(self, response: str) -> Dict:
        """
        解析 LLM 回應
        
        容錯處理：
        - 清理 markdown 標記
        - 處理格式錯誤
        - 提供預設值
        """
        try:
            # 清理回應文字
            cleaned_response = response.strip()
            
            # 移除可能的 markdown 標記
            if cleaned_response.startswith('```json'):
                cleaned_response = cleaned_response[7:]
            elif cleaned_response.startswith('```'):
                cleaned_response = cleaned_response[3:]
            
            if cleaned_response.endswith('```'):
                cleaned_response = cleaned_response[:-3]
            
            # 解析 JSON
            result = json.loads(cleaned_response.strip())
            
            # 驗證必要欄位
            if 'result' not in result:
                raise ValueError("回應缺少 'result' 欄位")
            
            if result['result'] not in ['relevant', 'irrelevant', 'uncertain']:
                raise ValueError(f"無效的 result 值: {result['result']}")
            
            # 設定預設值
            result.setdefault('confidence', 'medium')
            
            # 驗證 confidence 值
            if result['confidence'] not in ['high', 'medium', 'low', 'unknown']:
                result['confidence'] = 'medium'
            
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON 解析錯誤: {e}, 原始回應: {response[:200]}")
            return {
                'result': 'uncertain',
                'confidence': 'low'
            }
        
        except Exception as e:
            logger.error(f"解析回應時發生錯誤: {e}")
            return {
                'result': 'uncertain',
                'confidence': 'low'
            }
    
    def _estimate_tokens(self, prompt: str, response: str) -> int:
        """
        粗略估算 token 使用量
        
        使用簡單的字符數估算：
        - 英文: ~4 字符 = 1 token
        - 中文: ~1.5 字符 = 1 token
        """
        try:
            total_chars = len(prompt) + len(response)
            # 混合中英文的粗略估算
            estimated_tokens = int(total_chars / 2.5)
            return max(estimated_tokens, 50)  # 最小值保護
        except Exception:
            return 200  # 預設估算值
    
    def update_article_status(self, results: List[Dict]) -> bool:
        """
        更新文章的階段1處理狀態
        
        Args:
            results: 篩選結果清單
            
        Returns:
            bool: 更新是否成功
        """
        if not results:
            return True
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 批次更新 articles_index
                for result in results:
                    conn.execute("""
                        UPDATE articles_index 
                        SET stage1_processed = 1,
                            stage1_result = ?,
                            stage1_confidence = ?,
                            stage1_processed_at = ?
                        WHERE id = ?
                    """, (
                        result['stage1_result'],
                        result['stage1_confidence'],
                        result['processed_at'],
                        result['article_id']
                    ))
                
                conn.commit()
                logger.info(f"更新 {len(results)} 篇文章的處理狀態")
                return True
                
        except Exception as e:
            logger.error(f"更新文章狀態失敗: {e}")
            return False
    
    def get_filter_statistics(self) -> Dict:
        """
        獲取篩選統計資料
        
        Returns:
            Dict: 包含各種統計資料
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                # 基本統計
                cursor = conn.execute("""
                    SELECT 
                        COUNT(*) as total_articles,
                        SUM(CASE WHEN stage1_processed = 1 THEN 1 ELSE 0 END) as processed,
                        SUM(CASE WHEN stage1_processed = 0 OR stage1_processed IS NULL THEN 1 ELSE 0 END) as pending
                    FROM articles_index
                """)
                basic_stats = cursor.fetchone()
                
                # 結果分佈
                cursor = conn.execute("""
                    SELECT stage1_result, COUNT(*) as count
                    FROM articles_index 
                    WHERE stage1_processed = 1 AND stage1_result IS NOT NULL
                    GROUP BY stage1_result
                """)
                result_distribution = {row['stage1_result']: row['count'] for row in cursor.fetchall()}
                
                # 信心度分佈
                cursor = conn.execute("""
                    SELECT stage1_confidence, COUNT(*) as count
                    FROM articles_index 
                    WHERE stage1_processed = 1 AND stage1_confidence IS NOT NULL
                    GROUP BY stage1_confidence
                """)
                confidence_distribution = {row['stage1_confidence']: row['count'] for row in cursor.fetchall()}
                
                return {
                    'total_articles': basic_stats['total_articles'],
                    'processed_articles': basic_stats['processed'],
                    'pending_articles': basic_stats['pending'],
                    'result_distribution': result_distribution,
                    'confidence_distribution': confidence_distribution,
                    'relevant_count': result_distribution.get('relevant', 0),
                    'relevant_rate': result_distribution.get('relevant', 0) / max(basic_stats['processed'], 1)
                }
                
        except Exception as e:
            logger.error(f"獲取統計資料失敗: {e}")
            return {
                'total_articles': 0,
                'processed_articles': 0,
                'pending_articles': 0,
                'result_distribution': {},
                'confidence_distribution': {},
                'relevant_count': 0,
                'relevant_rate': 0.0
            }


def main():
    """測試 Stage1Filter"""
    import logging
    logging.basicConfig(level=logging.INFO)
    
    # 模擬 LLM 客戶端
    class MockLLMClient:
        def complete(self, prompt: str) -> str:
            # 簡單的模擬回應
            if "launch" in prompt.lower() or "ido" in prompt.lower():
                return '{"result": "relevant", "confidence": "high"}'
            elif "market" in prompt.lower() or "analysis" in prompt.lower():
                return '{"result": "irrelevant", "confidence": "medium"}'
            else:
                return '{"result": "uncertain", "confidence": "low"}'
    
    # 測試資料
    test_articles = [
        {
            'id': 1,
            'title': 'New DeFi Protocol Launches with $10M IDO',
            'url': 'https://defiproject.com/news/launch',
            'lead': 'A revolutionary DeFi protocol is launching next week with a $10M initial DEX offering.',
            'published': '2024-12-01'
        },
        {
            'id': 2,
            'title': 'Bitcoin Market Analysis for December',
            'url': 'https://cryptonews.com/analysis/btc',
            'lead': 'Technical analysis shows Bitcoin forming a bullish pattern as we enter December.',
            'published': '2024-12-01'
        }
    ]
    
    try:
        # 初始化篩選器
        mock_client = MockLLMClient()
        filter_instance = Stage1Filter(mock_client, "data/index.db")
        
        print("🧪 測試 Stage1Filter")
        print("=" * 50)
        
        # 測試篩選
        print("\\n1️⃣ 測試文章篩選")
        results = filter_instance.filter_articles(test_articles)
        
        for result in results:
            print(f"   文章 {result['article_id']}: {result['stage1_result']} ({result['stage1_confidence']})")
            print(f"      tokens: {result['tokens_used']}")
        
        # 測試統計
        print("\\n2️⃣ 測試統計功能")
        stats = filter_instance.get_filter_statistics()
        print(f"   總文章數: {stats['total_articles']}")
        print(f"   已處理: {stats['processed_articles']}")
        print(f"   待處理: {stats['pending_articles']}")
        print(f"   相關文章: {stats['relevant_count']} ({stats['relevant_rate']:.1%})")
        
        print("\\n✅ Stage1Filter 測試完成")
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()