# Phase 14 程式碼模組架構設計

## 1. 專案結構概覽

```
phase14-ai-content-extraction/
├── main.py                           # 主程式入口
├── requirements.txt                  # Python 依賴
├── .env.example                     # 環境變數範例
├── src/                             # 核心程式碼
│   ├── config_manager.py            # YAML 配置載入和管理
│   ├── logging_utils.py             # 統一日誌初始化和配置管理
│   ├── url_loader.py                # SQLite 查詢和 URLRecord 資料結構
│   ├── gemini_client.py             # Gemini API 調用和 ContentResult 資料結構
│   ├── content_processor.py         # 主要處理邏輯
│   ├── error_logger.py              # 月度錯誤日誌
│   ├── utils.py                     # 檔案命名工具
├── config/                          # 配置檔案
│   ├── settings.yaml                # 主配置文件（查詢條件、API 設定等）
│   ├── custom_settings.yaml         # 用戶自訂配置（可選）
│   └── prompts/                     # 提示詞目錄
│       ├── default.txt              # 預設提示詞模板
│       └── custom.txt               # 用戶自訂提示詞（可選）
├── data/output/                     # 輸出資料
│   ├── markdown/                    # YAML+Markdown 檔案
│   │   ├── 001_Bitcoin_breaks_100K.md
│   │   └── ...
│   └── logs/                        # 月度錯誤日誌
│       ├── 2025-01-errors.log
│       └── ...
└── docs/                           # 技術文檔
    ├── PRD.md
    ├── DATA_FLOW_DESIGN.md
    └── MODULE_ARCHITECTURE.md
```

## 2. 詳細模組設計

### 2.1 配置管理 (config_manager.py)
**職責**: 分層載入配置（.env + YAML），合併環境變數和業務設定

### 2.2 統一日誌系統 (logging_utils.py)
**職責**: 統一日誌初始化、配置管理和模組級日誌器提供

```python
def setup_phase14_logging(config_manager, enable_file_logging=False, console_level='INFO'):
    """Phase 14 專用的日誌初始化函數"""
    # 從 ConfigManager 獲取日誌配置
    logging_config = config_manager.get_logging_config()

    # 設置根日誌器和處理器
    # 支援控制台和檔案輸出
    # 支援不同模組的日誌等級配置

def get_logger(name: str) -> logging.Logger:
    """獲取模組日誌器（推薦使用方式）"""
    return logging.getLogger(name)

# 使用範例（main 程式）:
config_manager = ConfigManager("config/settings.yaml")
setup_phase14_logging(config_manager, enable_file_logging=True)
logger = get_logger(__name__)
```

**核心特色**:
- **統一初始化**: 所有模組在主程式統一初始化後使用
- **配置化管理**: 支援 YAML 配置檔案中的日誌等級設定
- **模組級控制**: 不同模組可設定不同的日誌等級
- **檔案日誌選項**: 可選的檔案日誌輸出功能

```python
class ConfigManager:
    def __init__(self, config_path="config/settings.yaml"):
        # 載入環境變數（敏感資訊）
        load_dotenv()

        # 載入 YAML 配置（業務設定）
        self.yaml_config = self._load_yaml_config(config_path)

        # 合併配置
        self.config = self._merge_config()

    def _load_yaml_config(self, path: str) -> dict:
        """載入 YAML 業務配置"""
        with open(path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def _merge_config(self) -> dict:
        """合併環境變數和 YAML 配置"""
        return {
            'database': {
                'path': os.getenv('DB_PATH', '../phase8-smart-screening/data/index.db')
            },
            'gemini': {
                'api_key': os.getenv('GEMINI_API_KEY'),  # 來自 .env
                **self.yaml_config['gemini']  # 其他設定來自 YAML
            },
            **self.yaml_config  # query, output, processing 等
        }

    def get_query_filters(self) -> dict:
        """取得動態查詢條件"""
        return self.config['query']

    def get_gemini_config(self) -> dict:
        """取得 Gemini API 配置"""
        return self.config['gemini']
```

