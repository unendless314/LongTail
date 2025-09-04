# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Phase 8 Smart Screening is a two-stage intelligent filtering system that processes Web3 RSS articles to discover cryptocurrency project information efficiently. The system uses a cost-optimized architecture with SQLite indexing and file system content storage.

## Core Architecture

### Two-Stage Processing Pipeline
```
Stage 1: Title-level rapid screening (200 tokens/article, 85% accuracy target)
  └── Filters ~10-20% relevant articles for Stage 2

Stage 2: Deep content analysis (5K tokens/article, 80% completeness target)  
  └── Extracts structured project data from relevant articles
```

### Storage Pattern
- **SQLite index database**: `data/index.db` - metadata and processing status
- **File system storage**: `data/content/YYYY/MM/` - full article content
- **Results storage**: `data/results/` - structured project data

## Quick Start Commands

### Initialize System
```bash
# Initialize configuration
python3 config.py --init

# Fill in API keys (interactive)
python3 config.py --setup

# Setup database and tables
python3 scripts/init_database.py

# Fetch RSS articles (all 600+ sources)
python3 scripts/fetch_all.py
```

### Configuration Management
```bash
# Check configuration status
python3 config.py --check

# Interactive API key setup
python3 config.py --setup

# Initialize .env from sample
python3 config.py --init
```

### Processing Pipeline
```bash
# Stage 1 filtering
cd src/stage1 && python3 integration_test.py

# Check processing status
sqlite3 data/index.db "SELECT COUNT(*) FROM articles_index WHERE stage1_processed = 0;"
```

## Key Technical Decisions

### Why SQLite Index + File Storage?
- **Scalability**: Content growth doesn't impact query performance
- **Cost control**: Avoids database bloat with large content
- **Backup flexibility**: Selective backup of important data
- **Zero configuration**: No external database service required

### Batch Processing Design
- **User-controlled pacing**: Each batch waits for user confirmation
- **Interruption recovery**: Supports resume from breakpoints  
- **Progress tracking**: Complete batch execution logging
- **Error handling**: Graceful failure recovery with detailed logs

### Design Decisions from Technical Review

#### Dual Storage Strategy
- **Primary**: SQLite database for structured data and fast queries
- **Backup**: JSON files for disaster recovery and complete data preservation
- **Indexing**: Use `stage2_data_path` in database to locate result files directly

#### Error Handling Strategy  
- **Tolerant processing**: Single article failure doesn't stop batch processing
- **Retry mechanism**: Simple one-retry approach for transient failures
- **Detailed logging**: Track which articles failed and why
- **Continue on error**: Mark failed articles and proceed with batch

#### Content Strategy
- **WebFetch over RSS**: RSS content often truncated, WebFetch provides complete HTML
- **Rely on AI parsing**: Use built-in Claude/GPT content extraction vs custom HTML parsing
- **Quality threshold**: Skip articles with insufficient content rather than force processing

#### Configuration Strategy
- **Complete .env configuration**: All 60+ parameters externalized from code
- **Configurable System Prompts**: AI behavior fully customizable via text files
- **Fallback mechanisms**: Robust defaults ensure system works out-of-the-box
- **User-friendly setup**: Interactive configuration and comprehensive validation

## Module Structure

```
src/
├── rss_sources/        # RSS feed management and article fetching
├── storage/           # Data persistence and file system operations  
├── stage1/           # Title-level filtering and batch processing
└── stage2/           # Deep content analysis (planned)

scripts/
├── init_database.py   # Database setup and schema creation
├── fetch_all.py      # Automated RSS article collection
└── db_manager.py     # Database maintenance utilities

prompts/
├── stage1_system.txt  # Stage1 AI filtering prompts
├── stage2_system.txt  # Stage2 AI extraction prompts
├── stage1_example.txt # Stage1 prompt writing guide
└── stage2_example.txt # Stage2 prompt writing guide

config.py              # Unified .env configuration management
.env.sample           # Configuration template with 60+ parameters
```

## Processing Pipeline

1. **RSS Collection**: Fetch from 600+ Web3 sources → Store with deduplication
2. **Stage 1 Filter**: Title/summary analysis → Mark relevant articles  
3. **Stage 2 Analysis**: Full content extraction → Structured project data
4. **Result Storage**: JSON files + database indexing for discovery

## Data Source

**RAW (RSS Aggregator for Web3)**: 600+ curated Web3 RSS feeds including:
- 300+ direct project sources (L1/L2 chains, DApps, dev tools)
- 120+ GitHub update feeds  
- 10+ media/aggregators (CoinDesk, Messari)
- 30+ research/VC feeds
- Various newsletters and community sources

The RAW.opml file in `raw-base/` is the authoritative source for all RSS feeds.