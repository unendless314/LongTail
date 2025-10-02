-- Phase 2 - Telegram Channel Monitoring Database Schema
-- SQLite database for storing Telegram messages with LLM evaluation slots

-- Performance and consistency settings
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA cache_size = -20000;
PRAGMA temp_store = memory;

-- Messages table
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel TEXT NOT NULL,              -- Channel username (@example_jobs)
    message_id INTEGER NOT NULL,        -- Telegram message ID
    date TIMESTAMP NOT NULL,            -- Message sent time
    text TEXT,                          -- Message text content
    urls TEXT,                          -- JSON array ["url1", "url2"] or NULL
    views INTEGER DEFAULT 0,            -- View count
    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Content deduplication field (reserved for future use, Phase 2.5+)
    content_hash TEXT,                  -- SHA256 hash of normalized text for detecting duplicate job postings

    -- LLM evaluation fields (reserved for future use, Phase 2.5+)
    relevancy TEXT CHECK(relevancy IN ('high','medium','low','uncertain') OR relevancy IS NULL),
    job_category TEXT,                  -- Job type (backend/frontend/web3/defi)
    location TEXT,                      -- Work location (remote/onsite/hybrid/city)
    salary TEXT,                        -- Salary info extracted from text

    UNIQUE(channel, message_id)         -- Prevent duplicates (same message_id from same channel)
);

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_messages_channel ON messages(channel);
CREATE INDEX IF NOT EXISTS idx_messages_date ON messages(date DESC);
CREATE INDEX IF NOT EXISTS idx_messages_collected ON messages(collected_at DESC);
CREATE INDEX IF NOT EXISTS idx_messages_relevancy ON messages(relevancy) WHERE relevancy IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_messages_content_hash ON messages(content_hash) WHERE content_hash IS NOT NULL;
