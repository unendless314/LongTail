# Phase 18 技術規格文檔 (Tech Spec)

## 1. 系統架構設計

### 1.1 整體架構圖
```
輸入層                    處理層                     輸出層
┌─────────────────┐     ┌─────────────────┐      ┌──────────────────┐
│  Markdown 文章   │────▶│  ConfigManager   │      │  檔案輸出管理     │
│                │     │                 │      │                 │
│ 2370_xStocks... │     │  PlatformRouter  │      │  gemini/        │
└─────────────────┘     │                 │      │  chatgpt/       │
                        │ ┌─────────────┐ │      │                 │
                        │ │ Universal   │ │      │ 2370_Twitter.md │
                        │ │PlatformMaster│ │────▶│ 2370_LinkedIn.md│
                        │ │(動態配置)    │ │      │ 2370_IG.md      │
                        │ └─────────────┘ │      └──────────────────┘
                        │                 │
                        │  APIManager     │
                        │ ┌─────────────┐ │
                        │ │Gemini Client│ │
                        │ │ChatGPT Client│ │
                        │ └─────────────┘ │
                        └─────────────────┘
```

### 1.2 核心模組設計

#### 1.2.1 ConfigManager (配置管理)
```python
class ConfigManager:
    """統一配置管理器"""

    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
        self.validate_config()

    def get_api_config(self) -> Dict[str, Any]:
        """取得 API 配置"""
        return self.config['apis']

    def get_platform_config(self) -> Dict[str, Any]:
        """取得平台配置"""
        return self.config['platforms']

    def get_input_config(self) -> Dict[str, Any]:
        """取得輸入配置"""
        return self.config['input']

    def get_gemini_config(self) -> Dict[str, Any]:
        """取得 Gemini API 配置"""
        return self.config['apis']['gemini']

    def get_chatgpt_config(self) -> Dict[str, Any]:
        """取得 ChatGPT API 配置"""
        return self.config['apis']['chatgpt']

    def get_output_config(self) -> Dict[str, Any]:
        """取得輸出配置"""
        return self.config['output']

    def get_logging_config(self) -> Dict[str, Any]:
        """取得日誌配置"""
        return self.config['logging']

    def validate_config(self) -> bool:
        """驗證配置完整性"""

```

#### 1.2.2 PlatformRouter (平台路由)
```python
class PlatformRouter:
    """平台處理路由器"""

    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager
        self.api_manager = APIManager(config_manager)

    async def process_article(self, article_content: str, article_id: str) -> List[ProcessResult]:
        """處理文章並生成多平台內容"""
        platform_config = self.config_manager.get_platform_config()
        api_config = self.config_manager.get_api_config()
        results = []

        # 取得啟用的 API 提供者
        enabled_providers = []
        if api_config.get('gemini', {}).get('enabled', False):
            enabled_providers.append('gemini')
        if api_config.get('chatgpt', {}).get('enabled', False):
            enabled_providers.append('chatgpt')

        if not enabled_providers:
            raise ConfigError("No API providers enabled")

        # 遍歷啟用的平台
        for platform_name, config in platform_config.items():
            if not config.get('enabled', False):
                continue  # 跳過未啟用的平台

            platform_master = self._create_platform_master(platform_name, config)
            prompt = platform_master.prepare_prompt(article_content)

            # 並行處理所有啟用的 API 提供者
            tasks = []
            for provider in enabled_providers:
                task = self.api_manager.call_api(provider, prompt)
                tasks.append((provider, task))

            # 並行執行所有 API 呼叫
            try:
                responses = await asyncio.gather(*[task for _, task in tasks], return_exceptions=True)

                for (provider, _), response in zip(tasks, responses):
                    if isinstance(response, Exception):
                        logging.error(f"Failed to process {platform_name} with {provider}: {response}")
                        continue

                    if response.success:
                        result = ProcessResult(
                            article_id=article_id,
                            platform=platform_name,  # 直接使用 platform key
                            provider=provider,
                            content=response.content,
                            token_usage=response.token_usage,
                            file_path="",  # 將由 OutputManager 設定
                            timestamp=datetime.now()
                        )
                        results.append(result)
            except Exception as e:
                logging.error(f"Failed to process platform {platform_name}: {e}")

        return results

    def _create_platform_master(self, platform_name: str, config: Dict[str, Any]):
        """根據配置動態創建平台處理器"""
        from src.platform_masters import UniversalPlatformMaster

        try:
            return UniversalPlatformMaster(platform_name, config)
        except Exception as e:
            raise PlatformError(f"Failed to create platform master for {platform_name}: {e}")
```

