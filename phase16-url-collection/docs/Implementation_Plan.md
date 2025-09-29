# Phase 16 URL Collection Module - Implementation Plan

## 項目概述

### 核心目標
建立輕量級 URL 收集系統，處理 600+ Web3 RSS 源，為 Phase 17 LLM 篩選模塊提供乾淨的數據基礎。

### 成功指標
- **效能目標**：10 分鐘內處理完 600 個來源
- **數據完整性**：SQLite 數據去重和完整性保證
- **可擴展性**：為 LLM 評估預留數據結構
- **可靠性**：錯誤隔離，失效來源不影響整體流程
- **可維護性**：模組化設計，配置驅動的來源管理

### 架構理念
- **MVP 優先**：避免過度工程化，專注核心功能
- **配置驅動**：透過 YAML 管理來源和分類
- **錯誤隔離**：失效來源自動降級，不阻斷整體流程
- **漸進優化**：基於實際使用經驗迭代改進

## 項目結構

### 目錄架構
```
phase16-url-collection/
├── main.py                    # 主控制器（200 行）
├── requirements.txt           # 依賴管理
├── .env.example              # 環境變數模板
├── .gitignore                # 忽略規則
├── scripts/
│   ├── opml_to_yaml.py       # OPML→YAML 轉換（150 行）
│   ├── init_db.py            # 資料庫初始化（100 行）
│   └── schema.sql            # 資料庫 Schema 定義
├── lib/
│   ├── __init__.py
│   ├── config.py             # 配置載入（80 行）
│   ├── db.py                 # 資料庫操作（200 行）
│   ├── fetcher.py            # RSS 抓取器（250 行）
│   ├── models.py             # 數據模型（120 行）
│   ├── metrics.py            # 效能監控（150 行）
│   ├── logging_config.py     # 日誌配置（100 行）
│   └── source_health.py      # 來源健康管理（120 行）
├── config/                   # 配置文件目錄
│   ├── categories.yaml       # 7 個分類配置
│   └── rss-sources.yaml      # 600+ 來源配置
├── docs/                     # 本 phase 專用文檔
│   ├── API.md               # API 介面文檔
│   ├── SCHEMA.md            # 資料庫設計文檔
│   └── TROUBLESHOOTING.md   # 故障排除指南
├── tests/                   # 測試目錄
│   ├── __init__.py
│   ├── fixtures/            # 測試數據
│   ├── test_opml_parser.py
│   ├── test_fetcher.py
│   ├── test_db.py
│   └── test_integration.py
├── db/                      # SQLite 存儲（gitignored）
├── logs/                    # 日誌存儲（gitignored）
│   └── raw/                 # DEBUG 原始回應
└── tests/test_pipeline.py   # 整合測試腳本
```

### 配置管理設計
- **ASCII 命名**：使用 `config/` 而非 `配置文件/`，符合工具相容性
- **啟用控制**：透過 `enabled: false` 停用來源，不刪除配置
- **ID 一致性**：YAML 中的 `id` 與資料庫主鍵對應
- **分類並行**：基於 `category_id` 實現 7 路並行處理

## 開發里程碑

### Day 1: 基礎架構
**目標**：建立項目骨架和 OPML 解析功能

1. **項目初始化**
   - 建立目錄結構和基本檔案
   - 設定 `requirements.txt` 和 `.env.example`
   - 建立 `.gitignore` 忽略 `db/`, `logs/`, `.env`

2. **OPML 解析模組**
   - `scripts/opml_to_yaml.py`：解析 `raw-base/RAW.opml`
   - 生成 `config/categories.yaml` 和 `config/rss-sources.yaml`
   - 支援增量更新，保留既有 ID 和 enabled 狀態

**交付物**：
- 完整項目結構
- OPML 轉 YAML 工具
- 初始配置檔案

### Day 2: 資料庫設計
**目標**：建立 SQLite 資料庫和配置載入系統

1. **資料庫架構**
   - **`scripts/schema.sql`**：Schema 唯一來源，包含 PRAGMA 設定
   - **`scripts/init_db.py`**：讀取並執行 schema.sql
   - **測試同步**：所有測試 fixtures 使用同一個 schema.sql
   - 索引優化和外鍵約束設定

2. **配置管理系統**
   - `lib/config.py`：YAML 載入和驗證
   - 環境變數覆寫機制
   - enabled 狀態過濾邏輯

