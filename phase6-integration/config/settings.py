# Phase 6 - 系統配置文件

import os
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, List
from dotenv import load_dotenv

# 基礎路徑配置
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
INPUT_DIR = DATA_DIR / "input"
OUTPUT_DIR = DATA_DIR / "output"
CHECKPOINTS_DIR = DATA_DIR / "checkpoints"
LOGS_DIR = DATA_DIR / "logs"


def ensure_directories() -> None:
    """確保所需目錄存在。應由應用程式入口調用。"""
    for dir_path in [DATA_DIR, INPUT_DIR, OUTPUT_DIR, CHECKPOINTS_DIR, LOGS_DIR]:
        dir_path.mkdir(exist_ok=True)


def _load_env_config() -> dict:
    """載入環境變數配置"""
    # 載入 .env 文件
    load_dotenv()
    
    # 獲取必需的 API 金鑰
    openai_key = os.getenv('OPENAI_API_KEY')
    if not openai_key:
        raise ValueError(
            "需要 OPENAI_API_KEY。請：\n"
            "1. 建立 .env 文件 (cp .env.example .env)\n"
            "2. 在 .env 中設定 OPENAI_API_KEY=your_key_here"
        )
    
    return {
        'openai_api_key': openai_key,
        'model_layer1': os.getenv('OPENAI_MODEL_LAYER1', 'gpt-5-mini'),
        'model_layer2': os.getenv('OPENAI_MODEL_LAYER2', 'gpt-5-mini'), 
        'max_budget_usd': float(os.getenv('MAX_BUDGET_USD', '50.0')),
        'layer1_threshold': int(os.getenv('LAYER1_THRESHOLD', '7')),
        'batch_size_layer1': int(os.getenv('BATCH_SIZE_LAYER1', '50')),
        'batch_size_layer2': int(os.getenv('BATCH_SIZE_LAYER2', '10')),
        'request_delay': float(os.getenv('REQUEST_DELAY', '1.0')),
        'max_content_length': int(os.getenv('MAX_CONTENT_LENGTH', '50000')),
        'concurrent_requests': int(os.getenv('CONCURRENT_REQUESTS', '3')),
        'checkpoint_interval': int(os.getenv('CHECKPOINT_INTERVAL', '100')),
        'enable_crawl4ai': os.getenv('ENABLE_CRAWL4AI', 'true').lower() == 'true',
        'enable_mcp': os.getenv('ENABLE_MCP', 'false').lower() == 'true',
        'enable_playwright': os.getenv('ENABLE_PLAYWRIGHT', 'true').lower() == 'true',
        'respect_robots_txt': os.getenv('RESPECT_ROBOTS_TXT', 'true').lower() == 'true',
        'enable_cache': os.getenv('ENABLE_CACHE', 'true').lower() == 'true',
        'cache_ttl_hours': int(os.getenv('CACHE_TTL_HOURS', '24')),
        'cache_max_size_mb': int(os.getenv('CACHE_MAX_SIZE_MB', '500')),
        'cache_cleanup_interval': int(os.getenv('CACHE_CLEANUP_INTERVAL', '6')),
        'default_output_format': os.getenv('DEFAULT_OUTPUT_FORMAT', 'csv'),
        'include_metadata': os.getenv('INCLUDE_METADATA', 'true').lower() == 'true'
    }


@dataclass
class AIConfig:
    """人工智能相關配置"""
    openai_api_key: str
    model_layer1: str = "gpt-5-mini"  # Layer 1 標題分析
    model_layer2: str = "gpt-5-mini"  # Layer 2 深度分析  
    max_tokens_layer1: int = 1000      # Layer 1 最大 tokens
    max_tokens_layer2: int = 4000      # Layer 2 最大 tokens
    temperature: float = 0.1           # 低隨機性，確保一致結果
    request_timeout: int = 30          # API 請求超時時間
    max_retries: int = 3              # 失敗重試次數


@dataclass 
class CrawlerConfig:
    """爬蟲相關配置"""
    enable_crawl4ai: bool = True       # 是否啟用 Crawl4AI
    enable_mcp: bool = False           # 是否啟用 MCP 協定
    enable_playwright: bool = True     # 是否啟用 Playwright 作為終極 fallback
    user_agents: Optional[List[str]] = None  # User-Agent 列表
    request_delay: float = 1.0         # 請求間隔（秒）
    timeout: int = 30                  # 請求超時時間
    max_content_length: int = 50000    # 內容最大長度
    retry_attempts: int = 3            # 重試次數
    
    # 合規性控制
    respect_robots_txt: bool = True    # 是否檢查 robots.txt
    domain_rate_limits: Optional[dict] = None  # 特定域名速率限制
    
    # 快取和去重
    enable_cache: bool = True          # 啟用內容快取
    cache_directory: str = "data/cache"  # 快取目錄
    cache_ttl_hours: int = 24          # 快取保留時間（小時）
    cache_max_size_mb: int = 500       # 快取最大容量（MB）
    cache_cleanup_interval: int = 6    # 清理間隔（小時）
    respect_etag: bool = True          # 尊重 ETag 頭
    respect_last_modified: bool = True # 尊重 Last-Modified 頭
    
    def __post_init__(self):
        if self.user_agents is None:
            self.user_agents = [
                'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
            ]


