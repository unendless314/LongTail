# 階段2分析模組

## 模組職責
對階段1篩選出的相關文章進行深度內容分析，提取結構化的加密貨幣項目資訊。

## 核心功能

### 1. 深度內容分析器

```python
import json
from typing import Dict, List, Optional
from datetime import datetime
import re

class Stage2Analyzer:
    def __init__(self, llm_client, content_loader, webfetch_client=None):
        self.llm_client = llm_client
        self.content_loader = content_loader
        self.webfetch_client = webfetch_client
    
    def analyze_article(self, article_id: int, db_path: str) -> Dict:
        """深度分析單篇文章"""
        try:
            # 1. 載入完整內容
            content = self._load_full_content(article_id, db_path)
            
            if not content or len(content.strip()) < 100:
                return self._create_error_result("內容太短或空白", article_id)
            
            # 2. 清理和預處理內容
            cleaned_content = self._preprocess_content(content)
            
            # 3. LLM 分析提取
            extracted_data = self._extract_project_info(cleaned_content, article_id, db_path)
            
            # 4. 後處理和驗證
            validated_data = self._validate_extraction(extracted_data)
            
            return validated_data
            
        except Exception as e:
            return self._create_error_result(f"分析錯誤: {str(e)}", article_id)
    
    def _load_full_content(self, article_id: int, db_path: str) -> str:
        """載入文章完整內容，必要時使用 WebFetch 補充"""
        try:
            # 首先嘗試從本地儲存載入
            content = self.content_loader.load_article_by_id(db_path, article_id)
            
            # 檢查內容品質
            if self._is_content_sufficient(content):
                return content
            
            # 如果內容不完整且有 WebFetch 客戶端，嘗試重新抓取
            if self.webfetch_client:
                return self._webfetch_full_content(article_id, db_path)
            
            return content
            
        except Exception as e:
            raise ContentLoadError(f"載入文章內容失敗: {e}")
    
    def _is_content_sufficient(self, content: str) -> bool:
        """判斷內容是否足夠分析"""
        if len(content.strip()) < 500:
            return False
        
        # 檢查是否包含實質內容（不只是 HTML 標籤）
        import re
        text_content = re.sub(r'<[^>]+>', '', content)
        return len(text_content.strip()) > 200
    
    def _webfetch_full_content(self, article_id: int, db_path: str) -> str:
        """使用 WebFetch 重新抓取內容"""
        # 獲取文章 URL
        import sqlite3
        with sqlite3.connect(db_path) as conn:
            cursor = conn.execute("SELECT url FROM articles_index WHERE id = ?", (article_id,))
            result = cursor.fetchone()
            if not result:
                raise ArticleNotFoundError(f"文章不存在: ID {article_id}")
            
            url = result[0]
        
        # WebFetch 抓取
        try:
            fresh_content = self.webfetch_client.fetch_content(url)
            return fresh_content if fresh_content else ""
        except Exception as e:
            print(f"WebFetch 失敗 {url}: {e}")
            return ""
    
    def _preprocess_content(self, content: str) -> str:
        """內容預處理和清理"""
        import re
        from bs4 import BeautifulSoup
        
        # 1. HTML 清理
        if '<' in content and '>' in content:
            soup = BeautifulSoup(content, 'html.parser')
            
            # 移除腳本和樣式
            for element in soup(['script', 'style', 'nav', 'footer', 'header']):
                element.decompose()
            
            # 提取文字內容
            content = soup.get_text()
        
        # 2. 文字清理
        # 移除多餘空白
        content = re.sub(r'\\n+', '\\n', content)
        content = re.sub(r'\\s+', ' ', content)
        
        # 移除常見的無用文字
        noise_patterns = [
            r'Cookie Policy',
            r'Privacy Policy', 
            r'Subscribe to our newsletter',
            r'Follow us on',
            r'Advertisement'
        ]
        
        for pattern in noise_patterns:
            content = re.sub(pattern, '', content, flags=re.IGNORECASE)
        
        # 3. 長度限制 (避免 token 過多)
        if len(content) > 15000:  # 約 ~10K tokens
            # 保留前半部分和中間重要段落
            content = content[:8000] + "\\n[內容截斷]\\n" + content[-2000:]
        
        return content.strip()
    
    def _extract_project_info(self, content: str, article_id: int, db_path: str) -> Dict:
        """使用 LLM 提取項目資訊"""
        # 獲取文章基本資訊作為上下文
        article_context = self._get_article_context(article_id, db_path)
        
        prompt = f"""你是專業的區塊鏈項目分析師。請從以下文章中提取加密貨幣項目的詳細資訊。

文章基本資訊：
- 標題：{article_context['title']}
- 網站：{article_context['site']}
- 發布時間：{article_context['published']}

文章內容：
{content}

請提取以下項目資訊，如果某項資訊不存在則填入 null：

{{
  "project_name": "項目正式名稱",
  "token_symbol": "代幣符號（如 BTC, ETH）",
  "token_supply": "總供應量（數字或描述）",
  "launch_type": "IDO|ICO|Airdrop|TGE|Listing|Other",
  "blockchain": "主要區塊鏈網路",
  "project_description": "項目核心功能描述（50字內）",
  "launch_date": "啟動日期 YYYY-MM-DD",
  "funding_amount": "融資金額（如果提到）",
  "official_links": {{
    "website": "官網 URL",
    "twitter": "推特 URL",
    "telegram": "電報群 URL",
    "discord": "Discord URL"
  }},
  "key_features": ["核心功能1", "核心功能2"],
  "team_info": "團隊資訊（如果提到）",
  "partnerships": ["合作夥伴1", "合作夥伴2"],
  "extraction_confidence": "high|medium|low",
  "extraction_notes": "提取備註或不確定的資訊"
}}

注意：
1. 只提取明確提到的資訊，不要猜測
2. 日期格式統一為 YYYY-MM-DD
3. 如果是多個項目，提取主要項目資訊
4. confidence 基於資訊的完整性和明確性"""

        try:
            response = self.llm_client.complete(prompt)
            return self._parse_extraction_response(response, article_id)
        
        except Exception as e:
            return self._create_error_result(f"LLM 提取失敗: {str(e)}", article_id)
    
    def _get_article_context(self, article_id: int, db_path: str) -> Dict:
        """獲取文章上下文資訊"""
        import sqlite3
        import urllib.parse
        
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT title, url, published FROM articles_index WHERE id = ?
            """, (article_id,))
            
            result = cursor.fetchone()
            if result:
                parsed_url = urllib.parse.urlparse(result['url'])
                return {
                    'title': result['title'],
                    'site': parsed_url.netloc,
                    'published': result['published'] or '未知'
                }
            
            return {'title': '未知', 'site': '未知', 'published': '未知'}
    
    def _parse_extraction_response(self, response: str, article_id: int) -> Dict:
        """解析 LLM 提取回應"""
        try:
            # 清理回應
            cleaned_response = response.strip()
            if cleaned_response.startswith('```json'):
                cleaned_response = cleaned_response[7:]
            if cleaned_response.endswith('```'):
                cleaned_response = cleaned_response[:-3]
            cleaned_response = cleaned_response.strip()
            
            # 解析 JSON
            extracted_data = json.loads(cleaned_response)
            
            # 添加元資料
            extracted_data['article_id'] = article_id
            extracted_data['extracted_at'] = datetime.now().isoformat()
            
            # 驗證必要欄位
            required_fields = ['project_name', 'extraction_confidence']
            for field in required_fields:
                if field not in extracted_data:
                    extracted_data[field] = None
            
            return extracted_data
            
        except (json.JSONDecodeError, KeyError) as e:
            return self._create_error_result(f"解析提取結果失敗: {str(e)}", article_id)
    
    def _validate_extraction(self, extracted_data: Dict) -> Dict:
        """驗證和後處理提取結果"""
        if extracted_data.get('status') == 'error':
            return extracted_data
        
        # 1. 清理和驗證字串欄位
        string_fields = ['project_name', 'token_symbol', 'blockchain', 'project_description']
        for field in string_fields:
            if extracted_data.get(field):
                extracted_data[field] = str(extracted_data[field]).strip()[:200]  # 長度限制
        
        # 2. 驗證代幣符號格式
        if extracted_data.get('token_symbol'):
            symbol = extracted_data['token_symbol'].upper()
            # 基本格式驗證
            if re.match(r'^[A-Z0-9]{1,10}$', symbol):
                extracted_data['token_symbol'] = symbol
            else:
                extracted_data['token_symbol'] = None
        
        # 3. 驗證日期格式
        if extracted_data.get('launch_date'):
            try:
                datetime.strptime(extracted_data['launch_date'], '%Y-%m-%d')
            except ValueError:
                extracted_data['launch_date'] = None
        
        # 4. 清理 URL 欄位
        if extracted_data.get('official_links'):
            links = extracted_data['official_links']
            for key, url in links.items():
                if url and not isinstance(url, str):
                    links[key] = None
                elif url and not url.startswith(('http://', 'https://')):
                    links[key] = None
        
        # 5. 驗證信心度
        valid_confidences = ['high', 'medium', 'low']
        if extracted_data.get('extraction_confidence') not in valid_confidences:
            extracted_data['extraction_confidence'] = 'low'
        
        return extracted_data
    
    def _create_error_result(self, error_msg: str, article_id: int) -> Dict:
        """建立錯誤結果"""
        return {
            'status': 'error',
            'article_id': article_id,
            'error_message': error_msg,
            'extracted_at': datetime.now().isoformat(),
            'extraction_confidence': 'low'
        }