**交付物**：
- 完整資料庫 Schema
- 配置載入系統
- 基本驗證機制

### Day 3: 核心抓取邏輯
**目標**：實作 RSS 抓取和並行處理框架

1. **RSS 抓取器基礎**
   - `lib/fetcher.py`：aiohttp + asyncio 架構
   - 條件式請求支援（ETag, Last-Modified）
   - 基本錯誤處理和重試邏輯

2. **並行處理框架**
   - 分類級並行（7 workers）
   - 組內可配置並發控制（CONCURRENCY_PER_CATEGORY）
   - 錯誤隔離機制

**交付物**：
- 基本抓取功能
- 並行處理架構
- 初步錯誤處理

### Day 4: 數據處理和存儲
**目標**：完善內容處理和資料庫操作

1. **內容處理**
   - `lib/models.py`：數據模型定義
   - RSS 解析和內容清洗
   - 時間格式標準化

2. **資料庫操作**
   - `lib/db.py`：優化的 SQLite 管理
   - 批次插入和去重邏輯
   - WAL 模式和效能調校

**交付物**：
- 完整數據處理流程
- 優化的資料庫操作
- LLM 評估欄位預留

### Day 5: 整合和監控
**目標**：系統整合和效能監控實作

1. **主程式整合**
   - `main.py`：完整流程串接
   - CLI 參數處理和 async 結構
   - 乾跑模式和錯誤處理

2. **監控和日誌**
   - `lib/metrics.py`：效能指標收集
   - `lib/logging_config.py`：完整日誌系統
   - `lib/source_health.py`：來源健康管理

**交付物**：
- 完整可執行系統
- 效能監控機制
- 詳細日誌輸出

### Day 6: 測試和驗證
**目標**：測試覆蓋率和效能驗證

1. **單元測試**
   - 各模組功能測試
   - Mock HTTP 和資料庫測試
   - 邊界條件驗證

2. **整合測試**
   - 端到端流程測試
   - 效能基準測試（600 源 < 10 分鐘）
   - 錯誤場景測試

**交付物**：
- 完整測試套件
- 效能驗證報告
- 使用說明文檔

## 技術規格詳述

### 資料庫設計

#### 完整 SQLite Schema（scripts/schema.sql）

**重要**：`scripts/schema.sql` 作為唯一 Schema 來源，供 `init_db.py` 和測試使用

```sql
-- Phase 16 URL Collection Database Schema
-- 此檔案為 Schema 唯一來源，所有初始化腳本和測試都使用此檔案

-- 效能和一致性設定（必須在建表前執行）
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA cache_size = -20000;
PRAGMA temp_store = memory;
PRAGMA mmap_size = 268435456;

-- Table 1: categories (7 個分類)
CREATE TABLE categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    enabled BOOLEAN NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table 2: sources (600+ RSS 來源)
CREATE TABLE sources (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    xml_url TEXT NOT NULL UNIQUE,
    html_url TEXT,
    category_id INTEGER NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT 1,

    -- HTTP 快取欄位
    etag TEXT,
    last_modified TEXT,

    -- 監控欄位
    fetch_interval_minutes INTEGER DEFAULT 60,
    last_success_at TIMESTAMP,
    last_error_at TIMESTAMP,
    error_count INTEGER DEFAULT 0,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES categories(id)
);

-- Table 3: urls (實際收集的 URL)
CREATE TABLE urls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    summary TEXT,
    description_raw TEXT,
    author TEXT,
    published TIMESTAMP,
    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- LLM 評估欄位（Phase 17 預留）
    result TEXT CHECK(result IN ('relevant','irrelevant','uncertain') OR result IS NULL),
    confidence TEXT CHECK(confidence IN ('high','medium','low') OR confidence IS NULL),
    evaluated_at TIMESTAMP,
    content_hash TEXT,

    FOREIGN KEY (source_id) REFERENCES sources(id)
);

-- 效能索引
CREATE INDEX idx_sources_category_enabled ON sources(category_id, enabled);
CREATE INDEX idx_sources_last_success ON sources(last_success_at DESC);
CREATE INDEX idx_urls_source_published ON urls(source_id, published DESC);
CREATE INDEX idx_urls_collected_recent ON urls(collected_at DESC);
CREATE INDEX idx_urls_evaluation ON urls(result, evaluated_at);
```

