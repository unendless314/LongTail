# Phase 6 - 處理流程設計

## 🔄 整體流程概覽

Phase 6 智能分析系統採用三階段處理流程，通過批量優化和智能爬蟲組合，實現高效且經濟的項目發現。

```
Step 1: 標題篩選 → Step 2: 內容獲取 → Step 3: 項目分析 → 結果輸出
   (批量50篇)      (多層爬蟲策略)    (深度AI分析)     (多格式)
```

## 📊 Step 1: 智能標題篩選

### 處理目標
從 4000+ 篇文章標題中，快速篩選出可能包含項目資訊的候選文章。

### 批量處理策略
```python
# 批量讀取標題
batch_titles = [
    "New DeFi Protocol Launches on Ethereum",
    "Bitcoin Price Analysis for Q1 2024", 
    "GameFi Platform Raises $10M Series A",
    # ... 最多50篇標題
]

# 一次 API 呼叫分析整批
prompt = f"""
分析以下 {len(batch_titles)} 篇文章標題，判斷每篇是否可能包含新加密項目資訊：

{enumerate_titles(batch_titles)}

對每篇文章回傳：
- 序號
- 項目相關性評分 (1-10)
- 緊急度標記 (Breaking/Launch/Update/Normal)
- 信心度 (High/Medium/Low)
"""
```

### 輸出範例
```json
[
  {"index": 1, "score": 9, "urgency": "Launch", "confidence": "High"},
  {"index": 2, "score": 3, "urgency": "Normal", "confidence": "Low"},
  {"index": 3, "score": 8, "urgency": "Funding", "confidence": "Medium"}
]
```

### 篩選標準
- **進入 Step 2 條件**：評分 ≥ 7 分 OR 緊急度 = "Launch"/"Breaking"
- **預期篩選率**：從 50 篇縮減到 5-10 篇高價值候選

### 成本效益
- **單篇處理成本**：~$0.001 × 50 = $0.05
- **批量處理成本**：~$0.01 (節省 80%)
- **每日處理 4000 篇**：~$0.80 vs $4.00 (節省 $3.20)

## 🕷️ Step 2: 智能內容獲取

### 🤖 合規性和效率優化

#### robots.txt 檢查
```python
def check_robots_txt(url: str) -> bool:
    """檢查 URL 是否允許爬取"""
    domain = urlparse(url).netloc
    robots_url = f"https://{domain}/robots.txt"
    
    # 快取 robots.txt 內容
    if domain not in robots_cache:
        robots_cache[domain] = fetch_robots_txt(robots_url)
    
    return is_allowed(url, robots_cache[domain])
```

#### 智能快取機制
```python
def get_cached_content(url: str) -> Optional[str]:
    """檢查快取，支援 ETag 和 Last-Modified"""
    cache_key = hashlib.md5(url.encode()).hexdigest()
    cache_file = f"data/cache/{cache_key}.json"
    
    if os.path.exists(cache_file):
        with open(cache_file, 'r') as f:
            cached = json.load(f)
        
        # 檢查是否過期 (預設 24 小時)
        if is_cache_expired(cached['timestamp'], settings.cache_ttl_hours):
            os.remove(cache_file)  # 自動清除過期快取
            return None
        
        # 檢查 canonical URL 去重
        if cached.get('canonical_url') != url:
            return check_canonical_redirect(cached['canonical_url'])
        
        # 條件式請求（If-None-Match, If-Modified-Since）
        if is_content_fresh(cached):
            return cached['content']
    
    return None
```

#### 快取生命週期管理
```python
def cleanup_cache():
    """定期清理快取：按時間和大小限制"""
    cache_dir = Path("data/cache")
    if not cache_dir.exists():
        return
    
    # 1. 按時間清理：刪除超過 TTL 的檔案
    cutoff_time = time.time() - (settings.cache_ttl_hours * 3600)
    expired_files = []
    
    for cache_file in cache_dir.glob("*.json"):
        if cache_file.stat().st_mtime < cutoff_time:
            cache_file.unlink()
            expired_files.append(cache_file.name)
    
    # 2. 按大小清理：超過容量限制時刪除最舊的
    total_size = sum(f.stat().st_size for f in cache_dir.glob("*.json"))
    max_size = settings.cache_max_size_mb * 1024 * 1024
    
    if total_size > max_size:
        # 按修改時間排序，刪除最舊的
        files_by_time = sorted(
            cache_dir.glob("*.json"), 
            key=lambda f: f.stat().st_mtime
        )
        
        for old_file in files_by_time:
            old_file.unlink()
            total_size -= old_file.stat().st_size
            if total_size <= max_size * 0.8:  # 清理到 80% 容量
                break
    
    logger.info(f"快取清理完成：刪除 {len(expired_files)} 個過期檔案")
```

