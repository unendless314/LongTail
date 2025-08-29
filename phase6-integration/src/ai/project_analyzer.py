"""
Step 3: 項目深度分析器

負責對篩選出的文章進行深度分析，提取項目資訊。
支援 Mock 和 OpenAI 實作。
"""

from typing import List, Dict, Any, Union
import json
import logging
import time
import random
import os
from datetime import datetime

from ai.base import AIAnalyzer, MockAIAnalyzer, AIConfig, AIResponse
from core.models import Article
from core.exporter import ProjectDiscovery

logger = logging.getLogger(__name__)


class ProjectAnalyzer(AIAnalyzer):
    """項目分析器 - OpenAI 實作"""
    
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
        """深度分析文章內容"""
        if self.config.mock_mode:
            return MockProjectAnalyzer(self.config).analyze(articles, **kwargs)
        
        return self._analyze_with_openai(articles, **kwargs)
    
    def _analyze_with_openai(self, articles: List[Article], **kwargs) -> AIResponse:
        """使用 OpenAI API 分析"""
        start_time = time.time()
        
        # 批量或逐篇處理
        if self.config.enable_batching and len(articles) > 1:
            return self._batch_analyze(articles, start_time, **kwargs)
        else:
            return self._single_analyze(articles, start_time, **kwargs)
    
    def _batch_analyze(self, articles: List[Article], start_time: float, **kwargs) -> AIResponse:
        """批量分析多篇文章"""
        prompt = self._build_batch_analysis_prompt(articles, **kwargs)
        
        # API 調用（含重試機制）
        for attempt in range(self.config.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.config.model_name,
                    messages=[
                        {
                            "role": "system",
                            "content": "你是專業的加密貨幣項目分析師，精通識別新項目、代幣、協議。回應必須是有效的 JSON 格式。"
                        },
                        {"role": "user", "content": prompt}
                    ],
                    temperature=1,  # gpt-5-mini 只支援預設值
                    timeout=self.config.timeout_seconds
                )
                
                # 解析回應
                content = response.choices[0].message.content
                projects = self._parse_batch_results(content, articles)
                
                # 建立回應物件
                ai_response = AIResponse(
                    content=projects,
                    success=True,
                    input_tokens=response.usage.prompt_tokens,
                    output_tokens=response.usage.completion_tokens,
                    total_tokens=response.usage.total_tokens,
                    estimated_cost=self._calculate_cost(response.usage),
                    response_time=time.time() - start_time,
                    model_used=self.config.model_name,
                    batch_size=len(articles),
                    items_processed=len(projects),
                    retry_count=attempt
                )
                
                self._record_call(ai_response)
                return ai_response
                
            except Exception as e:
                if attempt < self.config.max_retries - 1:
                    delay = self._handle_retry(attempt, e)
                    time.sleep(delay)
                else:
                    # 最終失敗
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
    
    def _single_analyze(self, articles: List[Article], start_time: float, **kwargs) -> AIResponse:
        """逐篇分析（高精度模式）"""
        all_projects = []
        total_input_tokens = 0
        total_output_tokens = 0
        total_cost = 0.0
        
        for article in articles:
            try:
                prompt = self._build_single_analysis_prompt(article, **kwargs)
                
                response = self.client.chat.completions.create(
                    model=self.config.model_name,
                    messages=[
                        {
                            "role": "system",
                            "content": "你是專業的加密貨幣項目分析師。仔細分析文章內容，提取項目資訊。回應必須是有效的 JSON 格式。"
                        },
                        {"role": "user", "content": prompt}
                    ],
                    temperature=1,  # gpt-5-mini 只支援預設值
                    timeout=self.config.timeout_seconds
                )
                
                # 累計統計
                total_input_tokens += response.usage.prompt_tokens
                total_output_tokens += response.usage.completion_tokens
                total_cost += self._calculate_cost(response.usage)
                
                # 解析單篇結果
                content = response.choices[0].message.content
                project = self._parse_single_result(content, article)
                if project:
                    all_projects.append(project)
                    
            except Exception as e:
                logger.warning(f"⚠️ 分析文章失敗 {article.id}: {e}")
                continue
        
        # 建立回應物件
        ai_response = AIResponse(
            content=all_projects,
            success=True,
            input_tokens=total_input_tokens,
            output_tokens=total_output_tokens,
            total_tokens=total_input_tokens + total_output_tokens,
            estimated_cost=total_cost,
            response_time=time.time() - start_time,
            model_used=self.config.model_name,
            batch_size=len(articles),
            items_processed=len(all_projects)
        )
        
        self._record_call(ai_response)
        return ai_response
    
    def _build_batch_analysis_prompt(self, articles: List[Article], **kwargs) -> str:
        """構建批量分析提示詞"""
        min_confidence = kwargs.get('min_confidence', 0.7)
        
        # 構建文章列表
        articles_text = []
        for i, article in enumerate(articles, 1):
            content_preview = (article.content or article.title)[:500] + "..." if len(article.content or article.title) > 500 else (article.content or article.title)
            articles_text.append(f"""
文章 {i}:
標題: {article.title}
來源: {article.source}
發布時間: {article.publish_time}
內容: {content_preview}
""")
        
        articles_content = "\n".join(articles_text)
        
        prompt = f"""分析以下 {len(articles)} 篇加密貨幣文章，識別其中提到的新項目或協議：

{articles_content}

對每個發現的項目，提取以下資訊：
1. 項目名稱 (project_name)
2. 項目類型 (category: DeFi/NFT/Gaming/Infrastructure/Layer1/Layer2/Other)
3. 項目階段 (stage: Concept/Development/TestNet/MainNet/Live)
4. 官方網站 (official_website，如有)
5. 代幣符號 (token_symbol，如有)
6. 所屬區塊鏈 (blockchain)
7. 項目簡介 (description，100字以內)
8. 創新點分析 (innovation_highlights)
9. 時效性標記 (timing_sensitivity: Breaking/Hot/Normal/Historical)
10. 信心度評估 (confidence_score: 0.0-1.0，至少 {min_confidence} 才輸出)
11. 來源文章序號 (source_article_index: 1-{len(articles)})

輸出格式：JSON 陣列，只包含信心度 >= {min_confidence} 的項目
[
  {{
    "project_name": "ProjectName",
    "category": "DeFi", 
    "stage": "TestNet",
    "official_website": "https://project.io",
    "token_symbol": "PROJ",
    "blockchain": "Ethereum",
    "description": "A new decentralized protocol for...",
    "innovation_highlights": "First to implement X technology...",
    "timing_sensitivity": "Hot",
    "confidence_score": 0.85,
    "source_article_index": 1
  }}
]"""
        
        return prompt
    
    def _build_single_analysis_prompt(self, article: Article, **kwargs) -> str:
        """構建單篇分析提示詞"""
        min_confidence = kwargs.get('min_confidence', 0.7)
        content = article.content or article.title
        
        prompt = f"""分析以下加密貨幣文章，識別其中提到的項目或協議：

標題: {article.title}
來源: {article.source}
發布時間: {article.publish_time}
內容: {content}

如果發現項目，提取以下資訊（信心度必須 >= {min_confidence}）：
1. 項目名稱
2. 項目類型 (DeFi/NFT/Gaming/Infrastructure/Layer1/Layer2/Other)
3. 項目階段 (Concept/Development/TestNet/MainNet/Live)
4. 官方網站 (如有)
5. 代幣符號 (如有)
6. 所屬區塊鏈
7. 項目簡介 (100字以內)
8. 創新點分析
9. 時效性標記 (Breaking/Hot/Normal/Historical)
10. 信心度評估 (0.0-1.0)

輸出格式：JSON 物件，如果沒有發現項目則回傳 null
{{
  "project_name": "ProjectName",
  "category": "DeFi",
  "stage": "TestNet",
  "official_website": "https://project.io",
  "token_symbol": "PROJ", 
  "blockchain": "Ethereum",
  "description": "項目簡介",
  "innovation_highlights": "創新點",
  "timing_sensitivity": "Hot",
  "confidence_score": 0.85
}}"""
        
        return prompt
    
    def _parse_batch_results(self, content: str, articles: List[Article]) -> List[ProjectDiscovery]:
        """解析批量分析結果"""
        try:
            results = json.loads(content)
            if not isinstance(results, list):
                results = [results] if results else []
            
            projects = []
            for result in results:
                if not isinstance(result, dict):
                    continue
                
                # 找到對應的來源文章
                source_index = result.get('source_article_index', 1) - 1
                source_article = articles[source_index] if 0 <= source_index < len(articles) else articles[0]
                
                project = self._create_project_discovery(result, source_article)
                if project:
                    projects.append(project)
            
            return projects
            
        except json.JSONDecodeError as e:
            logger.error(f"❌ 批量分析 JSON 解析失敗: {e}")
            logger.debug(f"原始回應: {content}")
            return []
    
    def _parse_single_result(self, content: str, article: Article) -> ProjectDiscovery:
        """解析單篇分析結果"""
        try:
            result = json.loads(content)
            if result is None or not isinstance(result, dict):
                return None
            
            return self._create_project_discovery(result, article)
            
        except json.JSONDecodeError as e:
            logger.error(f"❌ 單篇分析 JSON 解析失敗: {e}")
            logger.debug(f"原始回應: {content}")
            return None
    
    def _create_project_discovery(self, data: Dict[str, Any], source_article: Article) -> ProjectDiscovery:
        """創建 ProjectDiscovery 物件"""
        try:
            project = ProjectDiscovery(
                id=f"proj_{int(time.time())}_{random.randint(1000, 9999)}",
                name=data.get('project_name', 'Unknown Project'),
                description=data.get('description', ''),
                confidence_score=float(data.get('confidence_score', 0.0)),
                discovered_at=datetime.now(),
                category=data.get('category', 'Other'),
                stage=data.get('stage', 'Unknown'),
                official_website=data.get('official_website'),
                token_symbol=data.get('token_symbol'),
                blockchain=data.get('blockchain'),
                timing_sensitivity=data.get('timing_sensitivity', 'Normal'),
                source_articles=[source_article],
                tags=['ai-discovered', 'phase6']
            )
            
            # 將 innovation_highlights 存到 analysis 字典中
            if 'innovation_highlights' in data:
                project.analysis['innovation_highlights'] = data['innovation_highlights']
            
            return project
        except Exception as e:
            logger.warning(f"⚠️ 創建 ProjectDiscovery 失敗: {e}")
            return None
    
    def _calculate_cost(self, usage) -> float:
        """計算 API 成本（gpt-5-mini 價格）"""
        input_cost = usage.prompt_tokens * 0.0003 / 1000
        output_cost = usage.completion_tokens * 0.0003 / 1000
        return input_cost + output_cost