#### 資料庫連線策略

**設計決策**：使用標準庫 `sqlite3` + `asyncio.to_thread`，不引入 `aiosqlite`

**理由**：
- 當前設計採用單執行緒 SQLite 連線
- `asyncio.to_thread` 足以處理非同步需求
- 避免額外依賴，降低複雜度
- WAL 模式已支援並發讀取

**優化配置**：
- **WAL 模式**：支援並發讀取，提升效能
- **記憶體調校**：20MB 快取，temp_store=memory，256MB mmap
- **讀寫分離**：讀取操作並發，寫入操作加鎖
- **批次處理**：使用 INSERT OR IGNORE 避免重複

```python
# 連線管理示例
import sqlite3
import asyncio
from functools import partial

async def execute_query(db_path: str, query: str, params=None):
    """使用 asyncio.to_thread 包裝 sqlite3 操作"""
    def _execute():
        with sqlite3.connect(db_path) as conn:
            cursor = conn.execute(query, params or [])
            return cursor.fetchall()

    return await asyncio.to_thread(_execute)
```

### 並行處理架構

#### 分類級並行設計
```python
async def fetch_all_categories():
    """動態讀取啟用分類，支援 ID 變動"""
    enabled_categories = await db.get_enabled_categories()

    async with asyncio.TaskGroup() as tg:
        for category in enabled_categories:
            sources = await db.get_enabled_sources_by_category(category.id)
            if sources:
                task = tg.create_task(
                    fetch_category_sources(category.id, sources)
                )
```

#### 組內並發控制
```python
async def fetch_category_sources(category_id: int, sources: List[Source]):
    """支援 CONCURRENCY_PER_CATEGORY 的並發控制"""
    concurrency = int(os.getenv('CONCURRENCY_PER_CATEGORY', '1'))
    semaphore = asyncio.Semaphore(concurrency)

    async with aiohttp.ClientSession() as session:
        async with asyncio.TaskGroup() as tg:
            for source in sources:
                task = tg.create_task(
                    fetch_with_semaphore(semaphore, session, source)
                )
```

### 重試策略

#### 智能重試配置
- **重試次數**：最多 3 次，符合 SLA 要求（<30秒/來源）
- **退避策略**：指數退避 + 隨機抖動，避免雷鳴群效應
- **錯誤分類**：只重試暫時性錯誤（5xx, 超時），跳過 4xx 錯誤

```python
class RetryConfig:
    MAX_RETRIES = 3              # 每個來源最多重試 3 次
    BASE_DELAY = 1.0             # 基礎延遲 1 秒
    BACKOFF_FACTOR = 2           # 指數退避因子
    JITTER = 0.5                 # 隨機抖動

    # 錯誤分類
    RETRYABLE_STATUS = {500, 502, 503, 504, 408, 429}
    NON_RETRYABLE_STATUS = {400, 401, 403, 404, 410}
```

#### 延遲計算公式
```python
delay = (BASE_DELAY * (BACKOFF_FACTOR ** attempt) +
         random.uniform(0, JITTER))
```

### 來源健康管理

#### 健康狀態分類
- **HEALTHY**：正常運作
- **DEGRADED**：偶爾失敗（1-2 次連續錯誤）
- **FAILING**：持續失敗（3-9 次連續錯誤）
- **DISABLED**：自動停用（10+ 次連續錯誤）

#### 自動降級機制
```python
class HealthManager:
    DEGRADED_THRESHOLD = 3       # 3 次連續失敗 → 降級
    DISABLED_THRESHOLD = 10      # 10 次連續失敗 → 停用
    RECOVERY_WINDOW = 24         # 24 小時內成功可重置計數
```

### 效能監控系統

#### 核心指標收集
- **時間統計**：整體執行時間、單次抓取延遲
- **成功率統計**：成功/失敗/跳過（304）比例
- **延遲分析**：平均值、P95、P99 分位數
- **健康統計**：各健康狀態來源分布

#### 安全統計計算
```python
def _safe_quantile(self, values: List[float], quantile: float) -> float:
    """安全的分位數計算，避免樣本數不足錯誤"""
    if len(values) < 2:
        return values[0] if values else 0.0

    try:
        quantiles = statistics.quantiles(values, n=100)
        index = int(quantile * 100) - 1
        return quantiles[index] if 0 <= index < len(quantiles) else 0.0
    except statistics.StatisticsError:
        return values[0] if values else 0.0
```