#### 1.2.3 APIManager (API 管理)
```python
class APIManager:
    """API 調用管理器"""

    def __init__(self, config_manager: ConfigManager):
        self.gemini_client = GeminiClient(config_manager.get_gemini_config())
        self.chatgpt_client = ChatGPTClient(config_manager.get_chatgpt_config())

    async def call_api(self, provider: str, prompt: str) -> APIResponse:
        """統一 API 調用接口"""

    def get_enabled_providers(self) -> List[str]:
        """取得已啟用的 API 提供者"""
```

## 2. 資料結構定義

### 2.1 核心資料類別
```python
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging
import asyncio

@dataclass
class ArticleInput:
    """輸入文章數據結構"""
    id: str                 # 文章 ID (如 "2370")
    title: str             # 文章標題
    content: str           # Markdown 內容
    file_path: str         # 原始檔案路徑

@dataclass
class TokenUsage:
    """Token 使用統計"""
    input_tokens: int
    output_tokens: int
    total_tokens: int

@dataclass
class APIResponse:
    """API 回應統一格式"""
    provider: str          # "gemini" or "chatgpt"
    success: bool
    content: str
    token_usage: TokenUsage
    error_message: Optional[str] = None
    processing_time: float = 0.0

@dataclass
class ProcessResult:
    """單一平台處理結果"""
    article_id: str
    platform: str          # "Twitter", "LinkedIn", "IG"
    provider: str          # "gemini" or "chatgpt"
    content: str           # 生成的內容
    token_usage: TokenUsage
    file_path: str         # 輸出檔案路徑
    timestamp: datetime
```

### 2.2 配置結構
```yaml
# config/settings.yaml
apis:
  gemini:
    enabled: true
    model: "gemini-2.5-flash"
    timeout: 120
    max_retries: 3
    # API key 從環境變數 GEMINI_API_KEY 讀取
  chatgpt:
    enabled: true
    model: "gpt-5-mini"
    timeout: 120
    max_retries: 3
    web_search_enabled: true  # 啟用 Web Search tool
    # API key 從環境變數 OPENAI_API_KEY 讀取

platforms:
  Twitter:
    system_prompt_file: "prompts/twitter_master.txt"
    enabled: true          # 可單獨開關
  LinkedIn:
    system_prompt_file: "prompts/linkedin_master.txt"
    enabled: false         # 可單獨開關，避免不必要的 API 調用
  IG:
    system_prompt_file: "prompts/ig_master.txt"
    enabled: false         # 可單獨開關，專注單一平台迭代開發

input:
  folder_path: "data/input"  # 輸入資料夾路徑

output:
  base_path: "data/output"
  file_format: "{article_id}_{platform}.md"

logging:
  level: "INFO"
  file_enabled: true
  file_path: "logs/phase18.log"
```

## 3. API 客戶端設計

### 3.1 Gemini 客戶端
```python
class GeminiClient:
    """Gemini API 客戶端"""

    def __init__(self, config: Dict[str, Any]):
        self.model_name = config['model']
        self.timeout = config['timeout']
        self.max_retries = config['max_retries']
        self.api_key = self._get_api_key_from_env("GEMINI_API_KEY")
        self._init_client()

    async def generate_content(self, prompt: str) -> APIResponse:
        """生成內容並返回統一格式"""
        # 實現重試機制和錯誤處理

    def _extract_token_usage(self, response) -> TokenUsage:
        """從 usage_metadata 提取 token 統計"""
        return TokenUsage(
            input_tokens=response.usage_metadata.prompt_token_count,
            output_tokens=response.usage_metadata.candidates_token_count,
            total_tokens=response.usage_metadata.total_token_count
        )

    def _get_api_key_from_env(self, env_name: str) -> str:
        """從環境變數獲取 API Key"""
        import os
        api_key = os.getenv(env_name)
        if not api_key:
            raise ConfigError(f"Environment variable {env_name} not set")
        return api_key
```

