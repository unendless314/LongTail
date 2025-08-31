# Phase 6 - 配置參考手冊

⚠️ **實作狀態**：配置系統已完成設計，需安裝依賴後才能使用

```bash
# 啟用配置系統前需先安裝依賴
pip install -r requirements.txt
```

## 🔧 主要配置檔案

### settings.py
系統核心配置，包含數據來源、處理模式、自動化程度等設定。已完成實作，待依賴安裝後可直接使用。

## 📂 數據來源配置

### 基本設定
```python
# config/settings.py
DATA_SOURCE_CONFIG = {
    'type': 'csv',  # MVP 階段
    # 'type': 'jsonl',  # 生產階段
    'csv_path': 'data/input/articles.csv',
    'jsonl_path': 'data/input/articles.jsonl'
}
```

### 檔案路徑說明
- `csv_path`: Phase 1 匯出的 CSV 檔案位置
- `jsonl_path`: Phase 1 匯出的 JSONL 檔案位置（生產階段使用）

## ⚙️ 批量處理配置

### 處理模式設定
```python
# 批量處理模式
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

# 預設模式
DEFAULT_PROCESSING_MODE = 'balanced'
```

### 批量大小調節
```python
# 動態批量設定
BATCH_SIZE_CONFIG = {
    'title_analysis': 50,    # Step 1 標題分析批量
    'content_analysis': 10,  # Step 3 內容分析批量（較長內容）
    'max_articles_per_run': 4000,  # 單次執行最大文章數
}
```

## 🤖 AI 服務配置

### OpenAI API 設定
```python
# AI 服務配置
AI_CONFIG = {
    'provider': 'openai',
    'model': 'gpt-5-mini',  # 性價比最佳模型
    'api_key': os.getenv('OPENAI_API_KEY'),
    'max_tokens': 1000,
    'temperature': 0.1,      # 低隨機性，提高一致性
    'timeout': 30,           # API 請求超時秒數
}

# 成本控制
COST_CONFIG = {
    'budget_limit': 50.0,    # 美元預算上限
    'cost_per_1k_tokens': 0.0003,  # gpt-5-mini 均價
    'alert_threshold': 0.8,  # 80% 預算時告警
    'auto_stop': True,       # 超預算自動停止
}
```

### 重試和錯誤處理
```python
# API 重試配置
RETRY_CONFIG = {
    'max_retries': 3,
    'backoff_factor': 2,     # 指數退避：2s, 4s, 8s
    'timeout_retry': True,   # 超時重試
    'rate_limit_retry': True, # 限流重試
}
```

## 🕷️ 爬蟲配置

### 多層爬蟲策略
```python
# 爬蟲配置
CRAWLER_CONFIG = {
    'primary': 'crawl4ai',   # 主力爬蟲（內建 Playwright）
    'fallback': 'requests',  # 備用方案
    
    'user_agent': 'Phase6-AI-Analyzer/1.0',
    'delay_between_requests': 1,  # 請求間延遲秒數
    'max_retries': 3,
    'timeout': 30,
    'respect_robots': True,  # robots.txt 合規性控制
}

# Crawl4AI 特定設定
CRAWL4AI_CONFIG = {
    'markdown_output': True,  # LLM 友好的 Markdown 輸出
    'ignore_images': True,    # 忽略圖片，節省頻寬
    'clean_html': True,       # 清理 HTML 標籤
}

# Crawl4AI 內建 Playwright 設定（處理 SPA）
CRAWL4AI_BROWSER_CONFIG = {
    'headless': True,         # 無頭模式
    'browser': 'chromium',    # 瀏覽器類型
    'wait_for': 'networkidle', # 等待網路閒置
}
```

## 📊 自動化階段配置

### 階段定義
```python
# 分階段自動化程度
AUTOMATION_STAGES = {
    'mvp': {
        'data_export': 'manual',              # Phase 1 手動點擊匯出 CSV
        'processing_trigger': 'manual',       # 手動執行 Phase 6
        'cost_optimization': 'batch_processing', # 支援批量節省成本
        'intermediate_format': 'csv',         # CSV 格式，便於 debug
        'debug_capability': 'excel_friendly'  # Excel 直接打開檢視
    },
    'production': {
        'data_export': 'automatic',           # Phase 1 定時自動匯出 JSONL
        'processing_trigger': 'scheduled',    # 定時自動執行 Phase 6
        'cost_optimization': 'batch + streaming', # 批量 + 串流雙優化
        'intermediate_format': 'jsonl',       # JSONL 格式，複雜結構
        'debug_capability': 'structured_logging' # 結構化日誌
    }
}

# 當前階段
CURRENT_STAGE = 'mvp'
```

