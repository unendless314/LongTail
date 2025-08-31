# 爬蟲實作參考

**本文件為非規範性/示例性；契約以 docs/CONVENTIONS.md 與 docs/api/*.schema.json 為準。**

注意：預設政策 `CRAWLER_POLICY.md` 要求 `CRAWL4AI_USE_LLM=false`（節省成本）；本文件中的 LLM 提取程式碼僅作為示例。如需啟用，請在本地除錯或白名單場景中明確設定，且遵守政策限制。

## <a id="crawler-layers"></a>爬蟲層級

### 雙層爬蟲策略
- **主力層**：Crawl4AI - 專為 LLM 優化的 Markdown 輸出
- **備援層**：requests + BeautifulSoup - 處理簡單頁面和降級方案

```python
# 主力爬蟲示例
async def crawl_with_crawl4ai(url: str) -> CrawlResult:
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(
            url=url,
            word_count_threshold=10,
            extraction_strategy=LLMExtractionStrategy(
                provider="openai/gpt-5-mini",
                api_token=os.getenv("OPENAI_API_KEY")
            )
        )
        return result

# 備援爬蟲示例  
def crawl_with_requests(url: str) -> str:
    response = requests.get(url, timeout=30)
    soup = BeautifulSoup(response.content, 'html.parser')
    return soup.get_text()
```

## <a id="compliance-rate-limiting"></a>合規與速率

### Robots.txt 尊重
```python
from urllib.robotparser import RobotFileParser

def check_robots_txt(url: str, user_agent: str = '*') -> bool:
    rp = RobotFileParser()
    rp.set_url(f"{url}/robots.txt")
    rp.read()
    return rp.can_fetch(user_agent, url)
```

### 域名級速率限制
- **延遲設定**：`CRAWLER_DELAY=1.0`（環境變數）
- **併發控制**：每域名最多 2 個並行請求
- **請求間隔**：同域名請求間隔 ≥ 1 秒

## <a id="failure-retry"></a>失敗重試

### 指數退避策略
```python
import asyncio
from typing import Optional

async def retry_with_backoff(func, max_retries: int = 3) -> Optional[any]:
    for attempt in range(max_retries):
        try:
            return await func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            delay = 2 ** attempt  # 1s, 2s, 4s
            await asyncio.sleep(delay)
    return None
```

## <a id="step2-output-format"></a>Step 2 輸出格式

### JSONL 格式規範
每行記錄必須符合 `docs/api/STEP2_CONTENT_CRAWL.schema.json` 中 `properties.crawled_articles.items` 子 schema。

**JSONL 範例**（單行記錄）：
```jsonl
{"id":1,"title":"New DeFi Protocol Launch","url":"https://example.com/article","publish_time":"2025-01-30T10:00:00Z","source":"Example","content_path":"data/content/ab/ab1234...cd.txt.gz","text_length":2048,"checksum_sha256":"0123456789abcdef...","crawl_method":"crawl4ai","crawl_success":true,"crawl_timestamp":"2025-01-30T10:05:00Z"}
```

### Sidecar 配對
每個 `.jsonl` 主檔必須有同名的 `.meta.json` sidecar：
```json
{
  "metadata": {
    "schema_version": "1.0.0",
    "producer": "phase6:content_crawl_task", 
    "generated_at": "2025-01-30T10:05:00Z",
    "run_id": "20250130T100000Z-ab12cd",
    "input_file": "step1_20250130T095500Z_ab12cd_v1.0.0.json",
    "params": {"batch_size": 100}
  }
}
```

### 外掛存儲
- **內容分離**：不在 JSONL 中嵌入 `"content"` 欄位
- **三元組設計**：`content_path` + `checksum_sha256` + `text_length`
- **壓縮存儲**：內容檔案使用 gzip 壓縮
- **路徑模板**：`data/content/{sha256[:2]}/{sha256}.txt.gz`

## 實作注意事項

### 時區規範
所有時間戳必須包含時區資訊（MUST 規則）：
- ✅ `"2025-01-30T10:00:00Z"`
- ✅ `"2025-01-30T18:00:00+08:00"`  
- ❌ `"2025-01-30T10:00:00"`

### Schema 合規
所有輸出必須通過對應 schema 驗證；Step 2 的 JSONL 需逐行以 `crawled_articles.items` 驗證：
```python
import json, pathlib
from jsonschema import validate

SCHEMA = json.loads(pathlib.Path('docs/api/STEP2_CONTENT_CRAWL.schema.json').read_text())
ITEM = SCHEMA['properties']['crawled_articles']['items']

with open('step2_output.jsonl', 'r', encoding='utf-8') as f:
    for i, line in enumerate(f, 1):
        line = line.strip()
        if not line: 
            continue
        validate(instance=json.loads(line), schema=ITEM)
print('OK')
```

### 禁用欄位
以下 legacy 欄位已棄用，不得在新實作中使用：
- `byte_size`
- `response_time_ms` 
- `mime_type`
- `redirects`
