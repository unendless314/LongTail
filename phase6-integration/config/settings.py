# Phase 6 - 系統配置文件

import os
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

# 基礎路徑配置
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
INPUT_DIR = DATA_DIR / "input"
OUTPUT_DIR = DATA_DIR / "output"
CHECKPOINTS_DIR = DATA_DIR / "checkpoints"
LOGS_DIR = DATA_DIR / "logs"

# 確保目錄存在
for dir_path in [DATA_DIR, INPUT_DIR, OUTPUT_DIR, CHECKPOINTS_DIR, LOGS_DIR]:
    dir_path.mkdir(exist_ok=True)

@dataclass
class AIConfig:
    """AI 相關配置"""
    openai_api_key: str
    model_layer1: str = "gpt-4o-mini"  # Layer 1 標題分析
    model_layer2: str = "gpt-4o-mini"  # Layer 2 深度分析  
    max_tokens_layer1: int = 1000      # Layer 1 最大 tokens
    max_tokens_layer2: int = 4000      # Layer 2 最大 tokens
    temperature: float = 0.1           # 低隨機性，確保一致結果
    request_timeout: int = 30          # API 請求超時時間
    max_retries: int = 3              # 失敗重試次數

@dataclass 
class CrawlerConfig:
    """爬蟲相關配置"""
    enable_crawl4ai: bool = True       # 是否啟用 Crawl4AI
    enable_mcp: bool = False           # 是否啟用 MCP 協議
    user_agents: list = None           # User-Agent 列表
    request_delay: float = 1.0         # 請求間隔（秒）
    timeout: int = 30                  # 請求超時時間
    max_content_length: int = 50000    # 內容最大長度
    retry_attempts: int = 3            # 重試次數
    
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
    supported_formats: list = None     # 支援的格式
    include_metadata: bool = True      # 是否包含元數據
    
    def __post_init__(self):
        if self.supported_formats is None:
            self.supported_formats = ["csv", "json", "jsonl"]

class Settings:
    """全域設定類"""
    
    def __init__(self):
        # 從環境變數載入 API 金鑰
        openai_key = os.getenv('OPENAI_API_KEY')
        if not openai_key:
            raise ValueError("請設定 OPENAI_API_KEY 環境變數")
            
        # 初始化各項配置
        self.ai = AIConfig(openai_api_key=openai_key)
        self.crawler = CrawlerConfig()
        self.processing = ProcessingConfig()
        self.output = OutputConfig()
        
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
    
    def get_output_path(self, filename: str, format_type: str = None) -> Path:
        """生成輸出文件路徑"""
        if format_type is None:
            format_type = self.output.default_format
        
        if not filename.endswith(f'.{format_type}'):
            filename = f"{filename}.{format_type}"
            
        return self.paths['output_dir'] / filename

# 全域設定實例
try:
    settings = Settings()
except ValueError as e:
    print(f"配置錯誤: {e}")
    print("請確保已設定 OPENAI_API_KEY 環境變數")
    settings = None