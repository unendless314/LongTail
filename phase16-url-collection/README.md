# Phase 16 URL Collection Module

**輕量級 RSS 源管理和 URL 收集系統，專為加密項目早期發現系統設計**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 📋 概述

Phase 16 是一個高效的 URL 收集模組，負責從 600+ Web3/加密貨幣 RSS 源中收集和存儲 URL，為後續的 AI 篩選系統（Phase 17）提供乾淨、結構化的數據基礎。

### 🎯 核心功能

- **🔄 OPML → YAML 轉換**：將 ChainFeeds RAW.opml 轉換為結構化配置
- **📊 分類級並行處理**：7 路並行抓取，最大化效能
- **💾 智能 SQLite 存儲**：支援去重、索引優化和批次操作
- **🔍 來源健康管理**：自動降級失效源，確保系統穩定性
- **📈 效能監控**：完整的指標收集和 SLA 監控
- **🏥 條件式請求**：ETag/Last-Modified 支援，減少網路負載

### ⚡ 效能指標

- **處理能力**：600 源 < 10 分鐘
- **記憶體使用**：< 200MB
- **成功率目標**：≥ 85%
- **並發控制**：可配置的分類內並發數

## 🚀 快速開始

### 系統需求

- **Python 3.11+**
- **SQLite** (內建)
- **網路連線** (存取 RSS 源)

### 安裝

```bash
# 克隆專案
cd phase16-url-collection

# 安裝依賴
pip install -r requirements.txt

# 安裝開發依賴 (可選)
pip install -r requirements-dev.txt
```

### 基本使用

```bash
# 1. 轉換 OPML 為 YAML 配置
python scripts/opml_to_yaml.py --input raw-base/RAW.opml --outdir .

# 2. 初始化資料庫
python scripts/init_db.py --db db/rss.db --config-dir .

# 3. 同步配置到資料庫 (修改 YAML 後需要執行)
python scripts/sync_config.py

# 4. 執行 URL 收集
python main.py

# 5. 乾跑模式 (測試用)
python main.py --dry-run
```

## 📚 詳細用法

### 核心命令

#### OPML 轉換
```bash
python scripts/opml_to_yaml.py [OPTIONS]

選項:
  --input PATH     OPML 檔案路徑 (必需)
  --outdir PATH    輸出目錄 (預設: .)
  --help          顯示說明
```

#### 資料庫初始化
```bash
python scripts/init_db.py [OPTIONS]

選項:
  --db PATH           SQLite 資料庫路徑 (預設: db/rss.db)
  --config-dir PATH   配置檔目錄 (預設: .)
  --help             顯示說明
```

#### 配置同步
```bash
python scripts/sync_config.py [OPTIONS]

選項:
  --db PATH               SQLite 資料庫路徑 (預設: db/rss.db)
  --config-dir PATH       配置檔目錄 (預設: config)
  --dry-run              預覽變更而不套用
  --validate-only        僅驗證同步狀態
  --help                 顯示說明

使用方式:
  # 驗證 YAML 與資料庫是否同步
  python scripts/sync_config.py --validate-only

  # 預覽將會進行的變更
  python scripts/sync_config.py --dry-run

  # 同步 YAML 配置到資料庫
  python scripts/sync_config.py
```

#### 主要收集程序
```bash
python main.py [OPTIONS]

選項:
  --dry-run                     模擬執行，不寫入資料庫
  --db PATH                     SQLite 資料庫路徑 (預設: db/rss.db)
  --config-dir PATH             配置檔目錄 (預設: config)
  --log-level LEVEL             日誌級別: DEBUG|INFO|WARNING|ERROR
  --concurrency-per-category N  每分類並發數 (預設: 1)
  --timeout SECONDS             HTTP 請求逾時 (預設: 30)
  --perf-output PATH            效能報告輸出路徑
  --debug-mode                  啟用 DEBUG 模式，保存原始回應
  --health-report PATH          健康報告輸出路徑
  --help                       顯示說明
```

### 配置檔案

#### `categories.yaml`
```yaml
categories:
  1:
    name: "Blockchain News"
    enabled: true
  2:
    name: "DeFi Updates"
    enabled: false  # 停用分類
```

