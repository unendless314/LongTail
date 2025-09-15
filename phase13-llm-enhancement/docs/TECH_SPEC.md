# Phase 13 - LLM 內容增強系統技術規格

## 1. 系統架構概覽

### 1.1 核心原則
- **職責分離**：每個模組單一職責，介面清晰
- **最小必要中間成果**：以一次性處理為主，僅保留重現和除錯必要的中間文件（overview.json/CSV）
- **容錯設計**：允許部分失敗，記錄錯誤但不中斷流程
- **配置驅動**：關鍵參數外部化，支持運行時調整

### 1.2 數據流架構
```
[Markdown Files] → [Structure Extractor] → [Overview Generator] → [LLM Scorer] → [Output Files]
     ↓                    ↓                        ↓                   ↓              ↓
data/input/         Memory Objects           Memory Objects     LLM API Call   data/output/
```

### 1.3 技術棧
- **核心語言**：Python 3.9+
- **依賴管理**：requirements.txt
- **核心庫**：
  - `python-frontmatter`: YAML front matter 解析
  - `mistune`: Markdown 結構解析
  - `openai`: LLM API 調用
  - `pyyaml`: 配置管理
  - `pathlib`: 文件路徑處理
  - `logging`: 日誌系統

## 2. 模組設計

### 2.1 結構提取器 (StructureExtractor)

**職責**：批量讀取 markdown 文件並提取結構化信息

```python
class StructureExtractor:
    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger

    def extract_all(self, input_dir: Path) -> ExtractResult:
        """提取所有文件的結構信息"""

    def extract_single_file(self, file_path: Path) -> ArticleStructure:
        """提取單個文件的結構信息"""

    def _extract_id_from_filename(self, filename: str) -> int:
        """從檔名提取 ID: {id}_{profile}_{variant}_{title}.md
        上游 SQLite 保證格式正確性"""

    def _extract_metadata_summary(self, front_matter: dict) -> str:
        """從 YAML front matter 提取摘要
        按優先度尋找：summary > description > abstract
        Fallback: 若無 YAML 或摘要欄位，取首段或首個 H2 下的段落"""

    def _extract_headings(self, markdown_content: str) -> List[HeadingStructure]:
        """提取標題結構
        Fallback: 無結構時標記為「無結構」"""

    def _extract_fallback_summary(self, markdown_content: str) -> str:
        """從正文提取 fallback 摘要"""
```

**核心功能**：
- 檔名解析：支援 `{id}_{profile}_{variant}_{title}.md` 格式（上游 SQLite 保證正確性）
- Front matter 處理：使用 `python-frontmatter` 分離 YAML 和正文，Fallback 從正文提取摘要
- 標題提取：使用 `mistune` 解析 markdown 結構，Fallback 標記無結構狀態
- 錯誤容忍：記錄失敗文件但繼續處理，確保所有文件都有基礎結構

### 2.2 總覽生成器 (OverviewGenerator)

**職責**：將結構化數據彙整為 LLM 友好的總覽清單

```python
class OverviewGenerator:
    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger

    def generate_overview(self, extract_result: ExtractResult) -> OverviewData:
        """生成總覽數據"""

    def save_overview_json(self, overview: OverviewData, output_path: Path):
        """保存 JSON 格式總覽"""

    def save_overview_csv(self, overview: OverviewData, output_path: Path):
        """保存 CSV 格式總覽（可選）"""

    def _format_for_llm(self, articles: List[ArticleStructure]) -> List[dict]:
        """格式化為 LLM 友好的結構"""
```

**核心功能**：
- 數據彙整：統計處理結果，格式化為統一結構
- 檔案輸出：JSON 必需，CSV 可選（基於配置）
- Timestamp 命名：`YYYYMMDD_overview.json`
- 統計信息：處理成功/失敗數量

### 2.3 LLM API 調用器 (APICaller)

**職責**：專責處理 LLM API 技術細節

```python
class APICaller:
    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.client = openai.Client()

    def call_llm(self, prompt: str, model_params: dict = None) -> APIResponse:
        """執行 LLM API 調用"""

    def retry_on_error(self, func, max_retries: int = 3) -> any:
        """通用重試機制"""

    def handle_rate_limits(self, error: Exception):
        """處理 API 速率限制"""

    def extract_token_stats(self, response) -> TokenStats:
        """從 API 回應中提取 token 統計"""

    def validate_api_response(self, response) -> bool:
        """驗證 API 回應基本格式"""
```

**核心功能**：
- API 調用：統一的 OpenAI API 介面
- 重試機制：網路錯誤、速率限制自動重試
- Token 提取：從回應中提取結構化的 token 統計
- 錯誤處理：API 層級的錯誤分類和處理

