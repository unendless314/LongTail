"""
Step 1: 標題篩選分析器

負責批量分析文章標題，判斷是否包含項目相關資訊。
支援 Mock 和 OpenAI 實作。
"""

from typing import List, Dict, Any, Union
import json
import logging
import time
import random
import os

from ai.base import AIAnalyzer, MockAIAnalyzer, AIConfig, AIResponse
from core.models import Article
from config.settings import get_settings

logger = logging.getLogger(__name__)


class TitleAnalyzer(AIAnalyzer):
    """標題分析器 - OpenAI 實作"""
    
    def __init__(self, config: AIConfig):
        super().__init__(config)
        
        if not config.mock_mode:
            try:
                import openai
                self.client = openai.OpenAI(
                    api_key=config.api_key or os.getenv('OPENAI_API_KEY'),
                    base_url=config.base_url,
                    timeout=config.timeout_seconds
                )
            except ImportError:
                logger.error("❌ OpenAI 套件未安裝，請執行: pip install openai")
                raise
    
    def analyze(self, articles: List[Article], **kwargs) -> AIResponse:
        """分析文章標題批量"""
        if self.config.mock_mode:
            return MockTitleAnalyzer(self.config).analyze(articles, **kwargs)
        
        return self._analyze_with_openai(articles, **kwargs)
    
    def _analyze_with_openai(self, articles: List[Article], **kwargs) -> AIResponse:
        """使用 OpenAI API 分析"""
        start_time = time.time()
        
        # 構建批量分析提示
        prompt = self._build_analysis_prompt(articles, **kwargs)
        
        # API 調用（含重試機制）
        for attempt in range(self.config.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.config.model_name,
                    messages=[
                        {
                            "role": "system", 
                            "content": self._load_system_prompt()
                        },
                        {"role": "user", "content": prompt}
                    ],
                    temperature=1,  # gpt-5-mini 只支援預設值
                    timeout=self.config.timeout_seconds
                )
                
                # 解析回應
                content = response.choices[0].message.content
                parsed_results = self._parse_analysis_results(content, articles)
                
                # 建立回應物件
                ai_response = AIResponse(
                    content=parsed_results,
                    success=True,
                    input_tokens=response.usage.prompt_tokens,
                    output_tokens=response.usage.completion_tokens,
                    total_tokens=response.usage.total_tokens,
                    estimated_cost=self._calculate_cost(response.usage),
                    response_time=time.time() - start_time,
                    model_used=self.config.model_name,
                    batch_size=len(articles),
                    items_processed=len(articles),
                    retry_count=attempt
                )
                
                self._record_call(ai_response)
                return ai_response
                
            except Exception as e:
                if attempt < self.config.max_retries - 1:
                    delay = self._handle_retry(attempt, e)
                    time.sleep(delay)
                else:
                    # 最終失敗，返回錯誤回應
                    error_response = AIResponse(
                        content=[],
                        success=False,
                        error_message=str(e),
                        response_time=time.time() - start_time,
                        model_used=self.config.model_name,
                        batch_size=len(articles),
                        items_processed=0,
                        retry_count=attempt + 1
                    )
                    self._record_call(error_response)
                    return error_response
    
    def _load_system_prompt(self) -> str:
        """載入 system prompt 從外部配置文件"""
        settings = get_settings()
        prompt_path = settings.get_prompt_path("title_analysis_system")
        
        try:
            with open(prompt_path, 'r', encoding='utf-8') as f:
                return f.read().strip()
        except FileNotFoundError:
            logger.warning(f"System prompt 文件不存在: {prompt_path}，使用預設 prompt")
            return "你是專業的加密貨幣新項目發現專家。分析文章標題，識別真正的新項目發布。"
    
    def _build_analysis_prompt(self, articles: List[Article], **kwargs) -> str:
        """構建分析提示詞"""
        settings = get_settings()
        prompt_template_path = settings.get_prompt_path("title_analysis")
        
        # 載入用戶 prompt 模板
        try:
            with open(prompt_template_path, 'r', encoding='utf-8') as f:
                template = f.read().strip()
        except FileNotFoundError:
            logger.warning(f"User prompt 模板不存在: {prompt_template_path}，使用內建模板")
            template = self._get_default_user_prompt_template()
        
        # 準備文章列表
        article_list = []
        for i, article in enumerate(articles, 1):
            article_list.append(f"{i}. {article.title} (來源: {article.source})")
        articles_text = "\n".join(article_list)
        
        # 替換模板變數
        threshold = kwargs.get('threshold', 7.0)
        prompt = template.format(
            article_count=len(articles),
            articles_text=articles_text,
            threshold=threshold
        )
        
        return prompt
    
    def _get_default_user_prompt_template(self) -> str:
        """預設的用戶 prompt 模板（防呆用）"""
        return """分析以下 {article_count} 篇加密貨幣相關文章標題，判斷每篇是否包含新項目資訊：

{articles_text}

對每篇文章回傳：
- 序號 (1-{article_count})
- 項目相關性評分 (1-10，{threshold}分以上進入深度分析)
- 緊急度標記 (Breaking/Launch/Funding/Update/Normal)
- 信心度 (High/Medium/Low)
- 項目名稱 (如可識別，否則為 null)

輸出格式：JSON 陣列
[
  {{"index": 1, "score": 8, "urgency": "Launch", "confidence": "High", "project_name": "ProjectName"}},
  {{"index": 2, "score": 5, "urgency": "Normal", "confidence": "Medium", "project_name": null}}
]"""
    
    def _parse_analysis_results(self, content: str, articles: List[Article]) -> List[Dict[str, Any]]:
        """解析 AI 回應結果"""
        try:
            # 嘗試解析 JSON
            results = json.loads(content)
            
            # 驗證格式並更新 Article 物件
            parsed_results = []
            for result in results:
                if not isinstance(result, dict):
                    continue
                
                index = result.get('index', 0) - 1  # 轉為 0-based index
                if 0 <= index < len(articles):
                    article = articles[index]
                    
                    # 更新 Article 屬性
                    article.relevance_score = result.get('score', 0)
                    article.project_name = result.get('project_name')
                    article.confidence = result.get('confidence', 'low').lower()
                    article.urgency_level = result.get('urgency', 'normal').lower()
                    
                    parsed_results.append({
                        'index': index,
                        'article_id': article.id,
                        'score': article.relevance_score,
                        'urgency': article.urgency_level,
                        'confidence': article.confidence,
                        'project_name': article.project_name,
                        'title': article.title[:100]  # 記錄用
                    })
            
            return parsed_results
            
        except json.JSONDecodeError as e:
            logger.error(f"❌ JSON 解析失敗: {e}")
            logger.debug(f"原始回應: {content}")
            
            # 降級處理：返回空結果
            return []
    
    def _calculate_cost(self, usage) -> float:
        """計算 API 成本（gpt-5-mini 價格）"""
        input_cost = usage.prompt_tokens * 0.0003 / 1000
        output_cost = usage.completion_tokens * 0.0003 / 1000
        return input_cost + output_cost