```

### 2. 階段2批次處理器

```python
class Stage2BatchProcessor:
    def __init__(self, db_path: str, analyzer: Stage2Analyzer, batch_size: int = 10):
        self.db_path = db_path
        self.analyzer = analyzer
        self.batch_size = batch_size
    
    def get_stage2_candidates_count(self) -> int:
        """獲取待階段2分析的文章數量"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT COUNT(*) FROM articles_index 
                WHERE stage1_result = 'relevant' 
                AND stage1_confidence IN ('high', 'medium')
                AND stage2_processed = FALSE
            """)
            return cursor.fetchone()[0]
    
    def get_stage2_batches(self) -> Generator[List[Dict], None, None]:
        """生成階段2候選文章批次"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            offset = 0
            while True:
                # 優先處理高信心度文章
                cursor = conn.execute("""
                    SELECT id, title, url, published, stage1_confidence
                    FROM articles_index 
                    WHERE stage1_result = 'relevant' 
                    AND stage1_confidence IN ('high', 'medium')
                    AND stage2_processed = FALSE
                    ORDER BY 
                        CASE stage1_confidence 
                            WHEN 'high' THEN 1
                            WHEN 'medium' THEN 2
                            ELSE 3
                        END,
                        published DESC
                    LIMIT ? OFFSET ?
                """, (self.batch_size, offset))
                
                articles = [dict(row) for row in cursor.fetchall()]
                
                if not articles:
                    break
                
                yield articles
                offset += self.batch_size
    
    def process_stage2_batch(self, batch_id: Optional[int] = None) -> Dict:
        """處理階段2批次"""
        # 記錄批次開始
        if batch_id is None:
            batch_id = self._create_stage2_batch_record()
        
        # 獲取候選文章
        try:
            articles_batch = next(self.get_stage2_batches())
        except StopIteration:
            return {
                'status': 'no_candidates',
                'message': '沒有待分析的候選文章'
            }
        
        # 執行深度分析
        start_time = datetime.now()
        analysis_results = []
        success_count = 0
        
        for article in articles_batch:
            try:
                result = self.analyzer.analyze_article(article['id'], self.db_path)
                analysis_results.append(result)
                
                # 儲存分析結果
                if result.get('status') != 'error':
                    self._save_analysis_result(result)
                    success_count += 1
                
                # 更新處理狀態
                self._mark_stage2_processed(article['id'], result)
                
            except Exception as e:
                print(f"分析文章 {article['id']} 失敗: {e}")
                self._mark_stage2_processed(article['id'], {'status': 'error', 'error': str(e)})
        
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        # 完成批次記錄
        self._complete_stage2_batch_record(
            batch_id,
            len(articles_batch),
            success_count,
            len(articles_batch) - success_count
        )
        
        return {
            'status': 'completed',
            'batch_id': batch_id,
            'articles_processed': len(articles_batch),
            'success_count': success_count,
            'error_count': len(articles_batch) - success_count,
            'processing_time_seconds': processing_time,
            'results': analysis_results
        }
    
    def _save_analysis_result(self, result: Dict):
        """儲存分析結果到檔案"""
        if result.get('status') == 'error':
            return
        
        # 生成結果檔案路徑
        article_id = result['article_id']
        date_str = datetime.now().strftime('%Y%m%d')
        result_path = f"data/results/projects/article_{article_id}_{date_str}.json"
        
        # 確保目錄存在
        os.makedirs(os.path.dirname(result_path), exist_ok=True)
        
        # 儲存結果
        with open(result_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2, default=str)
        
        return result_path
    
    def _mark_stage2_processed(self, article_id: int, result: Dict):
        """標記文章已完成階段2處理"""
        result_path = None
        if result.get('status') != 'error':
            result_path = self._save_analysis_result(result)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE articles_index 
                SET stage2_processed = TRUE,
                    stage2_data_path = ?,
                    stage2_processed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (result_path, article_id))
```

### 3. 結果匯總和分析

```python
class Stage2ResultsManager:
    def __init__(self, db_path: str, results_dir: str = "data/results/projects"):
        self.db_path = db_path
        self.results_dir = Path(results_dir)
    
    def collect_all_projects(self) -> List[Dict]:
        """收集所有成功提取的項目資料"""
        projects = []
        
        # 掃描所有結果檔案
        for result_file in self.results_dir.glob("article_*.json"):
            try:
                with open(result_file, 'r', encoding='utf-8') as f:
                    result = json.load(f)
                
                if result.get('status') != 'error' and result.get('project_name'):
                    projects.append(result)
                    
            except Exception as e:
                print(f"讀取結果檔案失敗 {result_file}: {e}")
        
        return projects
    
    def export_projects_database(self, output_path: str = "data/discovered_projects.json"):
        """匯出項目資料庫"""
        projects = self.collect_all_projects()
        
        # 按信心度和完整性排序
        projects.sort(key=lambda p: (
            0 if p.get('extraction_confidence') == 'high' else 
            1 if p.get('extraction_confidence') == 'medium' else 2,
            -len([v for v in p.values() if v is not None])  # 資訊完整度
        ))
        
        database = {
            'generated_at': datetime.now().isoformat(),
            'total_projects': len(projects),
            'projects': projects,
            'summary': self._generate_projects_summary(projects)
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(database, f, ensure_ascii=False, indent=2, default=str)
        
        return output_path
    
    def _generate_projects_summary(self, projects: List[Dict]) -> Dict:
        """生成項目摘要統計"""
        if not projects:
            return {}
        
        # 信心度分佈
        confidence_dist = {}
        for project in projects:
            conf = project.get('extraction_confidence', 'unknown')
            confidence_dist[conf] = confidence_dist.get(conf, 0) + 1
        
        # 啟動類型分佈
        launch_types = {}
        for project in projects:
            launch_type = project.get('launch_type', 'Unknown')
            launch_types[launch_type] = launch_types.get(launch_type, 0) + 1
        
        # 區塊鏈分佈
        blockchains = {}
        for project in projects:
            blockchain = project.get('blockchain', 'Unknown')
            blockchains[blockchain] = blockchains.get(blockchain, 0) + 1
        
        return {
            'confidence_distribution': confidence_dist,
            'launch_type_distribution': launch_types,
            'blockchain_distribution': blockchains,
            'avg_info_completeness': self._calculate_avg_completeness(projects)
        }
    
    def _calculate_avg_completeness(self, projects: List[Dict]) -> float:
        """計算平均資訊完整度"""
        key_fields = ['project_name', 'token_symbol', 'blockchain', 'launch_type', 'project_description']
        
        total_completeness = 0
        for project in projects:
            filled_fields = sum(1 for field in key_fields if project.get(field))
            completeness = filled_fields / len(key_fields)
            total_completeness += completeness
        
        return total_completeness / len(projects) if projects else 0
```

## 使用範例

### 單批次階段2分析
```python
# 1. 初始化組件
content_loader = ContentLoader()
webfetch_client = WebFetchClient()
analyzer = Stage2Analyzer(llm_client, content_loader, webfetch_client)
processor = Stage2BatchProcessor("data/index.db", analyzer)

# 2. 檢查候選文章
candidates_count = processor.get_stage2_candidates_count()
print(f"階段2候選文章: {candidates_count} 篇")

# 3. 處理批次
result = processor.process_stage2_batch()
print(f"階段2批次結果: {result}")
```

### 完整階段2流程
```python
def run_stage2_analysis():
    """執行完整階段2分析"""
    processor = Stage2BatchProcessor("data/index.db", analyzer)
    results_manager = Stage2ResultsManager("data/index.db")
    
    total_candidates = processor.get_stage2_candidates_count()
    processed_batches = 0
    
    print(f"開始階段2分析，共 {total_candidates} 篇候選文章")
    
    while True:
        result = processor.process_stage2_batch()
        
        if result['status'] == 'no_candidates':
            break
        
        processed_batches += 1
        print(f"批次 {processed_batches} 完成: {result['success_count']}/{result['articles_processed']} 成功")
        
        # 等待用戶確認
        user_input = input("是否繼續下一批次？(y/n): ")
        if user_input.lower() != 'y':
            break
    
    # 匯出最終項目資料庫
    output_path = results_manager.export_projects_database()
    projects = results_manager.collect_all_projects()
    
    print(f"\n階段2分析完成!")
    print(f"發現項目: {len(projects)} 個")
    print(f"項目資料庫: {output_path}")
```

---
**相關模組：**
- [02-STORAGE.md](02-STORAGE.md) (載入完整內容)
- [03-STAGE1_FILTER.md](03-STAGE1_FILTER.md) (提供候選文章)
- [05-BATCH_PROCESSOR.md](05-BATCH_PROCESSOR.md) (統一批次管理)