### 2.4 智能評分器 (LLMScorer)

**職責**：專責評分邏輯和領域相關業務規則

```python
class LLMScorer:
    def __init__(self, api_caller: APICaller, template_set: TemplateSet, logger: Logger):
        self.api_caller = api_caller
        self.template_set = template_set
        self.logger = logger

    def score_articles(self, overview: OverviewData) -> ScoringResult:
        """執行文章評分流程"""

    def build_evaluation_prompt(self, overview: OverviewData) -> str:
        """構建評估 prompt"""

    def parse_scoring_response(self, response: str) -> Optional[dict]:
        """解析評分回應，失敗返回 None"""

    def handle_parsing_errors(self, response: str) -> Optional[dict]:
        """處理解析錯誤，重試或記錄錯誤"""
```

**核心功能**：
- 評分流程：協調 API 調用和結果處理
- Prompt 構建：基於模板和數據生成評估指令
- 結果解析：將 LLM 回應轉換為結構化數據，失敗時重試
- 錯誤處理：JSON 解析失敗的重試和記錄

### 2.5 模板系統 (TemplateSet)

**職責**：提供領域特定的可插拔模板組合

```python
from abc import ABC, abstractmethod

class TemplateSet(ABC):
    """模板系統基底類"""

    @property
    @abstractmethod
    def domain_name(self) -> str:
        """領域名稱"""

    @abstractmethod
    def get_prompt_template(self) -> str:
        """獲取 prompt 模板"""

    @abstractmethod
    def get_response_parser(self) -> 'ResponseParser':
        """獲取回應解析器"""

    @abstractmethod
    def get_categories(self) -> List[str]:
        """獲取分類列表"""

class CryptoTemplateSet(TemplateSet):
    """加密貨幣領域模板"""

    @property
    def domain_name(self) -> str:
        return "crypto"

    def get_prompt_template(self) -> str:
        return self._load_template("config/prompts/crypto_evaluation.txt")

    def get_response_parser(self) -> 'ResponseParser':
        return CryptoResponseParser()

    def get_categories(self) -> List[str]:
        return ["technical_education", "investment_analysis", "industry_news",
                "project_introduction", "market_trends", "community_content", "others", "skip"]


class ResponseParser(ABC):
    """回應解析器基底類"""

    @abstractmethod
    def parse(self, response: str) -> Optional[dict]:
        """解析 LLM 回應，失敗返回 None"""

class CryptoResponseParser(ResponseParser):
    """加密貨幣領域專用解析器"""

    def parse(self, response: str) -> Optional[dict]:
        """解析加密貨幣評分回應，JSON 解析失敗返回 None"""
```

**模板工廠**：
```python
import importlib

class TemplateFactory:
    @classmethod
    def create_template_set(cls, domain: str, config: Config) -> TemplateSet:
        """基於配置文件動態載入模板"""

        # 從配置獲取模組資訊
        module_path = config.get(f"templates.{domain}.parser_module")
        class_name = config.get(f"templates.{domain}.parser_class")

        if not module_path or not class_name:
            raise ValueError(f"Domain '{domain}' not configured in templates section")

        try:
            # 動態載入模組和類
            module = importlib.import_module(module_path)
            template_class = getattr(module, class_name)
            return template_class()
        except (ImportError, AttributeError) as e:
            raise ValueError(f"Failed to load template for domain '{domain}': {e}")

    @classmethod
    def get_available_domains(cls, config: Config) -> List[str]:
        """獲取配置中的所有可用領域"""
        templates_config = config.get("templates", {})
        return list(templates_config.keys())

    @classmethod
    def validate_domain_config(cls, domain: str, config: Config) -> List[str]:
        """驗證領域配置的完整性"""
        errors = []
        domain_config = config.get(f"templates.{domain}", {})

        required_fields = ["prompt", "parser_module", "parser_class"]
        for field in required_fields:
            if not domain_config.get(field):
                errors.append(f"Missing required field 'templates.{domain}.{field}'")

        return errors
```

## 3. 數據結構定義

### 3.1 核心數據結構