### 3.2 ChatGPT 客戶端
```python
class ChatGPTClient:
    """ChatGPT API 客戶端"""

    def __init__(self, config: Dict[str, Any]):
        self.model_name = config['model']
        self.timeout = config['timeout']
        self.max_retries = config['max_retries']
        self.web_search_enabled = config.get('web_search_enabled', True)
        self.api_key = self._get_api_key_from_env("OPENAI_API_KEY")
        self._init_client()

    async def generate_content(self, prompt: str) -> APIResponse:
        """生成內容並返回統一格式"""
        # 配置 Web Search tool (如果啟用)
        tools = []
        if self.web_search_enabled:
            tools.append({
                "type": "web_search",
                "web_search": {"max_results": 5}
            })

        # 實現重試機制和錯誤處理

    def _extract_token_usage(self, response) -> TokenUsage:
        """從 usage 提取 token 統計"""
        return TokenUsage(
            input_tokens=response.usage.prompt_tokens,
            output_tokens=response.usage.completion_tokens,
            total_tokens=response.usage.total_tokens
        )

    def _get_api_key_from_env(self, env_name: str) -> str:
        """從環境變數獲取 API Key"""
        import os
        api_key = os.getenv(env_name)
        if not api_key:
            raise ConfigError(f"Environment variable {env_name} not set")
        return api_key
```

## 4. Platform Master 設計

### 4.1 通用平台處理器
```python
class UniversalPlatformMaster:
    """通用平台處理器 - 支援任意平台的動態配置"""

    def __init__(self, platform_name: str, config: Dict[str, Any]):
        self.platform_name = platform_name
        self.prompt_template = self._load_prompt(config['system_prompt_file'])
        self.enabled = config.get('enabled', True)

    def prepare_prompt(self, article_content: str) -> str:
        """準備平台 prompt - 直接使用載入的 prompt 模板"""
        return self.prompt_template.format(article_content=article_content)

    def _load_prompt(self, prompt_file: str) -> str:
        """載入 system prompt 檔案"""
        import os

        if not os.path.exists(prompt_file):
            raise FileNotFoundError(f"Prompt file not found: {prompt_file}")

        with open(prompt_file, 'r', encoding='utf-8') as f:
            return f.read()

    def get_output_filename(self, article_id: str) -> str:
        """生成輸出檔名"""
        return f"{article_id}_{self.platform_name}.md"
```

### 4.2 平台擴展方式
新增平台只需要：
1. **在 `config/settings.yaml` 中添加平台配置**
2. **創建對應的 prompt 檔案**

無需修改任何程式碼。

**範例：新增 YouTube 平台**
```yaml
# config/settings.yaml
platforms:
  YT:
    system_prompt_file: "prompts/youtube_master.txt"
    enabled: true
```

```txt
# prompts/youtube_master.txt
你是 YoutubeMaster，專精 YouTube 短視頻腳本創作...
{article_content}
```

## 5. 檔案輸出管理

### 5.1 輸出管理器
```python
class OutputManager:
    """檔案輸出管理器"""

    def __init__(self, config_manager: ConfigManager):
        self.base_path = config_manager.get_output_config()['base_path']
        self.api_config = config_manager.get_api_config()
        self._ensure_directories()

    def save_result(self, result: ProcessResult) -> str:
        """儲存處理結果到檔案"""
        file_path = self._get_file_path(result)
        content = self._format_content(result)

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return file_path

    def _get_file_path(self, result: ProcessResult) -> str:
        """生成完整檔案路徑"""
        return os.path.join(
            self.base_path,
            result.provider,
            f"{result.article_id}_{result.platform}.md"
        )

    def _ensure_directories(self):
        """確保輸出目錄存在"""
        import os

        # 創建基礎輸出目錄
        os.makedirs(self.base_path, exist_ok=True)

        # 為每個啟用的 API 提供者創建子目錄
        for provider_name, provider_config in self.api_config.items():
            if provider_config.get('enabled', False):
                provider_dir = os.path.join(self.base_path, provider_name)
                os.makedirs(provider_dir, exist_ok=True)

    def _format_content(self, result: ProcessResult) -> str:
        """格式化輸出內容"""
        return f"""# 社群內容生成結果
> 生成模型：{result.provider}
> Token 使用：輸入 {result.token_usage.input_tokens:,} / 輸出 {result.token_usage.output_tokens:,}

{result.content}"""
```

## 6. 錯誤處理策略

### 6.1 錯誤分類
```python
class Phase18Error(Exception):
    """Phase 18 基礎異常類別"""
    pass

class ConfigError(Phase18Error):
    """配置錯誤"""
    pass

class APIError(Phase18Error):
    """API 調用錯誤"""

    def __init__(self, provider: str, message: str, retryable: bool = False):
        self.provider = provider
        self.retryable = retryable
        super().__init__(message)

class PlatformError(Phase18Error):
    """平台處理錯誤"""
    pass

class OutputError(Phase18Error):
    """輸出錯誤"""
    pass
```

