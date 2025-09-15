# Phase 11 — 內容抽取穩定性與可迭代性提升

Phase 11 focuses on improving web content extraction stability and configurability through site-specific YAML profiles and profile comparison capabilities using Crawl4AI v0.7.4+.

## Core Features
- **Site-specific Selector Profiles** (YAML-driven, domain-based auto-selection)
- **Content Filtering Engine** (Parameter Injection Architecture with Crawl4AI built-in filters)
- **Profile Comparison** (Side-by-side markdown output for manual A/B testing)
- **Structured Logging** (Comprehensive tracking for strategy iteration testing)

## Project Structure

### Input Configuration
- `phase11-profiles/site-profiles/` — Site-specific extraction rules (medium.yaml, hackernoon.yaml, generic.yaml)
- `phase11-profiles/variants/` — Quality thresholds and scoring weights (v1.yaml)

### Implementation (Crawl4AI v0.7.4+ Integration)
- `src/crawler.py` — Simplified Crawl4AI execution engine
- `src/content_engine.py` — Configuration injector (Parameter Injection Pattern)
- `src/profile_loader.py` — YAML configuration loader with domain matching
- `src/models.py` — Data structures (URLRecord, ExtractionResult, Profile, Variant)
- `src/sqlite_reader.py` — Phase 8 database interface
- `src/constants.py` — Centralized configuration values
- `crawl_compare.py` — Main orchestrator with structured logging

### Data Flow & Architecture
```
Database → URLs → ContentEngine → Config → Crawler → Results → Markdown Files + Stats
```

- **Input**: Phase 8 SQLite database (`DB_PATH` environment variable)
- **Configuration**: YAML profiles + variants loaded at startup
- **Processing**: Parameter Injection Architecture (profiles → CrawlerRunConfig)
- **Output**: `phase11-data/results/markdown/` — **New Format**: `{id}_{profile}_{variant}_{title}.md`

**Filename Format Change** (v1.1): ID-first naming for easier comparison:
- ✅ New: `123_medium_v1_article-title.md`, `123_raw_v1_article-title.md`
- ❌ Old: `medium_v1_123_article-title.md`, `raw_v1_123_article-title.md`

## Quick Start

### Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Configure Phase 8 database path
cp .env.example .env
# Edit .env: DB_PATH=/path/to/phase8-smart-screening/data/index.db
```

### Commands
```bash
# Random sampling with auto-selected profiles (default: 10 articles, v1 variant)
python3 crawl_compare.py --sample 10
python3 crawl_compare.py --sample 5 --profiles medium,raw --variants v1

# Process specific articles by ID (mutually exclusive with --sample)
python3 crawl_compare.py --ids 123,456,789
python3 crawl_compare.py --ids 123 --profiles medium --variants v1

# Profile comparison for A/B testing
python3 crawl_compare.py --sample 5 --profiles medium,raw    # Compare filtering vs raw
python3 crawl_compare.py --ids 123 --profiles medium,generic # Compare site-specific vs generic

# Metadata control
python3 crawl_compare.py --sample 5 --no-metadata           # Raw content without DB metadata

# System defaults (defined in src/constants.py):
# - Profiles: automatic domain-based selection (medium.com → medium profile, * → generic)
# - Variant: v1
# - Sample size: 10
# - Metadata headers: enabled
```

## Key Improvements & Results

### Architecture Improvements
- **Parameter Injection Pattern**: ContentEngine generates Crawl4AI configurations instead of post-processing
- **Centralized Constants**: All configuration values in `src/constants.py` for easier strategy iteration
- **Structured Logging**: Comprehensive tracking for success/failure analysis with configurable log levels

### Content Filtering Success
- **Raw vs Filtered Comparison**: Significant content reduction achieved
  - Example: HackerNoon articles: Raw 47KB → Medium filtered 16KB (66% reduction)
  - Medium articles: Effective removal of sidebars, recommendations, and social elements
- **Strategy Path Tracking**: Clear visibility into which filtering strategies were applied

### Filename Format Optimization
- **ID-first naming**: `{id}_{profile}_{variant}_{title}.md` for easier side-by-side comparison
- **Automatic sorting**: Same article ID groups all profiles together in file listings

## Technical Specifications

### Dependencies
- **Crawl4AI** v0.7.4+ (AsyncWebCrawler, CrawlerRunConfig)
- **python-dotenv** v1.0.0+ (Environment variable loading)
- **pyyaml** v6.0+ (YAML configuration parsing)
- **pydantic** v2.0.0+ (Data validation, future use)

### Configuration System
- **Profile Auto-Selection**: Domain-based matching with fallback to generic/raw profiles
- **Content Filtering**: Uses Crawl4AI built-in parameters (`target_elements`, `excluded_selector`, `excluded_tags`)
- **Quality Assessment**: Configurable thresholds and weights per variant
- **Environment Variables**: `DB_PATH` (required), `LOG_LEVEL`, `RESULTS_DIR` (optional)

### Performance Characteristics
- **Concurrent Processing**: AsyncWebCrawler with progress tracking
- **Memory Efficient**: No heavy post-processing chains, direct markdown output
- **Error Resilience**: Comprehensive exception handling with detailed error reporting

## Documentation & Maintenance
- **[Crawl4AI Content Filtering Guide](CRAWL4AI_CONTENT_FILTERING_GUIDE.md)**: Comprehensive operational manual for strategy iteration
- **Code Review Standards**: Unified import structure, centralized constants, structured logging
- **Testing Framework**: Ready for large-scale A/B testing and profile optimization cycles

## Version History
- **v1.1** (Current): ID-first filename format, code review improvements, enhanced logging
- **v1.0**: Initial implementation with Parameter Injection Architecture and content filtering