```python
@dataclass
class HeadingStructure:
    level: int          # 標題級別 (1-6)
    text: str          # 標題文本
    line_number: int   # 行號

@dataclass
class ArticleStructure:
    id: int                          # 文章 ID
    title: str                       # 文章標題
    summary: str                     # 摘要（來自 metadata）
    headings: List[HeadingStructure] # 標題結構
    filename: str                    # 原始檔名
    success: bool                    # 提取是否成功
    error_message: str = ""          # 錯誤信息

@dataclass
class ExtractResult:
    articles: List[ArticleStructure]
    total_files: int
    success_count: int
    failure_count: int
    errors: List[str]

@dataclass
class OverviewData:
    articles: List[dict]           # LLM 友好格式的文章列表

@dataclass
class TokenStats:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

@dataclass
class APIResponse:
    content: str                   # API 回應內容
    token_usage: TokenStats        # Token 使用統計
    response_time: float          # 回應時間
    model_used: str               # 使用的模型

@dataclass
class ScoringResult:
    classifications: List[dict]     # 文章分類結果
    rankings: dict                 # 分類內排序
    raw_response: str              # 原始 LLM 回應
```

### 3.2 LLM 輸入/輸出格式

**輸入格式**（給 LLM 的 JSON）：
```json
{
  "articles": [
    {
      "id": 1297,
      "title": "dForce Launches RWA Market",
      "summary": "dForce 推出專注於大中華區資產的首個 RWA 市場...",
      "headings": ["H1: Title", "H2: Background", "H3: Key Features"]
    },
    {
      "id": 8268,
      "title": "OpenSea Pledges Million NFT Reserve",
      "summary": "OpenSea 承諾投入 100 萬美元支持 NFT 儲備基金...",
      "headings": ["H1: OpenSea Pledges 1 Million", "H2: Background", "H2: Impact Analysis"]
    }
  ]
}
```

**輸出格式**（LLM 回應的 JSON）：
```json
{
  "article_classifications": [
    {
      "id": 1297,
      "title": "dForce Launches RWA Market",
      "categories": ["technical_education", "investment_analysis"]
    }
  ],
  "category_rankings": {
    "technical_education": {
      "ranking": [1297, 8155],
      "reason": "詳細的技術分析和教學內容"
    }
  }
}
```

## 4. 配置管理系統

### 4.1 配置文件結構

```yaml
# config/settings.yaml
llm:
  model: "gpt-5-mini"
  temperature: 1
  max_completion_tokens: 5000
  timeout: 120

processing:
  extract_only: false           # 僅提取結構，跳過 LLM 評估
  generate_csv: false           # 生成 CSV 總覽文件
  retry_attempts: 3             # API 重試次數

# 模板系統配置
scoring:
  domain: "crypto"              # 當前使用的領域
  template_set: "CryptoTemplateSet"

# 領域特定配置
templates:
  crypto:
    prompt: "config/prompts/crypto_evaluation.txt"
    parser_module: "src.templates.crypto"
    parser_class: "CryptoTemplateSet"
    categories:
      - "technical_education"
      - "investment_analysis"
      - "industry_news"
      - "project_introduction"
      - "market_trends"
      - "community_content"
      - "others"
      - "skip"

  # 未來可以新增其他領域，例如：
  # travel:
  #   prompt: "config/prompts/travel_evaluation.txt"
  #   parser_module: "src.templates.travel"
  #   parser_class: "TravelTemplateSet"

paths:
  input_dir: "data/input"
  output_dir: "data/output"
  log_dir: "logs"

logging:
  level: "INFO"
  enable_stats: true
  console_output: true
```

### 4.2 配置管理類

```python
class Config:
    def __init__(self, config_path: Path = None):
        self.config_path = config_path or Path("config/settings.yaml")
        self._load_config()

    def _load_config(self):
        """載入 YAML 配置到記憶體"""

    def get(self, key: str, default=None):
        """獲取配置值，支援點表示法 (e.g., 'llm.model')"""

    def set_domain(self, domain: str):
        """切換到指定領域（供 CLI --domain 參數使用）"""
        self._config["scoring"]["domain"] = domain
```

**使用範例**：
```python
# 基本配置讀取
model = config.get("llm.model")
input_dir = config.get("paths.input_dir")

# 動態讀取當前領域的配置
current_domain = config.get("scoring.domain")  # 從 yaml 讀取用戶設定的領域
prompt_path = config.get(f"templates.{current_domain}.prompt")
parser_module = config.get(f"templates.{current_domain}.parser_module")

# CLI 參數動態切換領域
if args.domain:
    config.set_domain(args.domain)
```

## 5. 錯誤處理和日誌系統

### 5.1 錯誤處理策略

**分層錯誤處理**：
1. **文件級錯誤**：單個文件處理失敗，記錄錯誤繼續處理
2. **API 級錯誤**：LLM API 調用失敗，重試機制
3. **系統級錯誤**：配置錯誤、環境問題，直接中止