### 2.3 URL 載入器 (url_loader.py)
**職責**: 動態 SQL 查詢和 URL 載入，包含 URLRecord 資料結構、URL 格式驗證和檔案類型過濾

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List

@dataclass
class URLRecord:
    """Phase 8 資料庫記錄（直接對應 SQLite 欄位）"""
    id: int
    url: str
    title: str
    published: Optional[datetime]    # 篩選用：發布時間
    result: str                      # 篩選用：relevant/irrelevant/uncertain/error
    confidence: str                  # 篩選用：high/medium/low/unknown

class URLLoader:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def load_urls(self, query_config: dict) -> List[URLRecord]:
        """根據配置動態生成 SQL 查詢，並進行 URL 格式驗證和檔案類型過濾"""

    def _validate_url_type(self, url: str) -> tuple[bool, str]:
        """驗證 URL 檔案類型，過濾不支援的檔案"""
        # 不支援的檔案類型：音檔、視頻、壓縮檔等
        UNSUPPORTED_EXTENSIONS = ['.mp3', '.mp4', '.wav', '.avi', '.mov', '.zip', '.rar', '.exe', ...]
```

### 2.4 Gemini 客戶端 (gemini_client.py)
**職責**: Gemini API 調用、提示詞載入、YAML 格式驗證，包含 ContentResult 資料結構

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class ContentResult:
    """處理結果（極簡）"""
    url_id: int                              # 對應 Phase 8 記錄 ID
    success: bool                            # 處理是否成功
    content: str                             # YAML frontmatter + Markdown 內容
    error_message: Optional[str] = None      # 失敗時的錯誤訊息

class GeminiClient:
    def __init__(self, config: dict):
        self.api_key = config['api_key']
        self.model = config['model']
        self.timeout = config['timeout']
        self.max_retries = config['max_retries']
        self.prompt = self._load_prompt(config['prompt_file'])

    def _load_prompt(self, prompt_file: str) -> str:
        """從配置指定的文件載入提示詞"""
        with open(prompt_file, 'r', encoding='utf-8') as f:
            return f.read()

    async def extract_content(self, url: str) -> ContentResult:
        """使用載入的提示詞抓取並清洗網頁內容"""

    def _validate_yaml_format(self, ai_response: str) -> tuple[bool, dict, str]:
        """使用 python-frontmatter 解析，只驗證格式正確性"""
        try:
            import frontmatter
            post = frontmatter.loads(ai_response)

            # 檢查是否有 frontmatter
            if not post.metadata:
                return False, {}, "No YAML frontmatter found"

            return True, post.metadata, post.content

        except Exception as e:
            return False, {}, f"Frontmatter parsing error: {str(e)}"

    def _handle_api_error(self, error: Exception) -> str:
        """將 API 錯誤轉換為錯誤訊息字串"""
```

### 2.5 內容處理器 (content_processor.py)
**職責**: 主要處理邏輯和檔案輸出

```python
class ContentProcessor:
    def __init__(self, gemini_client: GeminiClient, output_config: dict)

    async def process_url(self, url_record: URLRecord) -> ContentResult:
        """處理單一 URL：API 調用 + 檔案輸出"""

    def _save_markdown(self, url_id: int, title: str, content: str) -> str:
        """保存 Markdown 檔案，返回檔案路徑"""

    def _sanitize_filename(self, title: str) -> str:
        """處理檔案系統不允許的字元"""
```

### 2.6 錯誤日誌器 (error_logger.py)
**職責**: 月度錯誤日誌管理