#### `rss-sources.yaml`
```yaml
sources:
  - id: 1
    title: "CoinDesk"
    xml_url: "https://www.coindesk.com/arc/outboundfeeds/rss/"
    html_url: "https://www.coindesk.com"
    category_id: 1
    enabled: true

  - id: 2
    title: "Disabled Source"
    xml_url: "https://example.com/feed.xml"
    html_url: "https://example.com"
    category_id: 1
    enabled: false  # 停用來源
```

### 環境變數配置

建立 `.env` 檔案：
```bash
LOG_LEVEL=INFO
DB_PATH=db/rss.db
CONFIG_DIR=config
CONCURRENCY_PER_CATEGORY=1
HTTP_TIMEOUT=30
MAX_RETRIES=3
```

## 🏗️ 架構設計

### 資料流程

```
RAW.opml → YAML 配置 → 資料庫初始化 → RSS 抓取 → SQLite 存儲
```

### 模組結構

```
phase16-url-collection/
├── main.py                 # 主控制器
├── scripts/                # 初始化腳本
│   ├── opml_to_yaml.py    # OPML 轉換
│   ├── init_db.py         # 資料庫初始化
│   └── schema.sql         # 資料庫 Schema
├── lib/                   # 核心程式庫
│   ├── config.py         # 配置載入
│   ├── db.py             # 資料庫管理
│   ├── fetcher.py        # RSS 抓取器
│   ├── models.py         # 資料模型
│   ├── metrics.py        # 效能監控
│   ├── logging_config.py # 日誌系統
│   └── source_health.py  # 健康管理
├── tests/                # 測試套件
├── config/               # 配置檔案
├── db/                   # SQLite 存儲
└── logs/                 # 應用程式日誌
```

### 資料庫設計

#### 核心表格

- **`categories`**: RSS 來源分類
- **`sources`**: RSS 來源清單和健康狀態
- **`urls`**: 收集的 URL 和 LLM 評估結果

#### 關鍵索引

```sql
-- 效能索引
CREATE INDEX idx_sources_category_enabled ON sources(category_id, enabled);
CREATE INDEX idx_urls_source_published ON urls(source_id, published DESC);
CREATE INDEX idx_urls_evaluation ON urls(result, evaluated_at);
```

## 🧪 測試

### 執行測試套件

```bash
# 執行所有測試
python -m pytest

# 執行特定測試文件
python -m pytest tests/test_fetcher.py -v

# 執行整合測試
python -m pytest tests/test_integration.py -v

# 測試覆蓋率
python -m pytest --cov=lib --cov-report=html
```

### 測試結構

- **`test_opml_parser.py`**: OPML 解析和 YAML 生成測試
- **`test_fetcher.py`**: RSS 抓取器和 Mock HTTP 測試
- **`test_db.py`**: 資料庫操作和約束測試
- **`test_integration.py`**: 端到端流程和效能測試

### 執行簡單測試

```bash
# 快速整合測試
python tests/test_pipeline.py
```

## 📊 監控和日誌

### 日誌系統

- **主要日誌**: `logs/url_collection.log` (輪轉 10MB×5)
- **效能日誌**: `logs/performance.log` (獨立)
- **錯誤日誌**: `logs/errors.log` (ERROR 級別以上)
- **原始回應**: `logs/raw/` (DEBUG 模式)

### 效能監控

```bash
# 輸出效能報告
python main.py --perf-output logs/performance.json

# 輸出健康報告
python main.py --health-report logs/health.json
```

### 健康狀態分類

- **💚 HEALTHY**: 正常運作
- **💛 DEGRADED**: 偶爾失敗 (3+ 錯誤)
- **🧡 FAILING**: 持續失敗 (6+ 錯誤)
- **❤️ DISABLED**: 自動停用 (10+ 錯誤)

## 🔧 故障排除

### 常見問題

#### 1. 來源抓取失敗
```bash
# 檢查來源健康狀態
python main.py --health-report logs/health.json

# 啟用 DEBUG 模式
python main.py --debug-mode --log-level DEBUG
```

#### 2. 效能問題
```bash
# 調整並發數
python main.py --concurrency-per-category 2

# 效能分析
python main.py --perf-output logs/perf.json
```

#### 3. 資料庫問題
```bash
# 檢查資料庫健康
python -c "
import asyncio
from lib.db import DatabaseManager
async def check():
    db = DatabaseManager('db/rss.db')
    print(await db.health_check())
    print(await db.get_database_info())
asyncio.run(check())
"
```