### 日誌系統設計

#### 多層級日誌架構
- **主要日誌**：`logs/url_collection.log`（輪轉，10MB×5）
- **效能日誌**：`logs/performance.log`（不傳播，避免重複）
- **錯誤日誌**：`logs/errors.log`（ERROR 級別以上）
- **原始回應**：`logs/raw/`（DEBUG 模式，故障排除用）

#### 關鍵事件追蹤
- 抓取開始/完成：來源、延遲、狀態碼、URL 數量
- 資料庫寫入：插入數量、重複跳過、寫入時間
- 健康狀態變化：來源降級、自動停用事件

## 測試策略

### 單元測試
- **OPML 解析**：各種 OPML 格式和邊界條件
- **配置驗證**：YAML schema 驗證和錯誤處理
- **資料庫操作**：插入、去重、約束檢查
- **抓取邏輯**：Mock HTTP 回應，重試機制測試

### 整合測試
- **端到端流程**：小型 YAML fixture → Mock RSS → 資料庫驗證
- **並發安全性**：多工作者同時寫入資料庫
- **錯誤復原**：網路中斷、資料庫鎖定等場景

### 效能測試
- **負載測試**：600 來源在 10 分鐘內完成
- **記憶體監控**：確保峰值使用量 < 200MB
- **並發測試**：不同 CONCURRENCY_PER_CATEGORY 設定

### 測試數據管理

**重要**：確保測試與生產環境 Schema 一致性

```python
@pytest.fixture
def test_db():
    """臨時測試資料庫 - 使用與生產環境相同的 schema.sql"""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name

    # 關鍵：使用相同的 schema.sql 檔案，確保測試與生產一致
    conn = sqlite3.connect(db_path)
    with open('scripts/schema.sql', 'r', encoding='utf-8') as schema_file:
        conn.executescript(schema_file.read())
    conn.close()

    yield db_path
    os.unlink(db_path)

@pytest.fixture
def sample_opml():
    """鎖定的 OPML 樣本數據"""
    # 使用固定的 OPML 內容，避免測試期間 raw-base/RAW.opml 變更影響
    return """<?xml version="1.0" encoding="UTF-8"?>
    <opml version="1.0">
        <head><title>Test Feed</title></head>
        <body>
            <outline text="Category 1" title="Category 1">
                <outline text="Test Source" title="Test Source"
                         type="rss" xmlUrl="https://example.com/feed.xml"
                         htmlUrl="https://example.com" />
            </outline>
        </body>
    </opml>"""
```

## 部署和配置

### 環境需求
- **Python 版本**：3.11+（透過 pyproject.toml 約束）
- **記憶體需求**：< 200MB
- **磁碟空間**：SQLite + 日誌約 100MB
- **網路要求**：能存取 600+ RSS 源

### 依賴管理策略

#### requirements.txt（生產依賴）
```txt
# Phase 16 URL Collection Dependencies
# 注意：不包含 python_requires，該約束放在 pyproject.toml

# Core dependencies - 嚴格版本控制避免破壞性更新
aiohttp>=3.9,<4.0
feedparser>=6.0.10,<7.0
pyyaml>=6.0,<7.0
python-dotenv>=1.0.0,<2.0

# 標準庫 sqlite3 + asyncio.to_thread（無需 aiosqlite）
# 採用單執行緒 SQLite 連線配合 asyncio 包裝
```

#### pyproject.toml（專案配置）
```toml
[project]
name = "phase16-url-collection"
requires-python = ">=3.11"

[tool.pytest.ini_options]
addopts = "-v --tb=short"
testpaths = ["tests"]
```

#### 測試依賴（requirements-dev.txt）
```txt
# Development and testing dependencies
pytest>=7.0.0,<8.0
pytest-asyncio>=0.21.0,<1.0
pytest-mock>=3.10.0,<4.0
```

### 環境變數配置
```bash
# .env.example
LOG_LEVEL=INFO
DB_PATH=db/rss.db
CONFIG_DIR=config
CONCURRENCY_PER_CATEGORY=1
HTTP_TIMEOUT=30
MAX_RETRIES=3
```