## 📁 檔案格式演進配置

### 格式升級策略
```python
# 中間檔格式升級策略
INTERMEDIATE_FORMAT_EVOLUTION = {
    'mvp': {
        'format': 'csv',
        'pros': ['excel_friendly', 'pandas_fast', 'low_learning_curve'],
        'cons': ['encoding_issues', 'content_overflow', 'structure_limited'],
        'acceptable_limitations': 'known_encoding_issues_but_fast_development'
    },
    'production': {
        'format': 'jsonl', 
        'pros': ['streaming_friendly', 'structure_complete', 'unicode_safe', 'tool_compatible'],
        'upgrade_triggers': ['csv_accuracy_impact', 'complex_data_needs', 'high_volume_processing'],
        'migration_path': 'phase1_exports_both_formats_then_phase6_switches_config'
    }
}
```

## 🐛 除錯和日誌配置

### 日誌設定
```python
# 日誌配置
LOGGING_CONFIG = {
    'level': 'INFO',         # DEBUG, INFO, WARNING, ERROR
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'file': 'logs/phase6.log',
    'max_size': '10MB',      # 日誌輪轉大小
    'backup_count': 5,       # 保留日誌檔案數
}

# Debug 輸出配置
DEBUG_CONFIG = {
    'export_batch_files': True,   # 匯出批次處理檔案
    'export_failed_cases': True,  # 匯出失敗案例
    'export_cost_analysis': True, # 匯出成本分析
    'debug_dir': 'debug/',        # Debug 檔案目錄
}
```

## 🎯 輸出格式配置

### 結果匯出設定
```python
# 輸出配置
OUTPUT_CONFIG = {
    'formats': ['csv', 'json', 'jsonl'],  # 支援的輸出格式
    'default_formats': ['json', 'csv'],   # 同時輸出：JSON（生產）+ CSV（人類友好）
    'output_dir': 'data/output/',         # 輸出目錄
    'filename_pattern': '{task}_{timestamp}_{param_hash}_v{schema_version}.{format}',  # 標準化檔名（Step 2 JSONL + sidecar .meta.json）
    
    # 輸出一致性要求
    'include_metadata': True,             # 所有輸出必須包含完整 metadata
    'metadata_fields': [                  # 必要 metadata 欄位
        'schema_version', 'producer', 'generated_at', 
        'run_id', 'input_file', 'params'
    ],
    'params_echo': True,                  # params 中回寫核心運行參數
}

# CSV 輸出設定
CSV_OUTPUT_CONFIG = {
    'encoding': 'utf-8-sig',  # Excel 相容編碼
    'include_header': True,
    'quote_strings': True,    # 字串加引號避免逗號問題
}

# JSON 輸出設定  
JSON_OUTPUT_CONFIG = {
    'ensure_ascii': False,    # 支援中文字符
    'indent': 2,              # 格式化縮排
    'sort_keys': True,        # 按 key 排序
}
```

## ⏰ 排程和監控配置

### 定時執行配置（生產階段）
```python
# 排程配置
SCHEDULE_CONFIG = {
    'enabled': False,         # MVP 階段關閉自動排程
    'interval': '6h',         # 每 6 小時執行一次
    'start_time': '09:00',    # 開始時間
    'retry_failed': True,     # 失敗重試
    'max_concurrent': 1,      # 最大並發任務數
}

# 監控配置
MONITORING_CONFIG = {
    'health_check': True,     # 健康檢查
    'performance_metrics': True,  # 性能指標
    'cost_tracking': True,    # 成本追蹤
    'alert_webhook': None,    # 告警 webhook（可選）
}
```

## 🔐 環境變數

### 必要環境變數
```bash
# .env 檔案範例
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-5-mini
MAX_CONTENT_LENGTH=50000
CRAWLER_DELAY=1
LOG_LEVEL=INFO

# 可選環境變數
DEBUG_MODE=false
EXPORT_DEBUG_FILES=true
BUDGET_LIMIT=50.0
```

### 環境變數說明
- `OPENAI_API_KEY`: OpenAI API 金鑰（必需）
- `OPENAI_MODEL`: 使用的 AI 模型，建議 gpt-5-mini
- `MAX_CONTENT_LENGTH`: 文章最大字數限制
- `CRAWLER_DELAY`: 爬蟲請求間延遲秒數
- `LOG_LEVEL`: 日誌級別
- `DEBUG_MODE`: 是否開啟除錯模式
- `BUDGET_LIMIT`: 預算上限（美元）