class MockTitleAnalyzer(MockAIAnalyzer):
    """Mock 標題分析器"""
    
    def _estimate_output_tokens(self, input_data: Any) -> int:
        """估算輸出 token 數量"""
        if isinstance(input_data, list):
            # 每篇文章約 25 token 的 JSON 輸出
            return len(input_data) * 25
        return 50
    
    def _generate_mock_content(self, articles: List[Article], **kwargs) -> List[Dict[str, Any]]:
        """生成 Mock 分析結果"""
        threshold = kwargs.get('threshold', 7.0)
        results = []
        
        # 項目相關關鍵詞（用於模擬高分）
        project_keywords = [
            'launch', 'new', 'introducing', 'protocol', 'mainnet', 
            'funding', 'raises', 'series', 'defi', 'nft', 'dao',
            'token', 'blockchain', 'smart contract', 'dapp'
        ]
        
        for i, article in enumerate(articles):
            title_lower = article.title.lower()
            
            # 模擬評分邏輯
            base_score = 6.0
            
            # 關鍵詞加分
            keyword_bonus = sum(2.0 for keyword in project_keywords 
                              if keyword in title_lower)
            
            # 來源加分（知名媒體更可信）
            source_bonus = 0.5 if article.source.lower() in [
                'coindesk', 'cointelegraph', 'theblock', 'decrypt'
            ] else 0
            
            final_score = min(10.0, base_score + keyword_bonus + source_bonus)
            
            # 添加隨機性
            final_score += random.uniform(-0.5, 0.5)
            final_score = max(1.0, min(10.0, final_score))
            
            # 確定其他屬性
            if final_score >= 8.5:
                urgency = random.choice(['Breaking', 'Launch'])
                confidence = 'High'
                project_name = f"MockProject_{i+1}"
            elif final_score >= 7.0:
                urgency = random.choice(['Launch', 'Funding', 'Update'])
                confidence = 'Medium'
                project_name = f"MockProject_{i+1}" if random.random() > 0.3 else None
            else:
                urgency = 'Normal'
                confidence = 'Low'
                project_name = None
            
            # 更新 Article 物件
            article.relevance_score = final_score
            article.project_name = project_name
            article.confidence = confidence.lower()
            article.urgency_level = urgency.lower()
            
            results.append({
                'index': i,
                'article_id': article.id,
                'score': final_score,
                'urgency': urgency,
                'confidence': confidence,
                'project_name': project_name,
                'title': article.title[:100]
            })
        
        logger.info(f"🤖 Mock 分析完成：{len(results)} 篇文章，"
                   f"{len([r for r in results if r['score'] >= threshold])} 篇超過門檻")
        
        return results