# Luigi 工作流指南

本文檔說明如何使用 Luigi 工作流執行 Phase 6 智能分析系統，包括安裝、使用、故障恢復和最佳實務。

## 目錄

- [概覽](#概覽)
- [安裝設定](#安裝設定)
- [快速開始](#快速開始)
- [命令參考](#命令參考)
- [工作流特性](#工作流特性)
- [故障恢復](#故障恢復)
- [最佳實務](#最佳實務)
- [疑難排解](#疑難排解)

## 概覽

Luigi 工作流提供了 Phase 6 三階段分析流程的可靠編排：

1. **Step 1 - 標題過濾**：從 CSV 輸入中識別相關文章
2. **Step 2 - 內容爬取**：獲取和解析網頁內容
3. **Step 3 - 專案分析**：從內容中發現加密專案

### 主要優勢

- **冪等性**：重複執行安全，自動跳過已完成的步驟
- **可恢復**：支援從任何失敗點重新開始
- **依賴管理**：自動處理步驟間的依賴關係
- **驗證機制**：內建 schema 驗證和檔案完整性檢查
- **原子操作**：使用 `.done` 標記確保操作完整性

### Schema Version 重要說明

**參數格式**：命令行參數和程式碼中使用標準 semver 格式（如 `1.0.0`）  
**檔名格式**：輸出檔案名會自動加上 `v` 前綴（如 `step1_20240801_143022_abc123_v1.0.0.json`）

範例：
```bash
# 參數使用 semver
python run.py luigi-flow --input-file data/input.csv --schema-version 1.2.0

# 輸出檔案會是
data/output/run_id/step1_timestamp_hash_v1.2.0.json
```

## 安裝設定

### 前置需求

```bash
# 安裝 Luigi 依賴
pip install luigi>=3.5.0

# 或者安裝完整 requirements
pip install -r requirements.txt
```

### 配置檔

系統使用 `luigi.cfg` 進行配置，預設使用本地 scheduler：

```ini
[core]
local_scheduler=true
keep_alive=true  
workers=2

[logging]
log_level=INFO
logs_dir=logs/luigi

[step_tasks] 
default_crawl_mode=stub
default_concurrency=4
default_schema_version=1.0.0
default_strict_validation=true
```

### 環境變數

設定必要的環境變數（建議使用 `.env` 檔案）：

```bash
# 輸出路徑
OUTPUT_ROOT=data/output
CONTENT_ROOT=data/content  
LOGS_ROOT=logs

# 處理設定
PROCESSING_MODE=balanced  # economy/balanced/precision
CRAWL_MODE=stub          # stub/live/crawl4ai
CONCURRENT_REQUESTS=4

# AI 整合 (可選)
OPENAI_API_KEY=your_key_here
ENABLE_STEP1_AI=0
```

## 快速開始

### 基本使用

```bash
# 執行完整流程（Step 1-3）
python run.py luigi-flow --input-file data/input.csv

# 只執行特定步驟
python run.py luigi-flow --input-file data/input.csv --step step1
python run.py luigi-flow --input-file data/input.csv --step step2
python run.py luigi-flow --input-file data/input.csv --step step3
```

### 常用選項

```bash
# 強制重新執行（忽略現有輸出）
python run.py luigi-flow --input-file data/input.csv --force

# 使用實際爬蟲（非 stub 模式）
python run.py luigi-flow --input-file data/input.csv --crawl-mode live

# 高併發和精準模式
python run.py luigi-flow --input-file data/input.csv \
  --processing-mode precision --concurrency 8

# 詳細輸出
python run.py luigi-flow --input-file data/input.csv --verbose
```

## 命令參考

### luigi-flow 命令

```bash
python run.py luigi-flow [OPTIONS]
```

#### 核心選項

| 選項 | 預設值 | 描述 |
|------|---------|-----|
| `--input-file` | 必需 | 輸入 CSV 檔案路徑 |
| `--step` | `pipeline` | 執行步驟 (`step1`/`step2`/`step3`/`pipeline`) |
| `--force` | `False` | 強制重新執行，忽略現有輸出 |
| `--strict`/`--no-strict` | `True` | 啟用/停用嚴格 schema 驗證 |

#### 處理選項

| 選項 | 預設值 | 描述 |
|------|---------|-----|
| `--processing-mode` | `balanced` | 處理模式 (`economy`/`balanced`/`precision`) |
| `--crawl-mode` | `stub` | 爬蟲模式 (`stub`/`live`/`crawl4ai`) |
| `--concurrency` | `4` | 最大併發數 |

#### 系統選項

| 選項 | 預設值 | 描述 |
|------|---------|-----|
| `--run-id` | 自動生成 | 覆蓋執行 ID |
| `--paramhash6` | 自動計算 | 覆蓋參數雜湊 |
| `--schema-version` | `1.0.0` | 輸出 schema 版本（semver 格式，檔名會加 v 前綴） |
| `--local-scheduler` | `True` | 使用本地 Luigi scheduler |
| `--workers` | `1` | Luigi worker 數量 |

## 工作流特性

### 冪等性執行

Luigi 工作流支援安全的重複執行：

```bash
# 第一次執行 - 完整運行
python run.py luigi-flow --input-file data/input.csv

# 第二次執行 - 自動跳過所有已完成步驟
python run.py luigi-flow --input-file data/input.csv
# 輸出：✅ Luigi workflow completed successfully! (all tasks skipped)
```

### 依賴解析

Luigi 自動處理步驟間依賴：

```bash
# 直接執行 Step 3，會自動執行 Step 1 和 Step 2（如果尚未完成）
python run.py luigi-flow --input-file data/input.csv --step step3
```

### 檔案完成判定

系統使用多層完成判定：

1. **模式匹配**：尋找符合 `step*_{timestamp}_{paramhash6}_v{version}.*` 的檔案
2. **Schema 驗證**：驗證輸出符合 JSON schema 規範
3. **`.done` 標記**：原子性完成標記，包含：
   - `files`: 創建的檔案清單
   - `validation_summary`: 整體驗證統計 (總檔案數、有效檔案數、錯誤數)
   - `file_validation`: 個別檔案的驗證詳情
   - `validation_results`: 相容性欄位 (向下相容舊格式)

### 參數雜湊系統

系統使用 6 字元參數雜湊確保相同輸入產生一致的輸出路徑：

```
輸入: data/rss_articles.csv + crawl_mode=stub + processing_mode=balanced
參數雜湊: abc123
執行 ID: 20240801_143022-abc123
輸出路徑: data/output/20240801_143022-abc123/
```

## 故障恢復

### 自動恢復場景

Luigi 工作流可從以下故障自動恢復：

#### 1. 部分步驟失敗

```bash
# 假設 Step 2 失敗，Step 1 已完成
python run.py luigi-flow --input-file data/input.csv
# Luigi 會跳過 Step 1，只重新執行 Step 2 和 Step 3
```

#### 2. 檔案損壞或遺失

```bash
# 如果某個中間檔案被刪除，Luigi 會重新生成
rm data/output/run123/step2_*.jsonl
python run.py luigi-flow --input-file data/input.csv
# 自動重新執行 Step 2 和 Step 3
```

#### 3. 驗證失敗

```bash
# 如果輸出檔案存在但 schema 驗證失敗
python run.py luigi-flow --input-file data/input.csv
# Luigi 會重新執行對應步驟
```

### 手動恢復選項

#### 強制重新執行

```bash
# 忽略所有現有輸出，完全重新執行
python run.py luigi-flow --input-file data/input.csv --force
```

#### 重新執行特定步驟

```bash
# 刪除特定步驟的 .done 標記
rm data/output/run123/step2_abc123_v1.done

# 重新執行該步驟
python run.py luigi-flow --input-file data/input.csv
```

#### 清理輸出目錄

```bash
# 完全清理特定執行的輸出
rm -rf data/output/20240801_143022-abc123/

# 重新執行
python run.py luigi-flow --input-file data/input.csv
```

## 最佳實務

### 開發環境

```bash
# 使用 stub 模式進行快速測試
export CRAWL_MODE=stub
python run.py luigi-flow --input-file data/sample.csv

# 使用小量資料集測試
head -10 data/large_input.csv > data/test_input.csv
python run.py luigi-flow --input-file data/test_input.csv
```

### 生產環境

```bash
# 使用實際爬蟲和高併發
python run.py luigi-flow --input-file data/production.csv \
  --crawl-mode live \
  --concurrency 8 \
  --processing-mode precision

# 啟用詳細日誌
python run.py luigi-flow --input-file data/production.csv --verbose
```

### 監控和日誌

```bash
# 檢查 Luigi 執行日誌
tail -f logs/luigi/luigi.log

# 檢查任務狀態
ls data/output/*/

# 驗證輸出完整性
python -c "
from src.phase6.luigi.validation import create_file_validator
validator = create_file_validator()
result = validator.validate_file('data/output/run123/step1_*.json', 'step1')
print(f'Valid: {result.valid}, Errors: {result.errors}')
"
```

### 效能優化

```bash
# 針對大型資料集優化
export CONCURRENT_REQUESTS=12
export PROCESSING_MODE=economy  # 較快但精度較低

python run.py luigi-flow --input-file data/large.csv \
  --concurrency 12 \
  --processing-mode economy
```

## 疑難排解

### 常見錯誤

#### 1. Luigi 依賴錯誤

```
ImportError: Luigi not available
```

**解決方案：**
```bash
pip install luigi>=3.5.0
```

#### 2. 輸入檔案不存在

```
ClickException: Input file not found: data/input.csv
```

**解決方案：**
```bash
# 確認檔案路徑
ls -la data/input.csv

# 使用絕對路徑
python run.py luigi-flow --input-file /full/path/to/input.csv
```

#### 3. 權限問題

```
PermissionError: [Errno 13] Permission denied: 'data/output'
```

**解決方案：**
```bash
# 確認目錄權限
chmod 755 data/output

# 或使用其他輸出目錄
export OUTPUT_ROOT=/tmp/phase6_output
```

#### 4. Schema 驗證失敗

```
RuntimeError: Output validation failed
```

**解決方案：**
```bash
# 使用非嚴格模式
python run.py luigi-flow --input-file data/input.csv --no-strict

# 或檢查 schema 檔案
ls docs/api/*.schema.json
```

#### 5. Luigi Scheduler 問題

```
luigi.parameter.MissingParameterException
```

**解決方案：**
```bash
# 確認所有必要參數
python run.py luigi-flow --help

# 使用預設配置
cp luigi.cfg.example luigi.cfg
```

### 除錯技巧

#### 啟用詳細輸出

```bash
# 使用 --verbose 標誌
python run.py luigi-flow --input-file data/input.csv --verbose

# 設定 Luigi 除錯級別
export LUIGI_CONFIG_PATH=luigi.cfg
# 在 luigi.cfg 中設定：
# [logging]  
# log_level=DEBUG
```

#### 檢查中間檔案

```bash
# 檢查執行目錄結構
tree data/output/

# 檢查 .done 標記內容
cat data/output/*/step1_*.done | jq '.'

# 驗證個別檔案
python -c "
import json
with open('data/output/run123/step1_*.json') as f:
    data = json.load(f)
print(f'Articles: {len(data[\"relevant_articles\"])}')
"
```

#### 清理和重試

```bash
# 清理 Luigi 狀態
rm -rf logs/luigi/luigi-state.pkl

# 清理特定執行
rm -rf data/output/problematic-run-id/

# 重新執行特定步驟
python run.py luigi-flow --input-file data/input.csv --step step2 --force
```

### 效能調優

#### 記憶體使用

```bash
# 監控記憶體使用
python -c "
import psutil
import os
process = psutil.Process(os.getpid())
print(f'Memory: {process.memory_info().rss / 1024 / 1024:.1f} MB')
"

# 減少記憶體使用
export PROCESSING_MODE=economy
export CONCURRENT_REQUESTS=2
```

#### 磁碟空間

```bash
# 檢查輸出大小
du -sh data/output/

# 清理舊的執行
find data/output/ -name "202404*" -type d -exec rm -rf {} +
```

#### 網路併發

```bash
# 調整爬蟲併發（適用於 live 模式）
export CONCURRENT_REQUESTS=6
export CRAWL_TIMEOUT_S=45

# 監控網路連線
netstat -an | grep :80 | wc -l
```

## ⚠️ 重要注意事項

### Step 2 重用行為  
**系統自動重用機制**：
- Step 2 會跨 run 目錄重用相同 paramhash 的已爬取內容
- 這是基於輸入參數（CSV檔案內容、處理模式、爬蟲模式）自動計算的優化機制
- 重用可大幅節省時間和網路資源，特別是在相同輸入的重複執行中

**查看重用狀況**：
```bash
# 檢查現有內容
find data/output -name "*_abc123_*.jsonl" | head -5

# 查看特定 paramhash 的 Step 2 檔案
ls data/output/*/step2_*_abc123_v1.0.0.*
```

**強制重新爬取**：
```bash
# 方法 1: 使用 FORCE_RECRAWL 環境變數
FORCE_RECRAWL=1 python run.py luigi-flow --input-file data/input.csv

# 方法 2: 使用 --force 參數（會重跑所有步驟）
python run.py luigi-flow --input-file data/input.csv --force

# 方法 3: 刪除特定 paramhash 的檔案
rm data/output/*/step2_*_abc123_v1.0.0.*
rm data/output/*/step2_abc123_v1.0.0.done
```

### Schema 版本管理  
**版本格式要求**：
- ✅ 命令行使用標準 semver: `--schema-version 1.2.0`
- ✅ 檔案名會自動加前綴: `step1_timestamp_hash_v1.2.0.json`
- ❌ 不支援不完整版本號（如 `1.0` 會被嚴格拒絕）

**版本相容性**：
```bash
# 支援的格式
--schema-version 1.0.0    # ✅ 基本版本
--schema-version 1.2.3    # ✅ 功能版本  
--schema-version 2.0.0    # ✅ 重大版本

# 不支援的格式
--schema-version v1.0     # ❌ 帶 v 前綴
--schema-version 1.0      # ❌ 不完整
--schema-version 1        # ❌ 過於簡化
```

### 環境變數隔離
**自動隔離機制**：
- Luigi Tasks 使用 `patched_env()` 臨時修改環境變數（`CRAWL_MODE`、`CONCURRENT_REQUESTS`、`PROCESSING_MODE`）
- 執行完成後自動恢復原值，不會污染全域環境
- 失敗情況下也會正確恢復，保證環境乾淨

**監控環境狀態**：
```bash
# 執行前檢查
echo "CRAWL_MODE: $CRAWL_MODE"
echo "PROCESSING_MODE: $PROCESSING_MODE"

# 執行 Luigi 任務
python run.py luigi-flow --input-file data/input.csv --crawl-mode live

# 執行後驗證（應該與執行前相同）
echo "CRAWL_MODE: $CRAWL_MODE"  
echo "PROCESSING_MODE: $PROCESSING_MODE"
```

---

如需更多協助，請參考：
- [API 契約文檔](API_CONTRACTS.md)
- [檔案格式說明](FILE_FORMATS.md) 
- [CI 驗證指引](CI_VALIDATION.md)
- [GitHub Issues](https://github.com/your-org/phase6-integration/issues)