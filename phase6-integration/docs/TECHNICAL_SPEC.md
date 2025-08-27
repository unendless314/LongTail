# Phase 6 - 智能分析系統技術規格

## 🏗 系統架構

### 核心設計理念
- **自研 AI 模組** - 完全客製化的分析邏輯，不依賴封裝工具
- **智能爬蟲組合** - Crawl4AI 主力 + 傳統爬蟲備用
- **Luigi 任務編排** - 專注工作流管理，不干預業務邏輯
- **靈活數據格式** - 支援 CSV、JSON、JSONL 多種輸出

### 整體架構圖
```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   CSV Reader    │───▶│ Custom AI Filter │───▶│ Smart Crawler   │
│  (Phase 1 Data) │    │   (Layer 1)      │    │ (Crawl4AI+Fallback)│
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                ▼                        ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │ Luigi Workflow  │    │ Custom AI Analyzer│
                       │   Orchestrator  │    │   (Layer 2)     │
                       └─────────────────┘    └─────────────────┘
                                ▼                        ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │ Cost Tracker    │    │ Project Database│
                       │ & Monitor       │    │ (Multi-format)  │
                       └─────────────────┘    └─────────────────┘
```

### 核心組件設計

#### 1. CSV Reader (數據輸入層)
```python
class CSVReader:
    def __init__(self, file_path: str, format_type: str = 'csv')
    def load_articles(self) -> List[Article]
    def validate_schema(self) -> bool
    def support_formats(self) -> List[str]  # csv, json, jsonl
```

**功能職責**：
- 讀取 Phase 1 客製化 RSS 系統產出的數據文件
- 支援多種格式：CSV（預設）、JSON、JSONL
- 數據格式驗證和清理
- 將原始數據轉換為標準化 Article 對象

**數據模型**：
```python
@dataclass
class Article:
    title: str
    url: str
    publish_time: datetime
    source: str
    confidence_level: str  # low/medium/high from Phase 1
    article_id: str       # 唯一標識符
    language: str = 'zh'  # 語言標識
```

#### 2. Custom AI Filter (Layer 1 自研分析)
```python
class CustomAIFilter:
    def __init__(self, openai_api_key: str, model: str = 'gpt-4o-mini')
    def analyze_batch_titles(self, articles: List[Article]) -> List[FilterResult]
    def create_custom_prompt(self, batch: List[Article]) -> str
    def parse_ai_response(self, response: str) -> List[FilterResult]
    def estimate_cost(self, token_count: int) -> float
```

**自研 AI 提示詞策略**：
```
你是專業的加密貨幣項目發現專家。請分析以下文章標題，識別潛在的新項目或重要更新。

評估標準：
- 新項目發布：Token launch、Mainnet、Protocol launch
- 重大更新：升級、新功能、合作夥伴
- 融資消息：Funding、Investment、Acquisition
- 技術突破：創新技術、解決方案

輸出格式（JSON數組）：
[
  {
    "article_id": "唯一標識",
    "relevance_score": 1-10,
    "project_type": "DeFi/NFT/Infrastructure/Gaming/Tool",
    "urgency": "Breaking/Launch/Update/Normal",
    "confidence": "High/Medium/Low",
    "reasoning": "發現依據"
  }
]

文章列表：
{batch_articles}
```

**篩選邏輯**：
- 評分 ≥7 或 urgency="Breaking/Launch"：進入 Layer 2
- 評分 5-6：標記為 Watchlist
- 評分 <5：暫不處理

#### 3. Smart Crawler (智能內容獲取)
```python
class SmartCrawler:
    def __init__(self, enable_crawl4ai: bool = True, enable_mcp: bool = False)
    def fetch_content(self, url: str) -> ContentResult
    def crawl4ai_fetch(self, url: str) -> str      # 主力方法
    def traditional_fallback(self, url: str) -> str # 備用方法
    def playwright_fallback(self, url: str) -> str  # 最終備用
```

**三層抓取策略**：
1. **Crawl4AI 主力**：
   - LLM 友好的 Markdown 輸出
   - 內建反爬措施
   - 異步處理提高效率
   - 支援 MCP 協議（可選）

2. **Traditional 備用**：
   - requests + BeautifulSoup
   - 輕量級、快速
   - 處理簡單靜態頁面

3. **Playwright 終極**：
   - 處理複雜 SPA 應用
   - JavaScript 渲染
   - 最高成功率但資源消耗大

**智能降級邏輯**：
```python
async def smart_fetch(self, url: str) -> ContentResult:
    try:
        return await self.crawl4ai_fetch(url)  # 優先
    except Crawl4AIException:
        try:
            return self.traditional_fallback(url)  # 備用
        except TraditionalCrawlException:
            return self.playwright_fallback(url)    # 終極
```