### 日誌分析

```bash
# 查看最新錯誤
tail -f logs/errors.log

# 查看效能統計
tail -f logs/performance.log

# 搜尋特定來源問題
grep "source_id=123" logs/url_collection.log
```

## 🔄 維護操作

### 定期維護

```bash
# 清理舊 URL (保留 90 天)
python -c "
import asyncio
from lib.db import DatabaseManager
async def cleanup():
    db = DatabaseManager('db/rss.db')
    deleted = await db.cleanup_old_urls(days_old=90)
    print(f'清理了 {deleted} 個舊 URL')
asyncio.run(cleanup())
"

# 備份資料庫
cp db/rss.db db/backup_$(date +%Y%m%d).db

# 輪轉日誌
find logs/ -name "*.log.*" -mtime +30 -delete
```

### 配置更新

```bash
# 重新載入配置
python scripts/opml_to_yaml.py --input raw-base/RAW.opml --outdir .
python scripts/init_db.py --db db/rss.db --config-dir .

# 同步 YAML 配置變更到資料庫
python scripts/sync_config.py --validate-only  # 檢查是否需要同步
python scripts/sync_config.py --dry-run        # 預覽變更
python scripts/sync_config.py                  # 執行同步

# 驗證配置
python -c "from lib.config import load_config; print('配置有效')"
```

## 🔗 整合指南

### Phase 17 LLM 篩選整合

```python
# 讀取未評估的 URL
from lib.db import DatabaseManager

async def get_urls_for_evaluation():
    db = DatabaseManager('db/rss.db')
    urls = await db.get_unevaluated_urls(limit=100)
    return urls

# 更新評估結果
async def update_evaluation_results(evaluations):
    db = DatabaseManager('db/rss.db')
    await db.batch_update_url_evaluations(evaluations)
```

### 監控系統整合

```python
# 讀取效能指標
import json
with open('logs/performance.json') as f:
    metrics = json.load(f)
    sla_compliance = metrics['performance_summary']['sla_compliance']
```

## 📈 效能優化

### 建議配置

**輕負載** (< 100 源):
```bash
python main.py --concurrency-per-category 1 --timeout 30
```

**中負載** (100-300 源):
```bash
python main.py --concurrency-per-category 2 --timeout 20
```

**重負載** (300+ 源):
```bash
python main.py --concurrency-per-category 3 --timeout 15
```

### 效能調校

1. **並發數調整**: 根據網路條件調整 `--concurrency-per-category`
2. **逾時設定**: 網路不穩定時增加 `--timeout`
3. **記憶體優化**: 使用 WAL 模式的 SQLite 配置
4. **快取優化**: 確保 ETag/Last-Modified 標頭正常運作

## 🤝 貢獻指南

### 開發環境設定

```bash
# 克隆專案
git clone <repository-url>
cd phase16-url-collection

# 安裝開發依賴
pip install -r requirements-dev.txt

# 設定 pre-commit hook
pre-commit install
```

### 程式碼品質

- **測試覆蓋率**: > 80%
- **函數長度**: < 50 行
- **型別提示**: 所有公開 API
- **文檔字串**: 所有模組和函數

### 提交流程

1. 分支開發: `git checkout -b feature/your-feature`
2. 執行測試: `python -m pytest`
3. 程式碼檢查: `pre-commit run --all-files`
4. 提交變更: `git commit -m "feat: your feature"`
5. 推送分支: `git push origin feature/your-feature`

## 📄 授權

本專案採用 [MIT 授權](https://opensource.org/licenses/MIT)。

## 🔮 未來擴展

### 計劃功能

- **動態排程**: 基於 `fetch_interval_minutes` 的智能排程
- **分散式處理**: 支援多節點水平擴展
- **HTTP API**: RESTful API 提供即時查詢
- **即時監控**: WebSocket 推送即時狀態更新
- **機器學習**: 自動化來源品質評估

### Phase 17 準備

- **LLM 評估欄位**: `result`, `confidence`, `evaluated_at` 已預留
- **批次處理 API**: 支援大量 URL 的批次評估
- **狀態追蹤**: 完整的評估生命週期管理

---

**Phase 16 URL Collection Module** - 建立於簡潔性和效能之間的完美平衡 🚀