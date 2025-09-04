# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Phase 8 Smart Screening is a two-stage intelligent filtering system that processes Web3 RSS articles to discover cryptocurrency project information efficiently. The system uses a cost-optimized architecture with SQLite indexing and file system content storage.

### Two-Stage Processing Pipeline
```
Stage 1: Title-level rapid screening (200 tokens/article, 85% accuracy target)
  └── Filters ~10-20% relevant articles for Stage 2

Stage 2: Deep content analysis (5K tokens/article, 80% completeness target)  
  └── Extracts structured project data from relevant articles
```

## Quick Start Commands

### System Setup
```bash
# Initialize configuration
python3 config.py --init

# Setup API keys (interactive)
python3 config.py --setup

# Setup database and tables
python3 scripts/init_database.py

# Fetch RSS articles (all 600+ sources)
python3 scripts/fetch_all.py
```

### Processing Pipeline
```bash
# Stage 1 filtering
python3 tests/integration/integration_test.py

# Check processing status
sqlite3 data/index.db "SELECT COUNT(*) FROM articles_index WHERE stage1_processed = 0;"

# Configuration management
python3 config.py --check
```

### Testing Suite
```bash
# Run all tests
cd tests && ./run_tests.sh

# Test overview
python3 tests/test_summary.py

# Individual tests (no API keys needed)
python3 tests/stage1/batch_mode_test.py
python3 tests/stage1/data_consistency_test.py
```

## Module Structure

```
src/
├── rss_sources/        # RSS feed management and article fetching
├── storage/           # Data persistence and file system operations  
├── stage1/           # Title-level filtering and batch processing
└── stage2/           # Deep content analysis (planned)

tests/                 # Comprehensive test suite (7 tests)
├── stage1/           # Smart filtering core tests
├── rss_sources/      # RSS infrastructure tests  
├── storage/          # Storage system tests
└── integration/      # End-to-end tests

scripts/              # Database setup and utilities
prompts/              # AI system prompts (configurable)
config.py             # Unified .env configuration management
```

## Storage Pattern
- **SQLite index database**: `data/index.db` - metadata and processing status
- **File system storage**: `data/content/YYYY/MM/` - full article content
- **Results storage**: `data/results/` - structured project data

## Key Features
- **Batch Processing**: 93.7% speed improvement with single API requests
- **Zero Configuration**: SQLite database, no external services required
- **Cost Optimized**: Two-stage filtering reduces processing by 80%
- **Fault Tolerant**: Resume from breakpoints, graceful error handling
- **Configurable**: 60+ parameters in .env, customizable AI prompts

## Data Source
**RAW (RSS Aggregator for Web3)**: 600+ curated Web3 RSS feeds from projects, GitHub, media, and research sources. See `raw-base/RAW.opml` for complete list.

## Documentation
- **Architecture & Design**: `docs/specs/00-OVERVIEW.md`
- **Development Guide**: `docs/DEVELOPMENT.md` 
- **Individual Modules**: `docs/specs/01-06-*.md`
- **Enhancement Roadmap**: `docs/ENHANCEMENT_ROADMAP.md`

**Important**: Always run tests before major changes. The comprehensive test suite validates all critical functionality.