```python
class ErrorHandler:
    def __init__(self, logger: Logger):
        self.logger = logger

    def handle_file_error(self, filename: str, error: Exception) -> ArticleStructure:
        """處理單文件錯誤"""

    def handle_api_error(self, error: Exception, attempt: int) -> bool:
        """處理 API 錯誤，返回是否應該重試"""

    def handle_system_error(self, error: Exception):
        """處理系統級錯誤"""
```

### 5.2 日誌系統設計

**日誌層級**：
- **DEBUG**：詳細的處理過程
- **INFO**：關鍵節點和統計信息
- **WARNING**：可恢復的錯誤
- **ERROR**：嚴重錯誤

**日誌內容**：
```python
class StatsLogger:
    def __init__(self, logger: Logger):
        self.logger = logger
        self.stats = {
            'files_processed': 0,
            'files_success': 0,
            'files_failed': 0,
            'token_usage': 0,
            'api_calls': 0,
            'processing_time': 0
        }

    def log_file_processed(self, filename: str, success: bool):
        """記錄文件處理結果"""

    def log_api_call(self, tokens_used: int, response_time: float):
        """記錄 API 調用統計"""

    def log_final_stats(self):
        """記錄最終統計信息"""
```

## 6. CLI 介面設計

### 6.1 命令行介面

```python
import argparse

def create_cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Phase 13 LLM Content Enhancement System"
    )

    parser.add_argument(
        "input_dir",
        nargs="?",
        default="data/input",
        help="Input directory containing markdown files"
    )

    parser.add_argument(
        "--config", "-c",
        default="config/settings.yaml",
        help="Configuration file path"
    )

    parser.add_argument(
        "--extract-only",
        action="store_true",
        help="Only extract structure, skip LLM evaluation"
    )

    parser.add_argument(
        "--generate-csv",
        action="store_true",
        help="Generate CSV overview file"
    )

    parser.add_argument(
        "--output-dir", "-o",
        default="data/output",
        help="Output directory"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging"
    )

    parser.add_argument(
        "--domain", "-d",
        default=None,
        help="Set evaluation domain (crypto, travel, etc.)"
    )

    return parser
```

### 6.2 主程序流程

```python
def main():
    parser = create_cli_parser()
    args = parser.parse_args()

    # 載入配置
    config = Config(args.config)
    if args.extract_only:
        config.set("processing.extract_only", True)
    if args.generate_csv:
        config.set("processing.generate_csv", True)
    if args.domain:
        config.set_domain(args.domain)

    # 設置日誌
    setup_logging(config, verbose=args.verbose)
    logger = logging.getLogger(__name__)

    # 建立處理器
    extractor = StructureExtractor(config, logger)
    generator = OverviewGenerator(config, logger)

    # 建立模板系統
    from src.templates.factory import TemplateFactory
    template_set = TemplateFactory.create_template_set(
        config.get("scoring.domain", "crypto"), config
    )

    # 建立 API 調用器和評分器
    api_caller = APICaller(config, logger)
    scorer = LLMScorer(api_caller, template_set, logger)

    try:
        # 執行處理流程
        result = process_articles(
            input_dir=Path(args.input_dir),
            output_dir=Path(args.output_dir),
            extractor=extractor,
            generator=generator,
            scorer=scorer,
            config=config
        )

        logger.info(f"Processing completed successfully: {result}")

    except Exception as e:
        logger.error(f"Processing failed: {e}")
        sys.exit(1)
```

## 7. 檔案組織結構

```
phase13-llm-enhancement/
├── src/
│   ├── __init__.py
│   ├── main.py                    # 主程序入口
│   ├── config.py                  # 配置管理
│   ├── structure_extractor.py     # 結構提取器
│   ├── overview_generator.py      # 總覽生成器
│   ├── api_caller.py             # LLM API 調用器
│   ├── llm_scorer.py             # LLM 評分器
│   ├── templates/                # 模板系統
│   │   ├── __init__.py
│   │   ├── base.py               # 基底抽象類 (TemplateSet, ResponseParser)
│   │   ├── crypto.py             # 加密貨幣領域模板
│   │   └── factory.py            # 模板工廠
│   ├── data_structures.py        # 數據結構定義
│   ├── error_handler.py          # 錯誤處理
│   └── utils.py                  # 工具函數
├── config/
│   ├── settings.yaml             # 主配置文件
│   └── prompts/
│       ├── crypto_evaluation.txt    # 加密貨幣評估 prompt
│       └── evaluation_draft.txt     # 通用評估 prompt（向後相容）
├── data/
│   ├── input/                    # 輸入 markdown 文件
│   └── output/                   # 輸出結果文件
├── logs/                         # 日誌文件
├── tests/                        # 測試文件
│   ├── __init__.py
│   ├── test_structure_extractor.py
│   ├── test_overview_generator.py
│   ├── test_api_caller.py        # API 調用器測試
│   ├── test_llm_scorer.py        # 評分器測試
│   ├── test_templates/           # 模板系統測試
│   │   ├── test_crypto.py
│   │   └── test_factory.py
│   ├── fixtures/                 # 測試數據
│   │   ├── sample_articles/
│   │   ├── expected_outputs/
│   │   └── config_samples/
│   └── mocks/                    # Mock 對象
├── docs/                         # 文檔
│   ├── PRD.md                    # 產品需求文檔
│   ├── TECH_SPEC.md             # 技術規格文檔
│   └── README.md                 # 使用說明
├── requirements.txt              # Python 依賴
├── .env.example                  # 環境變數範例
└── README.md                     # 專案說明
```