### 6.2 重試機制
```python
import asyncio
from typing import Callable, Any

async def retry_with_backoff(
    func: Callable,
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0
) -> Any:
    """指數退避重試機制"""

    for attempt in range(max_retries + 1):
        try:
            return await func()
        except APIError as e:
            if not e.retryable or attempt == max_retries:
                raise

            delay = min(base_delay * (2 ** attempt), max_delay)
            await asyncio.sleep(delay)

    raise APIError("", "Max retries exceeded")
```

## 7. 日誌系統

### 7.1 記錄內容規劃

#### 7.1.1 系統啟動和配置 (INFO)
```python
logger.info(f"Phase 18 started with config: {config_file}")
logger.info(f"Input folder: {input_folder}")
logger.info(f"Enabled APIs: {enabled_apis}")
logger.info(f"Enabled platforms: {enabled_platforms}")
logger.info(f"Found {file_count} files to process")
```

#### 7.1.2 檔案處理過程 (INFO/DEBUG)
```python
# 檔案層級 - INFO
logger.info(f"Processing file {idx}/{total}: {filename}")
logger.info(f"Article ID extracted: {article_id}")

# API 調用 - DEBUG
logger.debug(f"Calling {api_provider} for {platform} content generation")
```

#### 7.1.3 API 調用統計 (INFO)
```python
logger.info(f"API call completed - Provider: {provider}, Platform: {platform}")
logger.info(f"Token usage - Input: {input_tokens:,}, Output: {output_tokens:,}")
logger.info(f"Processing time: {duration:.2f}s")
```

#### 7.1.4 錯誤和重試 (WARNING/ERROR)
```python
# 重試警告
logger.warning(f"API call failed (attempt {attempt}/{max_retries}): {error_type}")
logger.warning(f"Retrying in {delay:.1f}s...")

# 最終失敗
logger.error(f"File processing failed after {max_retries} retries: {filename}")
logger.error(f"Error details: {error_message}")

# 系統錯誤
logger.error(f"Configuration error: {config_error}")
```

#### 7.1.5 批量處理總結 (INFO)
```python
logger.info(f"Batch processing completed")
logger.info(f"Files processed: {successful}/{total}")
logger.info(f"Total outputs generated: {output_count}")
logger.info(f"Total API calls: {api_calls}")
logger.info(f"Total tokens consumed: input={total_input:,}, output={total_output:,}")
```

### 7.2 日誌級別使用策略

#### INFO 級別 (正常使用)
- 系統啟動信息
- 檔案處理進度
- API 調用成功統計
- 批量處理總結

#### DEBUG 級別 (開發調試)
- 詳細的 API 請求內容
- 配置讀取詳情
- 檔案解析過程

#### WARNING 級別 (需要注意)
- API 調用失敗但會重試
- 配置項缺失但有預設值
- 檔案格式異常但可處理

#### ERROR 級別 (嚴重問題)
- API 調用最終失敗
- 檔案無法讀取
- 配置錯誤
- 系統異常

### 7.3 日誌配置
```python
import logging
from pathlib import Path

def setup_logging(config_manager: ConfigManager):
    """初始化日誌系統"""
    log_config = config_manager.get_logging_config()

    # 基礎配置
    logging.basicConfig(
        level=getattr(logging, log_config['level']),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # 檔案日誌 (建議只記錄 WARNING 以上)
    if log_config.get('file_enabled', False):
        file_handler = logging.FileHandler(log_config['file_path'])
        file_handler.setLevel(logging.WARNING)  # 檔案只記錄重要信息
        file_handler.setFormatter(
            logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        )
        logging.getLogger().addHandler(file_handler)

### 7.4 Token 使用追蹤
```python
class TokenTracker:
    """Token 使用追蹤器"""

    def __init__(self):
        self.api_calls = 0
        self.token_usage = {"input": 0, "output": 0}
        self.provider_stats = {}

    def log_api_call(self, provider: str, input_tokens: int, output_tokens: int):
        """記錄 API 調用和 token 使用"""
        self.api_calls += 1
        self.token_usage["input"] += input_tokens
        self.token_usage["output"] += output_tokens

        # 按提供者統計
        if provider not in self.provider_stats:
            self.provider_stats[provider] = {"calls": 0, "input": 0, "output": 0}

        self.provider_stats[provider]["calls"] += 1
        self.provider_stats[provider]["input"] += input_tokens
        self.provider_stats[provider]["output"] += output_tokens

        logger.info(f"API Call - Provider: {provider}, "
                   f"Tokens: {input_tokens:,}/{output_tokens:,}, "
                   f"Total calls: {self.api_calls}")

    def get_summary(self) -> str:
        """取得使用統計摘要"""
        total_tokens = self.token_usage["input"] + self.token_usage["output"]
        return (f"Total API calls: {self.api_calls}, "
                f"Total tokens: {total_tokens:,} "
                f"(input: {self.token_usage['input']:,}, "
                f"output: {self.token_usage['output']:,})")