#### 快取策略建議
```python
CACHE_STRATEGIES = {
    '新聞媒體': {
        'ttl_hours': 6,      # 新聞更新快，短期快取
        'max_size_mb': 200,  # 中等容量
    },
    '技術文檔': {
        'ttl_hours': 72,     # 文檔更新慢，長期快取  
        'max_size_mb': 800,  # 大容量，文檔重複抓取成本高
    },
    '默認策略': {
        'ttl_hours': 24,     # 一天更新一次
        'max_size_mb': 500,  # 平衡容量
    }
}
```

#### 域名級速率限制
```python
DOMAIN_LIMITS = {
    'medium.com': {'delay': 2.0, 'concurrent': 1},
    'github.com': {'delay': 1.0, 'concurrent': 2}, 
    'default': {'delay': 1.0, 'concurrent': 3}
}

def apply_rate_limit(domain: str):
    """為特定域名應用速率限制"""
    limits = DOMAIN_LIMITS.get(domain, DOMAIN_LIMITS['default'])
    time.sleep(limits['delay'])
    # 控制併發數量
```

## 🕷️ Step 2: 多層爬蟲策略

### MVP 階段：雙層策略（簡化）
**降低複雜度，專注核心功能**

```python
def crawl_content_mvp(url: str) -> str:
    """MVP 階段爬蟲策略：Crawl4AI + requests fallback"""
    
    # Layer 1: Crawl4AI（主力，LLM 友好輸出）
    try:
        return crawl4ai_extract(url)
    except Exception as e:
        logger.warning(f"Crawl4AI failed for {url}: {e}")
    
    # Layer 2: Traditional requests + BeautifulSoup（備用）
    try:
        return requests_extract(url) 
    except Exception as e:
        logger.error(f"All crawlers failed for {url}: {e}")
        return None
```

### 生產階段：雙層策略（簡化）
**高成功率，Crawl4AI 內建 Playwright 支援**

```python  
def crawl_content_production(url: str) -> str:
    """生產階段策略 - Crawl4AI 內建 Playwright"""
    
    # Layer 1: Crawl4AI (內建 Playwright 支援)
    try:
        return crawl4ai_extract(url)
    except Exception as e:
        logger.warning(f"Crawl4AI failed for {url}: {e}")
    
    # Layer 2: requests + BeautifulSoup (備用)
    try:
        return requests_extract(url) 
    except Exception as e:
        logger.error(f"All crawlers failed for {url}: {e}")
        return None
```

#### Layer 1: Crawl4AI (主力)
```python
# LLM 友好的 Markdown 輸出
crawler = Crawl4AI()
result = crawler.run(
    url=article_url,
    markdown=True,           # 輸出 Markdown 格式
    remove_ads=True,         # 移除廣告內容
    clean_html=True,         # 清理 HTML 標籤
    timeout=30
)
```

**優勢**：
- 輸出格式對 LLM 友好
- 自動清理廣告和無關內容
- 支援 JavaScript 渲染

#### Layer 2: Traditional Crawler (備用)
```python
# 傳統爬蟲處理簡單頁面
import requests
from bs4 import BeautifulSoup

response = requests.get(url, headers={'User-Agent': user_agent})
soup = BeautifulSoup(response.content, 'html.parser')
content = soup.get_text(strip=True)
```

**適用場景**：
- Crawl4AI 失敗時的降級選項
- 靜態 HTML 頁面
- 低延遲需求


### 內容處理流程
1. **URL 驗證**：檢查 URL 有效性
2. **主力嘗試**：Crawl4AI 獲取內容
3. **品質檢查**：內容長度 > 100 字符
4. **降級處理**：失敗則依序嘗試 Layer 2/3
5. **內容清理**：移除廣告、導航等無關內容
6. **長度限制**：截斷至 50k 字符以內

### 成功率目標
- **Crawl4AI**: ~90% 成功率（內建 Playwright 支援）
- **Traditional**: ~5% 補充
- **總成功率**: >95%

