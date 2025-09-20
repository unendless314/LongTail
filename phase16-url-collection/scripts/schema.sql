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
    title TEXT NOT NULL CHECK(LENGTH(title) <= 200),
    url TEXT NOT NULL UNIQUE,
    summary TEXT,
    description_raw TEXT CHECK(LENGTH(description_raw) <= 200),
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