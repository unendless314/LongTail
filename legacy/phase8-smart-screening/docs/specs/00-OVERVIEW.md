# Phase 8 架構總覽與資料庫設計

## 系統架構總覽

```
Phase 8 = RAW RSS 源 + 索引儲存分離 + 兩階段智能篩選

數據流：
RAW.opml → RSS 抓取 → 內容分離儲存 → 階段1篩選 → 階段2分析 → 項目資料庫
```

## 核心設計原則

### 1. 索引儲存分離
- **SQLite 索引資料庫：** 輕量級，只存元資料和處理狀態
- **檔案系統儲存：** 完整內容按日期目錄分散儲存
- **優勢：** 查詢快速，儲存可擴展，備份靈活

### 2. 兩階段處理
- **階段1：** 標題級快速篩選 (低成本，高吞吐)
- **階段2：** 深度內容分析 (高成本，高精度)
- **優勢：** 成本優化，精準度提升

### 3. 批次處理設計
- **用戶控制節奏：** 每批完成後等待確認
- **錯誤恢復：** 支援中斷續傳
- **進度追蹤：** 完整的批次執行記錄

## 資料庫設計

### 核心索引表

```sql
-- 文章索引 (核心表)
CREATE TABLE articles_index (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    url TEXT UNIQUE NOT NULL,
    lead TEXT,                    -- RSS description (50-200字)
    published TIMESTAMP,
    found_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- 檔案儲存索引
    content_file_path TEXT,       -- 相對路徑: content/2024/09/article_123.txt
    content_hash TEXT UNIQUE,     -- SHA256 hash for deduplication
    content_size INTEGER,         -- 檔案大小 (bytes)
    
    -- 處理狀態追蹤
    stage1_processed BOOLEAN DEFAULT FALSE,
    stage1_result TEXT,           -- "relevant" | "irrelevant" | "uncertain"
    stage1_confidence TEXT,       -- "high" | "medium" | "low" | "unknown"
    stage1_processed_at TIMESTAMP,
    
    stage2_processed BOOLEAN DEFAULT FALSE,
    stage2_data_path TEXT,        -- 結構化資料檔案路徑
    stage2_processed_at TIMESTAMP,
    
    FOREIGN KEY (source_id) REFERENCES sources(id)
);

-- RSS 源管理
CREATE TABLE sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    xml_url TEXT UNIQUE NOT NULL,
    html_url TEXT,
    category TEXT,                -- 來自 OPML 分類
    last_checked TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    active BOOLEAN DEFAULT TRUE
);

-- 批次處理記錄
CREATE TABLE processing_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stage INTEGER NOT NULL,       -- 1 or 2
    batch_size INTEGER NOT NULL,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    articles_processed INTEGER DEFAULT 0,
    success_count INTEGER DEFAULT 0,
    error_count INTEGER DEFAULT 0,
    notes TEXT                    -- 處理備註
);
```

### 關鍵索引設計

```sql
-- 效能優化索引
CREATE INDEX idx_articles_stage1_pending ON articles_index(stage1_processed) 
    WHERE stage1_processed = FALSE;

CREATE INDEX idx_articles_stage2_candidates ON articles_index(stage1_result, stage1_confidence) 
    WHERE stage1_result = 'relevant';

CREATE INDEX idx_articles_published ON articles_index(published DESC);

CREATE INDEX idx_articles_content_hash ON articles_index(content_hash);

CREATE INDEX idx_sources_active ON sources(active) WHERE active = TRUE;
```

## 目錄結構設計

```
phase8-smart-screening/
├── data/
│   ├── index.db              # SQLite 索引資料庫
│   ├── content/              # 原始文章內容
│   │   ├── 2024/
│   │   │   ├── 09/           # 按年月分目錄
│   │   │   │   ├── article_abcd1234.txt
│   │   │   │   └── article_efgh5678.html
│   │   │   └── 10/
│   │   └── ...
│   └── results/              # 階段2結構化結果
│       ├── projects/
│       │   ├── batch_001_projects.json
│       │   └── batch_002_projects.json
│       └── reports/
│           ├── stage1_summary.json
│           └── stage2_summary.json
├── temp/                     # 批次處理臨時檔案
│   ├── batch_progress.txt
│   └── error_logs/
└── raw-base/                 # RAW RSS 資源
    ├── RAW.opml             # 600+ RSS 源定義
    └── scripts/
```

## 模組間依賴關係

```
┌─────────────────┐    ┌─────────────────┐
│  RSS Sources    │───▶│  Storage        │
│  (01)           │    │  (02)           │
└─────────────────┘    └─────────────────┘
                                │
                                ▼
┌─────────────────┐    ┌─────────────────┐
│  Stage1 Filter  │───▶│  Batch Processor│
│  (03)           │    │  (05)           │
└─────────────────┘    └─────────────────┘
                                │
                                ▼
┌─────────────────┐    ┌─────────────────┐
│  Stage2 Analysis│    │  Config/Deploy  │
│  (04)           │    │  (06)           │
└─────────────────┘    └─────────────────┘
```

## 關鍵技術決策

### 1. 為什麼選擇 SQLite？
- **輕量級：** 索引資料庫預期 <100MB
- **零配置：** 不需要額外的資料庫服務
- **ACID 保證：** 批次處理的一致性需求
- **Python 原生支援：** 無額外依賴

### 2. 為什麼檔案系統儲存內容？
- **可擴展性：** 內容增長不影響查詢效能
- **備份靈活性：** 可選擇性備份重要內容
- **成本考量：** 避免資料庫膨脹導致的效能問題

### 3. 為什麼兩階段處理？
- **成本控制：** 階段1篩選可減少 80% 的高成本處理
- **準確率：** 語意分析比關鍵字匹配更準確
- **可控性：** 每階段可獨立優化和監控

## 效能預期

### 資料規模預估
- **文章數量：** 10,000 - 100,000 篇
- **索引資料庫：** 50 - 100 MB
- **內容儲存：** 1 - 10 GB
- **階段1篩選率：** 10-20% (1,000-2,000 篇進入階段2)

### 處理效能目標
- **階段1批次：** 50篇/批，2-3分鐘/批
- **階段2批次：** 10篇/批，5-8分鐘/批
- **資料庫查詢：** <100ms (常用查詢)
- **系統響應：** 用戶操作 <2秒

---
**下一步：** 參考各模組的詳細規格文檔 (01-06)