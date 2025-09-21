# Phase 12 - LLM 精清洗系統

基於 Phase 11 粗清洗結果，使用 LLM API 進行內容精確清洗和格式化的自動化工具。

## 功能特性

- ✅ **智能內容清洗**: 使用 gpt-5-mini 模型移除雜訊內容  
- ✅ **統計分析**: 清洗前後內容對比統計
- ✅ **斷點續傳**: 自動跳過已處理文件  
- ✅ **詳細日誌**: 完整的處理記錄和錯誤追蹤
- ✅ **靈活配置**: 支援 prompt 模板和參數調整

## 安裝準備

### 1. 安裝依賴套件
```bash
pip install -r requirements.txt
```

### 2. 配置環境變數
```bash
cp .env.example .env
# 編輯 .env 文件，設定 OPENAI_API_KEY
```

### 3. 準備資料
將 Phase 11 輸出的 markdown 文件放入 `data/input/` 目錄

## 使用方法

### 基本使用
```bash
python3 main.py
```

### 指定目錄
```bash
python3 main.py --input ../custom/input --output ../custom/output
```

### 使用自定義配置
```bash
python3 main.py --config ../config/custom_settings.yaml
```

## 配置說明

### 主配置文件 `config/settings.yaml`
所有系統配置都在此文件中，修改後下次執行即生效
```yaml
llm:
  model: "gpt-5-mini"           # LLM 模型名稱
  temperature: 1.0              # 溫度參數（gpt-5-mini 固定為 1.0）
  max_completion_tokens: 8000   # 最大輸出 token 數，可調整
  api_base_url: null            # API 基礎 URL（通常使用預設值）
  timeout: 120                  # API 超時時間（秒），預防異常長等待

processing:
  batch_size: 10                # 批次大小（保留，暫未使用）
  retry_attempts: 0             # 重試次數，0 表示不重試
  prompt_template: "default_cleaning.txt"  # Prompt 模板檔名（完整檔名）

logging:
  level: "INFO"                 # 日誌級別：DEBUG, INFO, WARNING, ERROR
  enable_stats: true            # 啟用統計記錄，false 則不產生 JSON 日誌

paths:
  input_dir: "data/input"       # 輸入目錄，可修改為其他路徑
  output_dir: "data/output"     # 輸出目錄，可修改為其他路徑
  log_dir: "data/logs"          # 日誌目錄，可修改為其他路徑
```

### 常見配置修改

#### 調整 Token 限制
```yaml
llm:
  max_completion_tokens: 8000   # 增加到 8000 tokens
```

#### 調整 API 超時時間
```yaml
llm:
  timeout: 60      # 設定為 1 分鐘超時（適合快速處理）
  timeout: 180     # 設定為 3 分鐘超時（適合大型文件）
```

#### 修改輸出路徑
```yaml
paths:
  output_dir: "results/cleaned"   # 自定義輸出目錄
  log_dir: "logs/processing"      # 自定義日誌目錄
```

#### 開啟詳細日誌
```yaml
logging:
  level: "DEBUG"                  # 更詳細的日誌輸出
```

#### 關閉統計記錄
```yaml
logging:
  enable_stats: false             # 不產生 JSON 統計文件
```

### Prompt 模板配置

#### 查看當前使用的模板
```bash
python3 -c "
from config_manager import ConfigManager
config = ConfigManager('config/settings.yaml')
print(f'當前模板檔案: {config.config.processing.prompt_template}')
print('模板內容:', config.get_prompt_template()[:100] + '...')
"
```

#### 使用預設模板
- **配置設定**: `prompt_template: "default_cleaning.txt"`
- **文件路徑**: `config/prompts/default_cleaning.txt`
- **功能**: 專業內容清洗，移除雜訊並修正格式錯誤

#### 創建自定義模板
1. 在 `config/prompts/` 目錄下創建新文件：
   ```bash
   # 例如創建嚴格清洗模板
   touch config/prompts/strict_cleaning.txt
   ```

2. 編輯模板內容，設計你的 system prompt

3. 修改 `config/settings.yaml` 中的模板檔名：
   ```yaml
   processing:
     prompt_template: "strict_cleaning.txt"  # 完整檔名
   ```

#### 常見模板範例
- `default_cleaning.txt` - 標準清洗（已提供）
- `strict_cleaning.txt` - 嚴格清洗（需自建）
- `preserve_cleaning.txt` - 保守清洗（需自建）

#### 模板切換
無需重啟，修改配置後下次執行即生效

## 輸出結果

### 處理過的文件
- 位置: `data/output/`
- 格式: 與輸入文件同名的清洗後 markdown 文件

### 統計日誌  
- 位置: `data/logs/session_YYYYMMDD_HHMMSS.json`
- 內容: 完整的處理統計和對比數據

### 執行日誌
- 位置: `data/logs/processing_YYYYMMDD_HHMMSS.log`  
- 內容: 詳細的執行過程和錯誤記錄

## 統計指標

系統會追蹤以下內容統計：
- `file_size`: 文件大小（bytes）
- `line_count`: 行數
- `paragraph_count`: 段落數
- `heading_count`: 標題數（# ## ###）
- `link_count`: 連結數（包含圖片）

## 錯誤處理

- **API 超時**: 2分鐘後自動超時，記錄錯誤並繼續下個文件
- **API 限流**: 自動記錄並跳過
- **檔案讀取錯誤**: 記錄錯誤並繼續處理
- **單個文件失敗**: 不中斷整體流程

## 成本監控

- 每次處理記錄 token 使用量
- 累計統計總消費
- 處理時間追蹤

## 開發狀態

- ✅ 核心功能已完成
- ✅ 配置系統已完成  
- ✅ 統計分析已完成
- ✅ 錯誤處理已完成
- 📋 等待 API key 配置後即可使用

## 下一階段

處理完成後，輸出文件將作為 **Phase 13 (LLM 內容增強)** 的輸入。