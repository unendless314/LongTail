# Phase 12 技術規格文檔

## 核心演算法流程

### 主要處理流程
```
1. 掃描 data/input/ 目錄獲取待處理檔案清單
2. 檢查 data/output/ 對應檔案是否存在（斷點續傳）
3. 載入配置（prompt 模板、LLM 參數）
4. 批量處理未完成檔案：
   - 讀取輸入 markdown
   - 清洗前分析統計
   - 呼叫 LLM API 清洗
   - 清洗後分析統計
   - 儲存結果和日誌
5. 輸出處理報告
```

### 錯誤處理流程
```
API 呼叫失敗 → 記錄錯誤訊息 → 跳過該檔案 → 繼續下一個
檔案讀取失敗 → 記錄錯誤訊息 → 跳過該檔案 → 繼續下一個
```

## 資料結構定義

### 統計數據結構
```python
class ProcessingStats:
    file_name: str
    start_time: datetime
    end_time: datetime
    success: bool
    error_message: str = None
    
    # Token 統計
    input_tokens: int
    output_tokens: int
    total_tokens: int
    
    # 清洗前後對比
    before_stats: ContentStats
    after_stats: ContentStats

class ContentStats:
    file_size: int
    line_count: int
    paragraph_count: int
    heading_count: int
    link_count: int
```

### 配置檔案格式
```yaml
# config/settings.yaml
llm:
  model: "gpt-5-mini"
  temperature: 1.0
  max_completion_tokens: 4000
  api_base_url: null

processing:
  batch_size: 10
  retry_attempts: 0
  prompt_template: "default"

logging:
  level: "INFO"
  enable_stats: true
```

## API 介面設計

### 主要模組介面

#### main.py
```python
def main(
    input_dir: str = "data/input",
    output_dir: str = "data/output", 
    config_path: str = "config/settings.yaml"
) -> ProcessingSummary
```

#### llm_client.py
```python
class LLMClient:
    def clean_content(self, content: str, prompt_template: str) -> CleaningResult
    def get_token_usage(self) -> TokenUsage
```

#### content_analyzer.py
```python
def analyze_content(content: str) -> ContentStats
def compare_stats(before: ContentStats, after: ContentStats) -> ComparisonReport
```

#### config_manager.py
```python
class ConfigManager:
    def load_config(self, path: str) -> Config
    def get_prompt_template(self, name: str) -> str
    def get_llm_params(self) -> dict
```

## 檔案處理邏輯

### 檔案命名規則
- 輸入：`data/input/{filename}.md`
- 輸出：`data/output/{filename}.md`（同檔名，不同目錄）
- 已存在輸出檔案 = 已處理，跳過

### 批量處理策略
- 順序處理，不並行（避免 API 限流）
- 每處理完一個檔案立即儲存結果
- 處理失敗不中斷整體流程

## 日誌格式定義

### 統計日誌
```json
{
  "timestamp": "2024-09-12T23:59:00",
  "session_id": "20240912_235900",
  "total_files": 10,
  "success_count": 8,
  "failure_count": 2,
  "total_tokens": 15420,
  "total_time_seconds": 45.6,
  "files": [
    {
      "file_name": "article_123.md",
      "success": true,
      "tokens": 1240,
      "time_seconds": 3.2,
      "before_stats": {...},
      "after_stats": {...}
    }
  ]
}
```

### 錯誤日誌
```
2024-09-12 23:59:00 [ERROR] article_456.md - API call failed: Rate limit exceeded
2024-09-12 23:59:30 [ERROR] article_789.md - File read error: Permission denied
```

## 效能考量

### 資源使用
- 記憶體：單檔案載入，不快取
- 網路：序列 API 呼叫，避免並行
- 儲存：即時寫入，避免批量快取

### 擴展性
- 支援不同 prompt 模板切換
- 支援不同 LLM 模型配置
- 統計數據可擴展新指標