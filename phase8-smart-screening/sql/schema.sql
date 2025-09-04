-- Phase 8 Smart Screening 資料庫 Schema
-- 索引儲存分離架構：SQLite 索引 + 檔案系統內容儲存

-- ============================================
-- 核心表結構
-- ============================================

-- RSS 源管理表
CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    xml_url TEXT UNIQUE NOT NULL,
    html_url TEXT,
    category TEXT,                -- 來自 OPML 分類
    description TEXT,             -- RSS 源描述
    last_checked TIMESTAMP,
    last_success TIMESTAMP,       -- 上次成功抓取時間
    error_count INTEGER DEFAULT 0, -- 連續錯誤次數
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    active BOOLEAN DEFAULT TRUE
);

-- 文章索引表 (核心表)
CREATE TABLE IF NOT EXISTS articles_index (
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
    
    -- 階段1處理狀態
    stage1_processed BOOLEAN DEFAULT FALSE,
    stage1_result TEXT CHECK (stage1_result IN ('relevant', 'irrelevant', 'uncertain', 'error')),
    stage1_confidence TEXT CHECK (stage1_confidence IN ('high', 'medium', 'low', 'unknown')),
    stage1_processed_at TIMESTAMP,
    
    -- 階段2處理狀態
    stage2_processed BOOLEAN DEFAULT FALSE,
    stage2_data_path TEXT,        -- 結構化資料檔案路徑 (備案用)
    stage2_processed_at TIMESTAMP,
    
    FOREIGN KEY (source_id) REFERENCES sources(id)
);

-- 階段2結果表 (新增 - 實現雙重儲存策略)
CREATE TABLE IF NOT EXISTS stage2_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id INTEGER NOT NULL,
    
    -- 核心項目資訊
    project_name TEXT,
    token_symbol TEXT,
    blockchain TEXT,
    launch_type TEXT CHECK (launch_type IN ('IDO', 'ICO', 'Airdrop', 'TGE', 'Listing', 'Other')),
    project_description TEXT,
    launch_date DATE,
    funding_amount TEXT,          -- 融資金額
    
    -- 官方連結 (JSON 格式儲存)
    official_links TEXT,          -- JSON: {"website": "...", "twitter": "...", "telegram": "..."}
    
    -- 其他項目資訊
    key_features TEXT,            -- JSON 陣列: ["feature1", "feature2"]
    team_info TEXT,
    partnerships TEXT,            -- JSON 陣列: ["partner1", "partner2"]
    token_supply TEXT,
    
    -- 提取元資料
    full_result_json TEXT,        -- 完整結果 JSON (容災備份)
    extraction_confidence TEXT CHECK (extraction_confidence IN ('high', 'medium', 'low')),
    extraction_notes TEXT,
    
    -- 備案檔案路徑
    backup_file_path TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (article_id) REFERENCES articles_index(id)
);

-- 批次處理記錄表
CREATE TABLE IF NOT EXISTS processing_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stage INTEGER NOT NULL CHECK (stage IN (1, 2)),
    batch_size INTEGER NOT NULL,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    articles_processed INTEGER DEFAULT 0,
    success_count INTEGER DEFAULT 0,
    error_count INTEGER DEFAULT 0,
    notes TEXT,                   -- 處理備註
    
    -- 批次統計資訊
    avg_processing_time REAL,     -- 平均每篇處理時間 (秒)
    total_tokens_used INTEGER,    -- 總 token 使用量
    estimated_cost REAL          -- 估算成本 (USD)
);

-- ============================================
-- 性能優化索引
-- ============================================

-- articles_index 表索引
CREATE INDEX IF NOT EXISTS idx_articles_stage1_pending 
    ON articles_index(stage1_processed) 
    WHERE stage1_processed = FALSE;

CREATE INDEX IF NOT EXISTS idx_articles_stage2_candidates 
    ON articles_index(stage1_result, stage1_confidence) 
    WHERE stage1_result = 'relevant';

CREATE INDEX IF NOT EXISTS idx_articles_stage2_pending
    ON articles_index(stage2_processed, stage1_result)
    WHERE stage2_processed = FALSE AND stage1_result = 'relevant';