#### 4. Custom AI Analyzer (Layer 2 自研深度分析)
```python
class CustomAIAnalyzer:
    def __init__(self, openai_api_key: str, model: str = 'gpt-4o-mini')
    def analyze_full_content(self, content: str, filter_result: FilterResult) -> ProjectAnalysis
    def create_analysis_prompt(self, content: str, context: dict) -> str
    def validate_extracted_data(self, analysis: ProjectAnalysis) -> bool
    def estimate_analysis_cost(self, content_length: int) -> float
```

**自研深度分析提示詞**：
```
你是專業的區塊鏈項目分析師。請從以下文章中提取完整的項目資訊和投資分析。

提取任務：
1. 項目核心資訊
2. 技術創新點
3. 商業模式分析
4. 競爭格局評估
5. 時機和行動建議

輸出格式（JSON）：
{
  "project_core": {
    "name": "項目名稱",
    "category": "DeFi/NFT/Infrastructure/Gaming/Tool",
    "stage": "Concept/Testnet/Mainnet/Mature",
    "blockchain": "區塊鏈平台",
    "token_symbol": "代幣符號（如有）",
    "official_website": "官方網站",
    "description": "100字內簡介"
  },
  "innovation_analysis": {
    "technical_breakthrough": "技術突破點",
    "business_model": "商業模式創新",
    "competitive_advantage": "競爭優勢"
  },
  "market_evaluation": {
    "market_size": "目標市場規模評估",
    "competitors": ["主要競爭對手"],
    "differentiation": "差異化特點"
  },
  "timing_assessment": {
    "urgency": "Immediate/Watchlist/LongTerm",
    "catalyst": "關鍵催化劑",
    "action_recommendation": "具體行動建議"
  },
  "confidence_score": 1-10,
  "analysis_reasoning": "分析依據和邏輯"
}

前期篩選結果：{filter_context}
文章全文：{full_content}
```

#### 5. Project Database (數據持久層)
```python
class ProjectDB:
    def __init__(self, db_path: str)
    def save_project(self, project: ProjectInfo) -> str
    def find_duplicates(self, project: ProjectInfo) -> List[ProjectInfo]
    def update_project(self, project_id: str, updates: Dict) -> bool
    def export_results(self, format: str = 'csv') -> str
```

**數據庫設計（SQLite）**：
```sql
CREATE TABLE projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT,
    stage TEXT,
    description TEXT,
    official_website TEXT,
    token_symbol TEXT,
    blockchain TEXT,
    discovered_at DATETIME,
    last_updated DATETIME,
    confidence_score REAL,
    timing_sensitivity TEXT,
    action_recommendation TEXT,
    source_articles TEXT, -- JSON array of article URLs
    tags TEXT -- JSON array of custom tags
);

CREATE TABLE processing_log (
    id INTEGER PRIMARY KEY,
    article_url TEXT,
    processing_stage TEXT,
    status TEXT, -- success/failure/skipped
    error_message TEXT,
    cost_consumed REAL,
    processed_at DATETIME
);
```

#### 6. Batch Manager (任務管理層)
```python
class BatchManager:
    def __init__(self, db_path: str, checkpoint_interval: int = 100)
    def save_checkpoint(self, progress: ProcessingProgress) -> None
    def load_checkpoint(self) -> Optional[ProcessingProgress]
    def mark_article_processed(self, article_id: str, status: str) -> None
```

**斷點續傳機制**：
- 每處理100篇文章保存一次檢查點
- 記錄當前處理位置、已消耗成本、發現項目數
- 支援從任意檢查點恢復處理

#### 7. Cost Monitor (成本控制層)
```python
class CostMonitor:
    def __init__(self, budget_limit: float)
    def track_api_call(self, tokens: int, model: str) -> None
    def get_current_cost(self) -> float
    def check_budget_remaining(self) -> bool
    def estimate_remaining_cost(self, remaining_articles: int) -> float
```

**成本計算**：
- GPT-4o-mini：$0.15/1M input tokens, $0.6/1M output tokens
- 標題篩選預估：~200 tokens/篇
- 全文分析預估：~5000 tokens/篇
- 總預算建議：$50/批次

## 🔧 技術選型

### 程式語言和框架
- **Python 3.9+**：主要開發語言
- **FastAPI**：未來 Web 介面（可選）
- **SQLite**：輕量級資料庫
- **Playwright**：高級爬蟲需求

### 主要依賴庫
```txt
openai>=1.0.0          # AI API 客戶端
requests>=2.28.0       # HTTP 請求
beautifulsoup4>=4.11.0 # HTML 解析
playwright>=1.30.0     # 進階爬蟲
pandas>=1.5.0          # 數據處理
sqlite3                # 內建資料庫
python-dotenv>=0.19.0  # 環境變數管理
click>=8.0.0           # 命令列介面
rich>=12.0.0           # 美化輸出
```