```python
class ErrorLogger:
    def __init__(self, logs_dir: str = "data/output/logs")

    def log_error(self, url_id: int, error_type: str, url: str, message: str):
        """寫入月度錯誤日誌"""
        # 格式: 2025-01-15T14:30:22Z | URL_ID:1247 | API_TIMEOUT | https://... | message

    def _get_monthly_log_path(self) -> str:
        """取得當月日誌檔案路徑 (YYYY-MM-errors.log)"""
```

### 2.7 工具函數 (utils.py)
**職責**: 檔案命名和字元處理

```python
def sanitize_filename(title: str) -> str:
    """處理檔案系統不允許的字元，替換為底線"""

def create_filename(url_id: int, title: str) -> str:
    """生成檔案名: {url_id}_{title}.md"""
```

## 3. 主程式架構 (main.py)

```python
async def main():
    """極簡主程式"""

    # 解析參數
    args = parse_arguments()

    # 載入配置
    config_manager = ConfigManager(config_path=args.config or "config/settings.yaml")

    # 統一初始化日誌系統（關鍵步驟）
    setup_phase14_logging(
        config_manager=config_manager,
        enable_file_logging=args.enable_file_logging,
        console_level=args.log_level or 'INFO'
    )

    # 現在可以安全地使用日誌器
    logger = get_logger(__name__)

    # 初始化組件
    url_loader = URLLoader(db_path=config_manager.config['database']['path'])
    gemini_client = GeminiClient(config=config_manager.get_gemini_config())
    content_processor = ContentProcessor(gemini_client, output_config=config_manager.config['output'])
    error_logger = ErrorLogger(logs_dir=config_manager.config['output']['logs_dir'])

    # 一次性載入所有符合條件的 URL（資料庫僅查詢一次）
    urls = url_loader.load_urls(query_config=config_manager.get_query_filters())
    print(f"Loaded {len(urls)} URLs from database")

    # 逐一處理 API 調用
    import time
    start_time = time.time()
    success_count = 0
    for i, url_record in enumerate(urls, 1):
        try:
            print(f"Processing {i}/{len(urls)} - {url_record.id}: {url_record.title[:50]}...", end=" ")
            result = await content_processor.process_url(url_record)

            if result.success:
                print("✓")
                success_count += 1
            else:
                print("✗", f"({result.error_message})")
                error_logger.log_error(url_record.id, "PROCESSING_FAILED", url_record.url, result.error_message)

        except Exception as e:
            print("✗", f"({str(e)})")
            error_logger.log_error(url_record.id, "UNEXPECTED_ERROR", url_record.url, str(e))

    # 計算統計資料
    end_time = time.time()
    total_time = end_time - start_time
    failed_count = len(urls) - success_count
    success_rate = (success_count / len(urls)) * 100 if urls else 0
    avg_time = total_time / len(urls) if urls else 0

    print(f"\nCompleted: {success_count} success, {failed_count} failed ({success_rate:.1f}% success rate)")
    print(f"Total time: {total_time:.1f}s, Average: {avg_time:.1f}s per URL")

if __name__ == "__main__":
    asyncio.run(main())
```

## 4. 模組依賴關係

```
main.py
├── config_manager.py (YAML 配置管理)
├── logging_utils.py (統一日誌初始化)
├── url_loader.py (SQLite 查詢 + URLRecord 資料結構)
├── content_processor.py (主要處理邏輯)
│   ├── gemini_client.py (API 調用 + ContentResult 資料結構)
│   └── utils.py (檔案命名)
└── error_logger.py (月度錯誤日誌)
```

## 5. 設計原則

這個進化版架構設計確保了：
- **單一職責**: 每個模組專注特定功能
- **統一日誌**: logging_utils 提供一致的日誌管理
- **低複雜度**: 避免過度工程化，保持簡潔
- **直接依賴**: 不使用複雜的抽象層
- **快速實作**: 符合迭代實驗的快速驗證需求
- **可維護性**: 模組化設計便於測試和擴展

**核心理念**: 用 AI 原生能力取代複雜技術棧，專注於結果而非過程。