```

## 8. 主程式進入點

### 8.1 CLI 介面
```python
# main.py
import argparse
import asyncio
from pathlib import Path

async def main():
    """主程式進入點"""
    parser = argparse.ArgumentParser(description="Phase 18 社群內容自動化生成")
    parser.add_argument("--config", default="config/settings.yaml", help="配置檔案路徑")
    parser.add_argument("--log-level", default="INFO", help="日誌級別")

    args = parser.parse_args()

    # 初始化系統
    config_manager = ConfigManager(args.config)
    setup_logging(config_manager)

    # 驗證配置
    if not validate_configuration(config_manager):
        return 1

    # 處理文章
    router = PlatformRouter(config_manager)
    output_manager = OutputManager(config_manager)

    try:
        # 從配置取得輸入資料夾路徑
        input_folder = config_manager.get_input_config()['folder_path']
        input_files = get_input_files(input_folder)

        if not input_files:
            print(f"No markdown files found in {input_folder}")
            return 1

        print(f"Found {len(input_files)} file(s) to process from {input_folder}")

        total_results = 0
        successful_files = 0

        # 批量處理
        for file_path in input_files:
            try:
                print(f"\nProcessing: {file_path}")
                article = load_article(file_path)
                results = await router.process_article(article.content, article.id)

                # 輸出結果
                for result in results:
                    output_path = output_manager.save_result(result)
                    print(f"  Generated: {output_path}")

                total_results += len(results)
                successful_files += 1
                print(f"  ✅ Success: {len(results)} outputs generated")

            except Exception as e:
                print(f"  ❌ Failed: {e}")
                logging.error(f"Failed to process {file_path}: {e}")

        print(f"\n📊 Summary:")
        print(f"  Files processed: {successful_files}/{len(input_files)}")
        print(f"  Total outputs: {total_results}")

        return 0 if successful_files > 0 else 1

    except Exception as e:
        logging.error(f"Processing failed: {e}")
        return 1

def get_input_files(input_folder: str) -> List[str]:
    """獲取要處理的檔案清單"""
    from pathlib import Path
    import glob

    path = Path(input_folder)

    if not path.is_dir():
        raise ValueError(f"Input folder does not exist: {input_folder}")

    # 資料夾：找所有 .md 檔案
    md_files = glob.glob(str(path / "*.md"))
    return sorted(md_files)  # 排序確保處理順序一致

def load_article(file_path: str) -> ArticleInput:
    """載入文章並解析 ID"""
    from pathlib import Path

    path = Path(file_path)

    # 從檔名解析 ID（假設格式：2370_title.md）
    filename = path.stem
    article_id = filename.split('_')[0] if '_' in filename else filename

    # 限制 ID 長度為 200 字元，避免檔名過長問題
    if len(article_id) > 200:
        article_id = article_id[:200]
        logging.warning(f"Article ID truncated to 200 chars: {article_id}")

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    return ArticleInput(
        id=article_id,
        title=filename,
        content=content,
        file_path=str(path)
    )

if __name__ == "__main__":
    exit(asyncio.run(main()))