### 執行命令
```bash
# 初始化設定
python scripts/opml_to_yaml.py --input raw-base/RAW.opml --outdir config
python scripts/init_db.py --db db/rss.db --config-dir config

# 主要執行
python main.py --log-level INFO --perf-output logs/perf.json

# 測試執行
python main.py --dry-run
```

### CLI 介面設計
```python
def parse_args():
    parser = argparse.ArgumentParser(description='Phase 16 URL Collection')
    parser.add_argument('--dry-run', action='store_true', help='模擬執行，不寫入資料庫')
    parser.add_argument('--db', default='db/rss.db', help='資料庫路徑')
    parser.add_argument('--config-dir', default='config', help='配置檔目錄')
    parser.add_argument('--log-level', default='INFO', help='日誌級別')
    parser.add_argument('--perf-output', help='效能報告輸出路徑')
    return parser.parse_args()
```

## 風險評估和緩解策略

### 高風險項目

#### 1. 網路不穩定
**風險**：600 個來源中可能 30% 失效或超時
**緩解策略**：
- 錯誤隔離：失效來源不阻斷其他分類
- 智能重試：指數退避 + 錯誤分類
- 自動降級：連續失敗自動停用
- 健康監控：實時統計成功率

#### 2. RSS 格式多樣性
**風險**：解析失敗導致數據缺失
**緩解策略**：
- 使用成熟的 feedparser 庫
- 詳細錯誤日誌記錄解析失敗原因
- 寬鬆解析策略，容忍部分欄位缺失
- 原始回應保存供故障排除

#### 3. 並行處理複雜度
**風險**：死鎖、資源競爭
**緩解策略**：
- 分類級並行，降低複雜度
- 讀寫鎖分離，避免並發寫入
- 組內可配置並發度
- 詳細日誌追蹤並行執行

### 中風險項目

#### 1. 資料庫效能
**風險**：大量 INSERT 操作可能緩慢
**緩解策略**：
- WAL 模式 + 效能調校
- 批次插入操作
- 適當索引設計
- INSERT OR IGNORE 避免重複檢查

#### 2. 記憶體使用
**風險**：同時處理太多數據超過 200MB 限制
**緩解策略**：
- 流式處理，避免大量數據暫存
- 及時釋放 HTTP 回應內容
- 分批寫入資料庫
- 記憶體使用監控

### 低風險項目

#### 1. OPML 解析
**風險評估**：標準格式，已有成熟工具
**預防措施**：基本格式驗證和錯誤處理

#### 2. YAML 配置
**風險評估**：簡單結構，驗證機制完善
**預防措施**：Schema 驗證和預設值處理

## 品質保證

### 代碼品質標準
- **函式長度**：< 50 行
- **複雜度控制**：每個模組職責單一
- **錯誤處理**：所有外部調用都有 try-catch
- **日誌完整性**：關鍵操作都有追蹤記錄

### 效能要求
- **SLA 遵循**：600 來源 < 10 分鐘
- **記憶體限制**：峰值使用 < 200MB
- **成功率目標**：> 85% 來源成功抓取
- **並發效能**：支援 1-5 個組內並發

### 文檔交付
- **README.md**：安裝和使用說明
- **docs/API.md**：內部模組介面文檔
- **docs/SCHEMA.md**：資料庫設計文檔
- **docs/TROUBLESHOOTING.md**：故障排除指南

## 後續整合準備

### Phase 17 LLM 篩選介接
- **數據格式**：URL 表中預留 `result`, `confidence`, `evaluated_at` 欄位
- **批次處理**：支援批次讀取未評估的 URL
- **狀態更新**：提供 API 更新 LLM 評估結果

### 擴展性考量
- **水平擴展**：目前單程序設計，如需擴展可考慮分散式隊列
- **來源增長**：YAML 配置支援動態添加新來源
- **分類細化**：資料庫設計支援分類層級擴展

### 監控整合
- **健康檢查**：提供基本的來源健康統計
- **告警準備**：成功率低於閾值時的通知機制
- **效能基準**：建立效能基線供後續優化參考

---

**最終總結**：此實作規劃基於 MVP 原則，在保持簡潔性的同時確保生產環境的健壯性。重試策略確保 SLA 達成，SQLite 優化支援並發處理，健康管理避免失效來源影響整體效能。所有設計決策都經過架構師和 PM 的反饋驗證，技術風險已充分評估和緩解。