CREATE INDEX IF NOT EXISTS idx_articles_published 
    ON articles_index(published DESC);

CREATE INDEX IF NOT EXISTS idx_articles_content_hash 
    ON articles_index(content_hash);

CREATE INDEX IF NOT EXISTS idx_articles_source_published
    ON articles_index(source_id, published DESC);

-- sources 表索引
CREATE INDEX IF NOT EXISTS idx_sources_active 
    ON sources(active) 
    WHERE active = TRUE;

CREATE INDEX IF NOT EXISTS idx_sources_category
    ON sources(category);

-- stage2_results 表索引
CREATE INDEX IF NOT EXISTS idx_stage2_article_id
    ON stage2_results(article_id);

CREATE INDEX IF NOT EXISTS idx_stage2_confidence
    ON stage2_results(extraction_confidence);

CREATE INDEX IF NOT EXISTS idx_stage2_launch_type
    ON stage2_results(launch_type);

CREATE INDEX IF NOT EXISTS idx_stage2_created_at
    ON stage2_results(created_at DESC);

-- processing_batches 表索引
CREATE INDEX IF NOT EXISTS idx_batches_stage_started
    ON processing_batches(stage, started_at DESC);

-- ============================================
-- 資料完整性約束
-- ============================================

-- 確保 URL 格式正確 (基本檢查)
CREATE TRIGGER IF NOT EXISTS validate_source_url
BEFORE INSERT ON sources
FOR EACH ROW
BEGIN
    SELECT CASE 
        WHEN NEW.xml_url NOT LIKE 'http%' THEN
            RAISE(ABORT, 'RSS URL must start with http or https')
    END;
END;

-- 確保階段2處理依賴於階段1完成
CREATE TRIGGER IF NOT EXISTS validate_stage2_dependency
BEFORE UPDATE OF stage2_processed ON articles_index
FOR EACH ROW
WHEN NEW.stage2_processed = TRUE
BEGIN
    SELECT CASE 
        WHEN OLD.stage1_processed = FALSE THEN
            RAISE(ABORT, 'Stage1 must be completed before Stage2')
        WHEN OLD.stage1_result != 'relevant' THEN
            RAISE(ABORT, 'Only relevant articles can proceed to Stage2')
    END;
END;

-- ============================================
-- 便利視圖 (View)
-- ============================================

-- 完整文章資訊視圖
CREATE VIEW IF NOT EXISTS v_articles_full AS
SELECT 
    a.*,
    s.title as source_title,
    s.category as source_category,
    s.xml_url as source_url
FROM articles_index a
JOIN sources s ON a.source_id = s.id;

-- 階段2結果完整視圖
CREATE VIEW IF NOT EXISTS v_stage2_full AS
SELECT 
    r.*,
    a.title as article_title,
    a.url as article_url,
    a.published as article_published,
    s.title as source_title,
    s.category as source_category
FROM stage2_results r
JOIN articles_index a ON r.article_id = a.id
JOIN sources s ON a.source_id = s.id;

-- 處理統計視圖
CREATE VIEW IF NOT EXISTS v_processing_stats AS
SELECT 
    (SELECT COUNT(*) FROM articles_index) as total_articles,
    (SELECT COUNT(*) FROM articles_index WHERE stage1_processed = TRUE) as stage1_completed,
    (SELECT COUNT(*) FROM articles_index WHERE stage1_result = 'relevant') as stage1_relevant,
    (SELECT COUNT(*) FROM articles_index WHERE stage2_processed = TRUE) as stage2_completed,
    (SELECT COUNT(*) FROM stage2_results) as projects_discovered,
    (SELECT COUNT(*) FROM sources WHERE active = TRUE) as active_sources;

-- ============================================
-- 初始資料
-- ============================================

-- 插入系統資訊記錄
INSERT OR IGNORE INTO sources (id, title, xml_url, category, description, active) 
VALUES (0, 'SYSTEM', 'https://system.internal', 'SYSTEM', 'System internal source', FALSE);