```

## 9. 專案目錄結構

### 9.1 完整目錄架構
```
phase18-social-automation/
├── README.md                    # 專案說明
├── CLAUDE.md                   # Claude Code 指引
├── requirements.txt            # Python 依賴
├── main.py                     # 主程式進入點
├── .env.example               # 環境變數範本
├── .gitignore                 # Git 忽略檔案
│
├── docs/                      # 專案文檔
│   ├── PRD.md                 # 產品需求文檔
│   ├── TECH_SPEC.md          # 技術規格文檔
│   └── DESIGN_NOTES.md       # 設計筆記
│
├── src/                       # 核心程式碼
│   ├── __init__.py
│   ├── config_manager.py      # 配置管理器
│   ├── platform_router.py     # 平台路由器
│   ├── api_manager.py         # API 管理器
│   ├── platform_masters.py    # 通用平台處理器
│   ├── output_manager.py      # 輸出管理器
│   ├── exceptions.py          # 自定義異常
│   ├── data_models.py         # 資料結構定義
│   ├── logging_utils.py       # 日誌和 Token 追蹤工具
│   └── clients/               # API 客戶端
│       ├── __init__.py
│       ├── gemini_client.py   # Gemini API 客戶端
│       └── chatgpt_client.py  # ChatGPT API 客戶端
│
├── config/                    # 配置檔案
│   ├── settings.yaml          # 主要配置
│   ├── dev.yaml              # 開發環境配置
│   ├── test.yaml             # 測試環境配置
│   └── ab-test.yaml          # A/B 測試配置
│
├── prompts/                   # Platform Master 提示詞
│   ├── twitter_master.txt     # Twitter 平台提示詞
│   ├── linkedin_master.txt    # LinkedIn 平台提示詞
│   └── ig_master.txt         # Instagram 平台提示詞
│
├── data/                      # 資料目錄
│   ├── input/                # 輸入 Markdown 檔案
│   ├── output/               # 輸出結果
│   │   ├── gemini/           # Gemini API 結果
│   │   └── chatgpt/          # ChatGPT API 結果
│   └── test-input/           # 測試用輸入檔案
│
├── tests/                     # 測試檔案
│   ├── __init__.py
│   ├── test_config_manager.py
│   ├── test_platform_masters.py
│   ├── test_api_clients.py
│   ├── test_output_manager.py
│   └── fixtures/             # 測試資料
│       ├── sample_article.md
│       └── test_config.yaml
│
└── logs/                     # 日誌檔案
```

### 9.2 目錄職責說明

#### 核心程式模組 (`src/`)
- **config_manager.py**: 統一配置管理，支援多環境配置切換
- **platform_router.py**: 平台路由器，負責並行處理各平台內容生成
- **api_manager.py**: API 管理器，統一處理 Gemini 和 ChatGPT 調用
- **platform_masters.py**: 通用平台處理器，支援配置驅動的平台擴展
- **output_manager.py**: 輸出管理器，處理結果檔案的儲存和目錄管理
- **exceptions.py**: 自定義異常類別，提供統一的錯誤處理和重試機制
- **data_models.py**: 資料結構定義，包含 API 回應、處理結果等統一格式
- **logging_utils.py**: 日誌系統初始化和 Token 使用追蹤工具

#### API 客戶端 (`src/clients/`)
- **gemini_client.py**: Gemini API 封裝，包含重試機制和 token 統計
- **chatgpt_client.py**: ChatGPT API 封裝，支援 Web Search 功能

#### 配置管理 (`config/`)
- **settings.yaml**: 生產環境配置
- **dev.yaml**: 開發環境配置（單平台、單 API，降低成本）
- **ab-test.yaml**: A/B 測試配置（雙 API 對比）

#### 平台提示詞 (`prompts/`)
- 每個平台的專用 System Prompt 檔案
- 支援零程式碼新增平台（僅需配置 + prompt 檔案）

#### 資料管理 (`data/`)
- **input/**: 待處理的 Markdown 文章
- **output/**: 按 API 提供者分離的輸出結果
- **test-input/**: 開發和測試專用的輸入資料

### 10.1 測試範例
```python
# tests/test_platform_masters.py
import pytest
from src.platform_masters import UniversalPlatformMaster

class TestUniversalPlatformMaster:

    def test_prompt_preparation(self):
        """測試 prompt 準備"""
        config = {"system_prompt_file": "prompts/twitter_master.txt"}
        master = UniversalPlatformMaster("Twitter", config)

        article = "Sample article content"
        prompt = master.prepare_prompt(article)

        assert article in prompt

    def test_filename_generation(self):
        """測試檔名生成"""
        config = {"system_prompt_file": "prompts/twitter_master.txt"}
        master = UniversalPlatformMaster("Twitter", config)

        filename = master.get_output_filename("2370")
        assert filename == "2370_Twitter.md"