class MockProjectAnalyzer(MockAIAnalyzer):
    """Mock 項目分析器"""
    
    def _estimate_output_tokens(self, input_data: Any) -> int:
        """估算輸出 token 數量"""
        if isinstance(input_data, list):
            # 每個項目約 200 token 的詳細 JSON 輸出
            return len(input_data) * 200
        return 200
    
    def _generate_mock_content(self, articles: List[Article], **kwargs) -> List[ProjectDiscovery]:
        """生成 Mock 項目分析結果"""
        projects = []
        
        # Mock 項目類型和區塊鏈
        categories = ['DeFi', 'NFT', 'Gaming', 'Infrastructure', 'Layer1', 'Layer2']
        blockchains = ['Ethereum', 'Polygon', 'Arbitrum', 'Optimism', 'Solana', 'BNB Chain']
        stages = ['TestNet', 'MainNet', 'Development', 'Live']
        
        for i, article in enumerate(articles):
            # 只對高分文章生成項目
            if not hasattr(article, 'relevance_score') or article.relevance_score < 7.0:
                continue
            
            # 隨機生成項目資訊
            category = random.choice(categories)
            blockchain = random.choice(blockchains)
            stage = random.choice(stages)
            
            # 基於文章標題生成合理的項目名稱
            base_name = article.project_name or f"MockProject{i+1}"
            if category == 'DeFi':
                base_name += random.choice(['Protocol', 'Finance', 'Swap', 'Lend'])
            elif category == 'NFT':
                base_name += random.choice(['Art', 'Collection', 'Market', 'Studio'])
            
            project = ProjectDiscovery(
                id=f"mock_proj_{i+1:03d}",
                name=base_name,
                description=f"Mock {category} project discovered from: {article.title[:80]}...",
                confidence_score=min(1.0, (article.relevance_score + random.uniform(0, 1)) / 10),
                discovered_at=datetime.now(),
                category=category,
                stage=stage,
                official_website=f"https://mock-{base_name.lower().replace(' ', '-')}.{blockchain.lower()}.io",
                token_symbol=base_name[:4].upper() if random.random() > 0.3 else None,
                blockchain=blockchain,
                timing_sensitivity="Hot" if article.relevance_score >= 8.5 else "Normal",
                source_articles=[article],
                tags=['mock', 'ai-discovered', 'phase6']
            )
            
            # 將創新點存到 analysis 中
            project.analysis['innovation_highlights'] = f"Innovative {category} solution with advanced {blockchain} integration"
            
            projects.append(project)
        
        logger.info(f"🤖 Mock 項目分析完成：發現 {len(projects)} 個項目")
        return projects