## 🧠 Step 3: 深度項目分析

### AI 分析流程
對 Step 2 成功獲取內容的文章進行深度分析。

#### 分析提示詞設計
```python
prompt = f"""
你是一個專業的加密貨幣項目分析師。請分析以下文章內容，識別其中提到的加密項目：

文章標題：{article.title}
文章來源：{article.source}
發布時間：{article.published_at}
文章內容：{article.content}

請提取以下資訊：
1. 項目名稱
2. 項目類型 (DeFi/NFT/Gaming/Infrastructure/Other)
3. 項目階段 (Concept/TestNet/MainNet/Live)
4. 官方網站
5. 代幣符號 (如有)
6. 所屬區塊鏈
7. 項目簡介 (100字以內)
8. 創新點分析
9. 時效性標記 (Breaking/Hot/Normal/Historical)
10. 信心度評估 (0.0-1.0)

輸出格式：JSON
"""
```

#### 輸出結構化資料
```json
{
  "project_name": "DeFiProtocol",
  "category": "DeFi",
  "stage": "TestNet",
  "official_website": "https://defiprotocol.io",
  "token_symbol": "DEFI",
  "blockchain": "Ethereum",
  "description": "A new decentralized lending protocol with innovative liquidation mechanisms",
  "innovation_analysis": "Introduces dynamic interest rates based on utilization and risk metrics",
  "timing_sensitivity": "Hot",
  "confidence_score": 0.85,
  "source_article": {
    "url": "https://example.com/article1",
    "title": "New DeFi Protocol Launches on Ethereum",
    "published_at": "2024-01-15T10:30:00Z"
  }
}
```

### 品質控制機制

#### 自動驗證
```python
def validate_project_data(project):
    checks = {
        'has_name': bool(project.get('project_name')),
        'valid_category': project.get('category') in VALID_CATEGORIES,
        'confidence_threshold': project.get('confidence_score', 0) >= 0.7,
        'has_description': len(project.get('description', '')) > 20,
    }
    return all(checks.values()), checks
```

#### 去重邏輯
```python
def deduplicate_projects(projects):
    """基於項目名稱和官網進行去重"""
    seen = set()
    unique_projects = []
    
    for project in projects:
        key = (
            normalize_name(project['project_name']),
            normalize_url(project.get('official_website', ''))
        )
        
        if key not in seen:
            seen.add(key)
            unique_projects.append(project)
    
    return unique_projects
```

## 🔄 Luigi 工作流編排

### 任務依賴圖
```python
class TitleFilterTask(luigi.Task):
    """Step 1: 標題篩選任務"""
    input_file = luigi.Parameter()
    batch_size = luigi.IntParameter(default=50)
    
    def run(self):
        # 批量處理標題篩選
        pass

class ContentCrawlTask(luigi.Task):  
    """Step 2: 內容爬取任務"""
    def requires(self):
        return TitleFilterTask(self.input_file)
    
    def run(self):
        # 多層爬蟲策略
        pass

class ProjectAnalysisTask(luigi.Task):
    """Step 3: 項目分析任務"""  
    def requires(self):
        return ContentCrawlTask()
    
    def run(self):
        # AI 深度分析
        pass
```

### Luigi 核心特性

#### 🔄 自動狀態管理
```python
class TitleFilterTask(luigi.Task):
    def output(self):
        return luigi.LocalTarget(f"data/checkpoints/title_filter_{self.batch_id}.json")
    
    def complete(self):
        # Luigi 自動檢查：output() 檔案存在 = 任務已完成
        return self.output().exists()
```

#### ⚡ 冪等性保證
**核心概念**：重複執行同一任務，結果不變，不會浪費資源
```python
# 第一次執行：處理並生成 output
# 第二次執行：檢查到 output 已存在 → 自動跳過
# 節省 API 成本，避免重複處理
```

#### 🎯 斷點續傳機制
```python
# 處理流程中斷前的狀態：
# ✅ TitleFilterTask - 已完成 (output 檔案存在)
# ❌ ContentCrawlTask - 進行中被中斷
# ⏸️ ProjectAnalysisTask - 尚未開始

# 重新啟動後：
# ✅ TitleFilterTask - 自動跳過 (already complete)
# 🔄 ContentCrawlTask - 從頭開始 (因為沒有 output)
# ⏸️ ProjectAnalysisTask - 等待 ContentCrawlTask 完成
```

