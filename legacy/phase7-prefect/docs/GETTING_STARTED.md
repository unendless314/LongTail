# Phase 7 快速開始指南

## 環境準備

### 1. 系統要求
- Python 3.9+
- 至少 4GB RAM
- 網路連接（用於 API 呼叫和爬蟲）

### 2. 安裝依賴
```bash
cd phase7-prefect
pip install -r requirements.txt
```

### 3. 環境配置
```bash
# 複製環境配置模板
cp .env.example .env

# 編輯配置文件
nano .env
```

#### 必填配置項
```env
# OpenAI API Key (必填)
OPENAI_API_KEY=sk-your-key-here

# 輸入文件路徑
PHASE1_INPUT_PATH=data/input/phase1_articles.csv

# 預算設定
MAX_BUDGET_USD=50.0
```

## 準備測試資料

### 建立輸入資料
```bash
mkdir -p data/input

# 準備 Phase 1 CSV 文件
# 確保包含以下欄位：title, link, published_date, description
```

#### Phase 1 CSV 格式範例
```csv
title,link,published_date,description
"Bitcoin ETF Approval Signals New Era",https://example.com/article1,2024-01-15,"..."
"DeFi Protocol Launches on Arbitrum",https://example.com/article2,2024-01-15,"..."
```

## 運行流程

### 1. 乾跑模式（推薦首次使用）
```bash
# 不使用 API，使用 mock 數據測試流程
python -c "
from src.phase7.flows.main import phase7_analysis_pipeline
result = phase7_analysis_pipeline(dry_run=True)
print(f'Dry run completed: {result[\"run_id\"]}')
"
```

### 2. 完整運行
```bash
# 使用實際 API 進行分析
python -m phase7.flows.main
```

### 3. 自定義參數運行
```python
from src.phase7.flows.main import phase7_analysis_pipeline

result = phase7_analysis_pipeline(
    input_file="data/input/custom_articles.csv",
    max_budget=25.0,  # 自定義預算
    dry_run=False
)
```

## 結果查看

### 輸出目錄結構
基於 Prefect 檔案傳遞最佳實踐，所有中間結果和最終結果都以 JSON 檔案存儲：

```
data/output/{run_id}/
├── step1_filtered_{timestamp}.json     # Step 1 AI 篩選結果
├── step2_crawled_{timestamp}.json      # Step 2 爬蟲內容
├── step3_projects_{timestamp}.json     # Step 3 發現的項目
├── budget_report.json                  # 預算使用報告
└── run_metadata.json                   # 執行元數據
```

**檔案傳遞優勢**：
- 避免 Prefect 大數據記憶體問題
- JSON 檔案可直接檢視和分析
- 支援 Prefect checkpointing 和快取
- 採用成熟穩定的檔案格式設計

### 結果檢查
```bash
# 查看最新運行結果
ls -la data/output/

# 檢查 Step 1 篩選結果
cat data/output/{run_id}/step1_filtered_{timestamp}.json | jq '.metadata'
cat data/output/{run_id}/step1_filtered_{timestamp}.json | jq '.relevant_articles | length'

# 檢查 Step 2 爬蟲結果  
cat data/output/{run_id}/step2_crawled_{timestamp}.json | jq '.metadata'
cat data/output/{run_id}/step2_crawled_{timestamp}.json | jq '.crawled_articles | map(select(.crawl_status == "success")) | length'

# 檢查 Step 3 項目發現
cat data/output/{run_id}/step3_projects_{timestamp}.json | jq '.discovered_projects'
cat data/output/{run_id}/step3_projects_{timestamp}.json | jq '.discovered_projects | length'

# 檢查預算使用
cat data/output/{run_id}/budget_report.json | jq '.total_spent'
cat data/output/{run_id}/budget_report.json | jq '.utilization_pct'

# 檢查運行總結
cat data/output/{run_id}/run_metadata.json | jq '.summary'
```

## Prefect UI 監控

### 啟動 Prefect Server (可選)
```bash
# 啟動本地 Prefect server
prefect server start

# 瀏覽器訪問
open http://127.0.0.1:4200
```

### 查看流程狀態
- 流程執行歷史
- 任務執行詳情
- 日誌和錯誤信息
- 性能指標

## 常見問題

### Q1: OpenAI API 錯誤
```
檢查 API key 是否正確設定
確認帳戶有足夠額度
檢查網路連接
```

### Q2: 爬蟲失敗
```
檢查目標網站是否可訪問
確認速率限制設定合理
查看錯誤日誌詳細信息
```

### Q3: 預算超支
```
降低 MAX_BUDGET_USD 設定
使用 dry_run=True 測試
檢查 API 計費邏輯
```

## 下一步

1. 查看 [ARCHITECTURE.md](ARCHITECTURE.md) 了解系統設計
2. 閱讀 [API_INTEGRATION.md](API_INTEGRATION.md) 實現 AI 整合
3. 參考 [DEPLOYMENT.md](DEPLOYMENT.md) 進行生產部署