## 8. 測試策略

### 8.1 單元測試

```python
# tests/test_structure_extractor.py
class TestStructureExtractor:
    def test_extract_id_from_filename(self):
        """測試從檔名提取 ID"""

    def test_extract_metadata_summary(self):
        """測試從 front matter 提取摘要"""

    def test_extract_headings(self):
        """測試標題提取"""

# tests/test_overview_generator.py
class TestOverviewGenerator:
    def test_generate_overview(self):
        """測試總覽生成"""

    def test_format_for_llm(self):
        """測試 LLM 格式化"""

# tests/test_llm_scorer.py
class TestLLMScorer:
    def test_parse_llm_response(self):
        """測試 LLM 回應解析"""

    def test_retry_mechanism(self):
        """測試重試機制"""
```

### 8.2 集成測試

```python
# tests/test_integration.py
class TestIntegration:
    def test_full_pipeline(self):
        """測試完整處理流程"""

    def test_error_recovery(self):
        """測試錯誤恢復"""

    def test_configuration_loading(self):
        """測試配置載入"""
```

### 8.3 測試數據

```
tests/
├── fixtures/
│   ├── sample_articles/          # 測試用 markdown 文件
│   ├── expected_outputs/         # 預期輸出結果
│   └── config_samples/           # 測試配置文件
└── mocks/                        # Mock 對象
```

## 9. 部署和運行

### 9.1 環境設置

```bash
# 1. 安裝依賴
pip install -r requirements.txt

# 2. 設置環境變數
cp .env.example .env
# 編輯 .env 文件，設置 OPENAI_API_KEY

# 3. 創建必要目錄
mkdir -p data/input data/output logs
```

### 9.2 運行命令

```bash
# 基本運行
python -m src.main data/input

# 僅提取結構，不調用 LLM
python -m src.main data/input --extract-only

# 生成 CSV 文件
python -m src.main data/input --generate-csv

# 詳細日誌
python -m src.main data/input --verbose

# 自定義配置
python -m src.main data/input --config my_config.yaml

# 指定領域（如果配置了多個領域）
python -m src.main data/input --domain crypto

# 組合使用：指定領域 + 生成 CSV + 詳細日誌
python -m src.main data/input --domain crypto --generate-csv --verbose
```

## 10. 性能考量和優化

### 10.1 記憶體管理
- 使用生成器處理大量文件
- 及時釋放不需要的對象
- 限制同時載入的文件數量

### 10.2 API 調用優化
- 單次調用處理所有文章
- 實施 token 使用量監控
- 合理的超時和重試設置

### 10.3 錯誤恢復
- 細粒度的錯誤處理
- 詳細的錯誤日誌
- 部分失敗不影響整體流程

---

**技術規格總結**：
- **模組化設計**：APICaller + LLMScorer 職責分離，StructureExtractor + OverviewGenerator 數據處理
- **配置驅動架構**：採用方案A設計，通過 YAML 配置文件動態載入模板，無需修改程式碼即可擴展新領域
- **MVP 專注**：目前專注加密貨幣領域，但架構支援未來擴展到其他領域
- **動態載入**：使用 Python importlib 實現模板的配置驅動動態載入
- **容錯能力**：分層錯誤處理（文件級、API級、系統級）+ 完整的配置驗證
- **監控支援**：Token 使用量、API 統計、處理成功率完整追蹤
- **CLI 友好**：支援領域切換、CSV 生成、詳細日誌等彈性選項
- **測試覆蓋**：模組單元測試 + 模板系統測試 + 集成測試策略
- **擴展性**：新領域只需新增模板文件 + 更新配置文件，零程式碼侵入