@dataclass
class ProcessingConfig:
    """處理流程配置"""
    batch_size_layer1: int = 50        # Layer 1 批次大小
    batch_size_layer2: int = 10        # Layer 2 批次大小  
    layer1_threshold: int = 7          # Layer 1 篩選閾值
    concurrent_requests: int = 3       # 並發請求數量
    checkpoint_interval: int = 100     # 檢查點間隔
    max_budget_usd: float = 50.0       # 最大預算（美元）


@dataclass
class OutputConfig:
    """輸出格式配置"""
    default_format: str = "csv"        # 預設輸出格式
    supported_formats: Optional[List[str]] = None  # 支持的格式
    include_metadata: bool = True      # 是否包含元數據
    
    def __post_init__(self):
        if self.supported_formats is None:
            self.supported_formats = ["csv", "json", "jsonl"]


class Settings:
    """全域設定類。使用 get_settings() 獲取實例。"""
    
    def __init__(self):
        env_config = _load_env_config()
        
        # 初始化各項配置
        self.ai = AIConfig(
            openai_api_key=env_config['openai_api_key'],
            model_layer1=env_config['model_layer1'],
            model_layer2=env_config['model_layer2']
        )
        
        self.crawler = CrawlerConfig(
            enable_crawl4ai=env_config['enable_crawl4ai'],
            enable_mcp=env_config['enable_mcp'],
            enable_playwright=env_config['enable_playwright'],
            request_delay=env_config['request_delay'],
            max_content_length=env_config['max_content_length'],
            respect_robots_txt=env_config['respect_robots_txt'],
            enable_cache=env_config['enable_cache'],
            cache_ttl_hours=env_config['cache_ttl_hours'],
            cache_max_size_mb=env_config['cache_max_size_mb'],
            cache_cleanup_interval=env_config['cache_cleanup_interval']
        )
        
        self.processing = ProcessingConfig(
            batch_size_layer1=env_config['batch_size_layer1'],
            batch_size_layer2=env_config['batch_size_layer2'],
            layer1_threshold=env_config['layer1_threshold'],
            concurrent_requests=env_config['concurrent_requests'],
            checkpoint_interval=env_config['checkpoint_interval'],
            max_budget_usd=env_config['max_budget_usd']
        )
        
        self.output = OutputConfig(
            default_format=env_config['default_output_format'],
            include_metadata=env_config['include_metadata']
        )
        
        # 路徑配置
        self.paths = {
            'project_root': PROJECT_ROOT,
            'data_dir': DATA_DIR,
            'input_dir': INPUT_DIR,
            'output_dir': OUTPUT_DIR,
            'checkpoints_dir': CHECKPOINTS_DIR,
            'logs_dir': LOGS_DIR,
            'prompts_dir': PROJECT_ROOT / "config" / "prompts"
        }
    
    def get_prompt_path(self, prompt_name: str) -> Path:
        """獲取提示詞文件路徑"""
        return self.paths['prompts_dir'] / f"{prompt_name}.txt"
    
    def update_budget(self, new_budget: float):
        """更新預算限制"""
        self.processing.max_budget_usd = new_budget
    
    def get_output_path(self, filename: str, format_type: Optional[str] = None) -> Path:
        """生成輸出文件路徑"""
        if format_type is None:
            format_type = self.output.default_format
        
        if not filename.endswith(f'.{format_type}'):
            filename = f"{filename}.{format_type}"
            
        return self.paths['output_dir'] / filename


# 延遲載入的全域設定
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """獲取全域設定實例（延遲載入，緩存單例）"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


# === CLI 需要的配置常量 ===

# 批量處理模式配置
PROCESSING_MODES = {
    'economy': {
        'batch_size': 50, 
        'precision': 'medium', 
        'cost_target': 'minimal',
        'description': '最大批量，最低成本，中等精度'
    },
    'balanced': {
        'batch_size': 20, 
        'precision': 'high', 
        'cost_target': 'optimal',
        'description': '平衡批量，最佳性價比'
    },  
    'precision': {
        'batch_size': 1, 
        'precision': 'ultra', 
        'cost_target': 'maximum',
        'description': '逐篇處理，最高精度，最高成本'
    }
}

# 預設處理模式
DEFAULT_PROCESSING_MODE = 'balanced'

# 成本控制配置
COST_CONFIG = {
    'budget_limit': 50.0,    # 美元預算上限
    'cost_per_1k_tokens': 0.0003,  # gpt-5-mini 均價
    'alert_threshold': 0.8,  # 80% 預算時告警
    'auto_stop': True,       # 超預算自動停止
}

# 日誌配置
LOGGING_CONFIG = {
    'level': 'INFO',         # DEBUG, INFO, WARNING, ERROR
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'file': 'logs/phase6.log',
    'max_size': '10MB',      # 日誌輪轉大小
    'backup_count': 5,       # 保留日誌檔案數
}

# 輸出配置
OUTPUT_CONFIG = {
    'formats': ['csv', 'json', 'jsonl'],  # 支援的輸出格式
    'default_format': 'csv',              # 預設格式
    'output_dir': 'data/output/',         # 輸出目錄
    'filename_pattern': 'projects_{timestamp}.{format}',  # 檔名格式
}