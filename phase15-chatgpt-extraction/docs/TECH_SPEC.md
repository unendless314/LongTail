# Phase 15 技術規格

## 1. 核心架構

### 1.1 模組系統
```
phase15-chatgpt-extraction/
├── main.py                    # 主程式入口
├── src/
│   ├── config_manager.py      # YAML 配置載入（需調整 API 配置）
│   ├── logging_utils.py       # 統一日誌初始化（完全復用）
│   ├── url_loader.py          # SQLite 查詢和 URLRecord（完全復用）
│   ├── chatgpt_client.py      # ChatGPT Responses API 客戶端（新建）
│   ├── content_processor.py   # 主要處理邏輯（完全復用）
│   ├── error_logger.py        # 月度錯誤日誌（完全復用）
│   └── utils.py               # 檔案命名工具（完全復用）
├── config/
│   ├── settings.yaml          # 主配置文件
│   └── prompts/
│       └── default.txt        # 提示詞模板
└── data/output/
    ├── markdown/              # 輸出檔案
    └── logs/                  # 錯誤日誌
```

### 1.2 關鍵變更
- **API 客戶端**: `chatgpt_client.py`
- **API 調用**: ChatGPT Responses API + Web Search Tool

## 2. API 客戶端設計

### 2.1 ChatGPT 客戶端核心邏輯
```python
class ChatGPTClient:
    def __init__(self, config: dict):
        self.api_key = config['api_key']
        self.model = config['model']  # gpt-5-mini
        self.timeout = config['timeout']
        self.max_retries = config['max_retries']
        self.system_prompt = self._load_prompt(config['prompt_file'])

    async def extract_content(self, url: str) -> ContentResult:
        """使用 Responses API + Web Search Tool 處理 URL"""
        response = await self.client.responses.create(
            model=self.model,
            tools=[{"type": "web_search"}],
            input=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": url}
            ]
        )
        return self._process_response(response)
```

### 2.2 與 Phase 14 的介面相容性
- **保持相同的方法簽名**: `extract_content(url) -> ContentResult`
- **相同的錯誤處理邏輯**: 重試策略和錯誤分類
- **相同的輸出驗證**: YAML frontmatter 格式檢查

## 3. 配置結構調整

### 3.1 settings.yaml 結構
```yaml
# ChatGPT API 配置（取代 gemini 區塊）
chatgpt:
  model: "gpt-5-mini"
  timeout: 120
  max_retries: 3
  prompt_file: "config/prompts/default.txt"

# 其他配置保持不變
query:
  result: ["relevant", "uncertain"]
  confidence: ["high", "medium"]
  limit: null

output:
  markdown_dir: "data/output/markdown"
  logs_dir: "data/output/logs"

logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
```

### 3.2 環境變數
```bash
# .env 檔案
OPENAI_API_KEY=your_openai_api_key
DB_PATH=../phase8-smart-screening/data/index.db
```

## 4. 資料流程

```
Database → URL Loader → Content Processor → ChatGPT Client → Markdown Output
                                        ↓
                                   Error Logger
```

**處理邏輯**:
1. 一次性載入所有符合條件的 URL
2. 順序處理每個 URL（避免 API 頻率限制）
3. 成功則輸出 Markdown，失敗則記錄錯誤日誌

## 5. 錯誤處理

### 5.1 重試策略
```python
RETRY_WORTHY_ERRORS = [
    "API_RATE_LIMIT",
    "NETWORK_TIMEOUT",
    "SERVER_ERROR_5XX"
]

NO_RETRY_ERRORS = [
    "CONTENT_QUALITY_LOW",
    "INVALID_RESPONSE",
    "URL_INACCESSIBLE",
    "UNSUPPORTED_FILE_TYPE"
]
```

### 5.2 錯誤日誌格式
```
2025-01-15T14:30:22Z | URL_ID:1247 | API_TIMEOUT | https://example.com | OpenAI API timeout after 120s
```

## 6. 主程式架構

```python
async def main():
    # 配置和日誌初始化
    config_manager = ConfigManager("config/settings.yaml")
    setup_phase15_logging(config_manager)

    # 初始化組件
    url_loader = URLLoader(db_path=config_manager.config['database']['path'])
    chatgpt_client = ChatGPTClient(config=config_manager.get_chatgpt_config())  # 新
    content_processor = ContentProcessor(chatgpt_client, ...)  # API 客戶端傳入
    error_logger = ErrorLogger(...)

    # 處理邏輯完全相同
    urls = url_loader.load_urls(...)
    for url_record in urls:
        result = await content_processor.process_url(url_record)
        # 統計和日誌記錄...
```