```

## 11. 部署和維護

### 11.1 依賴管理
```txt
# requirements.txt
google-generativeai>=0.3.0
openai>=1.0.0
pyyaml>=6.0
python-dotenv>=1.0.0
asyncio-throttle>=1.0.2
pytest>=7.0.0
pytest-asyncio>=0.21.0
```

### 11.2 環境變數配置
```bash
# .env (絕不要提交到 git)
GEMINI_API_KEY=your_gemini_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
```

```bash
# .env.example (可以提交到 git 作為範本)
GEMINI_API_KEY=your_gemini_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
```

**重要提醒**：
- `.env` 檔案必須加入 `.gitignore`
- 絕不要將 API key 寫在 yaml 或任何配置檔案中
- 使用 `python-dotenv` 自動載入環境變數

### 11.3 批量處理使用範例

#### 基本批量處理
```bash
# 處理配置檔案中指定資料夾的所有 .md 檔案
python main.py

# 輸出範例：
# Found 15 file(s) to process from data/input
#
# Processing: data/input/2370_xStocks_Kraken.md
#   Generated: data/output/gemini/2370_Twitter.md
#   Generated: data/output/gemini/2370_LinkedIn.md
#   Generated: data/output/gemini/2370_IG.md
#   ✅ Success: 3 outputs generated
#
# Processing: data/input/2371_Bitcoin_update.md
#   Generated: data/output/gemini/2371_Twitter.md
#   ...
#
# 📊 Summary:
#   Files processed: 15/15
#   Total outputs: 45
```

#### 小批量測試 (Debug)
```bash
# 1. 在 data/input/ 資料夾內只放 1-2 個測試檔案
# 2. 修改 config 只啟用需要的平台
# 3. 執行處理
python main.py --log-level DEBUG
```

#### 平台選擇性處理配置
```yaml
# config/dev.yaml - 只處理 Twitter (迭代開發)
platforms:
  twitter:
    enabled: true
  linkedin:
    enabled: false
  instagram:
    enabled: false

apis:
  gemini:
    enabled: true
  chatgpt:
    enabled: false
```

```bash
# 使用開發配置批量處理
python main.py --config config/dev.yaml
```

#### A/B 測試工作流程
```yaml
# config/ab-test.yaml - 雙 API 對比
input:
  folder_path: "data/test-input"  # 測試專用資料夾

apis:
  gemini:
    enabled: true
  chatgpt:
    enabled: true

platforms:
  linkedin:  # 只測試 LinkedIn 平台
    enabled: true
  twitter:
    enabled: false
  instagram:
    enabled: false
```

```bash
# 批量 A/B 測試
python main.py --config config/ab-test.yaml
# 會產生 gemini/ 和 chatgpt/ 兩套結果供對比
```

### 11.4 監控和維護
- **效能監控**：記錄每次 API 調用的響應時間和 token 使用量
- **錯誤監控**：統計 API 錯誤率和重試成功率
- **品質監控**：定期檢查生成內容的品質
- **平台使用統計**：追蹤各平台的啟用頻率和處理成功率

### 11.5 最佳實踐建議

#### 開發工作流程
1. **迭代開發**：
   - 建立 `config/dev.yaml` 只啟用單一平台，指定開發用輸入資料夾
   - 在開發資料夾放 1-2 個測試檔案
   - 執行 `python main.py --config config/dev.yaml --log-level DEBUG`

2. **小批量測試**：
   - Debug 時只在輸入資料夾放需要的檔案
   - 執行一個簡單命令即可批量處理

#### 成本控制
3. **批量處理前檢查**：
   - 確認 yaml 配置只啟用需要的平台和 API
   - 檢查輸入資料夾檔案數量
   - 預估 API 調用次數：檔案數 × 啟用平台數 × 啟用API數

4. **配置檔案管理**：
   - `config/dev.yaml` - 開發環境（單平台，單API，開發資料夾）
   - `config/test.yaml` - 測試環境（多平台，雙API對比，測試資料夾）
   - `config/prod.yaml` - 生產環境（最佳配置，生產資料夾）

#### A/B 測試
5. **對比測試流程**：
   - 在 `config/ab-test.yaml` 中指定測試資料夾和雙API
   - 準備測試檔案放入指定資料夾
   - 執行 `python main.py --config config/ab-test.yaml`
   - 人工比較 `gemini/` 和 `chatgpt/` 結果

---

**文檔版本**：v1.0
**最後更新**：2025-09-19
**維護者**：Phase 18 開發團隊