#### 🔒 原子性操作
```python
class ProjectAnalysisTask(luigi.Task):
    def run(self):
        # 1. 寫入臨時檔案
        temp_output = self.output().path + '.tmp'
        
        # 2. 處理並寫入 temp_output
        with open(temp_output, 'w') as f:
            f.write(analysis_results)
        
        # 3. 原子性重命名（系統層級操作，不會被中斷）
        os.rename(temp_output, self.output().path)
        # 只有完成重命名，Luigi 才認為任務成功
```

#### 📊 狀態持久化
Luigi 將所有任務狀態存儲在：
```
data/checkpoints/
├── title_filter_batch_1.json    # Step 1 結果
├── content_crawl_batch_1.json   # Step 2 結果  
├── project_analysis_final.json  # Step 3 結果
└── luigi_state/                 # Luigi 內部狀態
    ├── task_history
    └── worker_state
```

## 📊 性能指標和監控

### 處理效率指標
```python
PERFORMANCE_METRICS = {
    'step1_throughput': '篇/分鐘',      # Step 1 處理吞吐量
    'step2_success_rate': '成功率',      # Step 2 爬取成功率  
    'step3_accuracy': '準確率',          # Step 3 分析準確率
    'total_processing_time': '總耗時',   # 完整流程耗時
    'cost_per_discovery': '每項目成本',   # 每發現一個項目的成本
}
```

### 品質指標
```python
QUALITY_METRICS = {
    'projects_discovered': '發現項目數',
    'high_confidence_ratio': '高信心度比例',
    'duplicate_rate': '重複項目比例', 
    'false_positive_estimate': '假陽性估計',
    'coverage_completeness': '覆蓋完整度',
}
```

### 成本追蹤
```python
COST_TRACKING = {
    'api_calls_total': 'API 呼叫總數',
    'tokens_consumed': 'Token 消耗量',
    'cost_breakdown': {
        'step1_cost': 'Step 1 成本',
        'step3_cost': 'Step 3 成本', 
        'crawler_cost': '爬蟲成本',
    },
    'budget_utilization': '預算使用率',
}
```

## 🎯 處理模式配置

### Economy 模式（最低成本）
```python
ECONOMY_MODE = {
    'batch_size': 50,           # 最大批量處理
    'step1_threshold': 8,       # 較高門檻，減少後續處理量
    'crawler_timeout': 15,      # 較短超時，快速失敗
    'step3_batch_size': 10,     # 較大批量分析
    'expected_cost': '$20-30',
    'expected_discoveries': '15-25 projects'
}
```

### Balanced 模式（平衡性價比）
```python
BALANCED_MODE = {
    'batch_size': 20,           # 中等批量處理
    'step1_threshold': 7,       # 標準門檻
    'crawler_timeout': 30,      # 標準超時
    'step3_batch_size': 5,      # 中等批量分析
    'expected_cost': '$40-60',
    'expected_discoveries': '25-35 projects'
}
```

### Precision 模式（最高精度）
```python
PRECISION_MODE = {
    'batch_size': 1,            # 逐篇處理
    'step1_threshold': 6,       # 較低門檻，更全面
    'crawler_timeout': 60,      # 較長超時，確保成功
    'step3_batch_size': 1,      # 逐篇深度分析
    'expected_cost': '$80-120',
    'expected_discoveries': '35-50 projects'
}
```

## 🚨 錯誤處理和恢復

### 常見錯誤類型
1. **API 限流**：OpenAI API 呼叫過於頻繁
2. **網路超時**：爬蟲請求超時
3. **內容解析失敗**：網頁結構異常
4. **預算耗盡**：API 成本超過設定上限

### 自動恢復策略
```python
ERROR_RECOVERY = {
    'api_rate_limit': {
        'strategy': 'exponential_backoff',
        'base_delay': 60,  # 60秒後重試
        'max_retries': 5
    },
    'crawler_timeout': {
        'strategy': 'fallback_chain', 
        'fallbacks': ['requests']
    },
    'parsing_error': {
        'strategy': 'skip_and_log',
        'max_skip_rate': 0.05  # 最多跳過5%的文章
    },
    'budget_exceeded': {
        'strategy': 'graceful_stop',
        'save_checkpoint': True
    }
}
```