### 外部服務
- **OpenAI API**：主要 AI 分析服務
- **備選方案**：Claude API（萬一 OpenAI 限制）

## 📁 項目結構

```
phase6-integration/
├── docs/
│   ├── PRD.md
│   ├── TECHNICAL_SPEC.md
│   └── API_REFERENCE.md
├── src/
│   ├── __init__.py
│   ├── main.py                 # 主程式入口
│   ├── models/
│   │   ├── __init__.py
│   │   ├── article.py          # Article 數據模型
│   │   └── project.py          # ProjectInfo 數據模型
│   ├── core/
│   │   ├── __init__.py
│   │   ├── csv_reader.py       # CSV 讀取器
│   │   ├── title_filter.py     # Layer 1 標題篩選
│   │   ├── content_crawler.py  # 內容爬蟲
│   │   ├── ai_analyzer.py      # Layer 2 AI 分析
│   │   └── project_db.py       # 項目數據庫
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── batch_manager.py    # 批次任務管理
│   │   ├── cost_monitor.py     # 成本監控
│   │   └── text_processor.py   # 文本處理工具
│   └── cli/
│       ├── __init__.py
│       └── commands.py         # 命令列介面
├── config/
│   ├── settings.py             # 設定檔
│   └── prompts/
│       ├── title_filter.txt    # Layer 1 提示詞
│       └── content_analyzer.txt # Layer 2 提示詞
├── data/
│   ├── input/                  # CSV 輸入檔案
│   ├── output/                 # 處理結果
│   ├── checkpoints/            # 斷點存檔
│   └── logs/                   # 系統日誌
├── tests/
│   ├── __init__.py
│   ├── test_csv_reader.py
│   ├── test_title_filter.py
│   └── test_content_crawler.py
├── requirements.txt
├── .env.example               # 環境變數範例
├── README.md
└── run.py                     # 快速啟動腳本
```

## ⚡ 性能優化

### 並發處理策略
- **標題篩選**：50篇/批次，5個並發請求
- **內容抓取**：10個並發爬蟲，避免被反爬
- **AI 分析**：3個並發請求，控制 API 限流

### 緩存機制
```python
# 內容緩存
@lru_cache(maxsize=1000)
def fetch_and_cache_content(url: str) -> str

# AI 結果緩存  
def cache_ai_result(content_hash: str, result: dict) -> None
```

### 錯誤處理和重試
```python
@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
def robust_api_call(prompt: str) -> dict
```

## 🔒 安全和隱私

### API 金鑰管理
- 使用環境變數存儲敏感資訊
- 支援金鑰輪換機制
- 日誌中不記錄完整金鑰

### 數據隱私
- 本地處理，不上傳到第三方服務
- 支援定期清理暫存數據
- 敏感資訊（如個人資訊）自動過濾

### 反爬蟲對策
- 隨機延遲和 User-Agent 輪換
- 支援代理伺服器配置
- 優雅降級機制

## 📊 監控和日誌

### 日誌策略
```python
import logging

# 設置分級日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/logs/app.log'),
        logging.StreamHandler()
    ]
)
```

### 關鍵指標監控
- 處理進度和速度
- API 成本實時統計
- 成功率和錯誤分布
- 發現項目品質評估

## 🚀 部署和運行

### 環境設置
```bash
# 1. 安裝依賴
pip install -r requirements.txt

# 2. 設置環境變數
cp .env.example .env
# 編輯 .env 文件，填入 OPENAI_API_KEY

# 3. 安裝 Playwright（如需要）
playwright install chromium
```

### 基本運行
```bash
# 快速開始
python run.py --input data/input/articles.csv --budget 50

# 詳細選項
python -m src.main \
  --input data/input/articles.csv \
  --output data/output/projects.csv \
  --budget 50 \
  --layer1-threshold 7 \
  --batch-size 50 \
  --resume-from-checkpoint
```

## 🧪 測試策略

### 測試覆蓋範圍
- **單元測試**：各核心組件的邏輯測試
- **整合測試**：完整流程端到端測試
- **效能測試**：大量數據處理能力驗證
- **成本測試**：實際運行成本驗證

### 測試數據
- 使用真實的 100 篇文章作為測試集
- 手工標注標準答案用於准確率驗證
- 模擬各種異常情況（網路錯誤、API 限流等）

---

**實施順序**：
1. 核心數據模型和 CSV 讀取
2. Layer 1 標題篩選功能
3. 內容爬蟲和 Layer 2 分析
4. 數據庫和結果導出
5. 批次管理和成本控制
6. 完整測試和優化