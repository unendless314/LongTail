# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Phase 11 is a content extraction optimization system that focuses on improving web crawling stability and configurability through:

1. **Site-specific Selector Profiles** - YAML-driven configurations for different websites
2. **Content Extraction Engine** - Anti-nesting and lightweight deduplication 
3. **Rendering Templates** - Configurable wait conditions and JS rendering strategies
4. **Offline Snapshot & Benchmarking** - Faster iteration through cached HTML snapshots

## Architecture & Data Flow

The system has 3 core modules:
- `crawler/` - Fetch & render (static → selector → JS) with configurable wait strategies
- `content_engine/` - Extractor (block splitting, anti-nesting, deduplication) + Selector (profile-based targeting)  
- `bench/` - Offline replay and comparison using HTML snapshots

**Data Flow:**
```
URL → crawler.fetch → snapshot(HTML/DOM) → content_engine.extract → candidates
→ selector.apply(profile) → content → postprocess → Markdown + sidecar JSON
```

## Configuration System

### Site Profiles (`phase11-profiles/site-profiles/*.yaml`)
Define site-specific extraction strategies:
- `target_elements` - Main content selectors 
- `excluded_selector` - Elements to ignore (recommendations, sidebars)
- `fallback_chain` - Selector priority order
- `render.wait_for` - JavaScript readiness conditions
- `render.timeout_ms` - Timeout limits

### Variants (`phase11-profiles/variants/*.yaml`)  
Define extraction quality thresholds and scoring weights:
- `thresholds` - Quality minimum/strict levels
- `weights` - Feature importance (length, paragraphs, link density)
- `overrides` - Site-specific threshold adjustments

## Essential Commands

### Environment Setup
```bash
# Copy and configure environment
cp .env.example .env
# Edit .env to set DB_PATH to Phase 8 database location
export DB_PATH=/path/to/phase8-smart-screening/data/index.db

# Install dependencies
pip install -r requirements.txt
```

### Core Operation - Profile Comparison
```bash
# Compare different profile configurations on sample URLs
python crawl_compare.py --sample 10 --profiles medium,generic --variants v1
```

This will generate multiple markdown files for manual comparison:
- `results/medium_v1_123_article-title.md`
- `generic_v1_123_article-title.md`
- etc.

## Development Guidelines

### Core Objective
Test how different profile configurations affect crawling results through side-by-side markdown comparison.

### Module Interfaces
- `ProfileLoader.load(profile_name) → Profile`
- `Crawler.fetch_with_profile(url, profile, variant) → markdown_content`
- `crawl_compare.py` - Main script: reads DB → applies different configs → outputs markdown files

### Output Format
Each extraction produces markdown files named:
`{profile}_{variant}_{id}_{title}.md`

For manual comparison of extraction quality across different configurations.

## File Structure

### Input Configuration (Existing)
- `phase11-profiles/site-profiles/*.yaml` - Site-specific configurations (medium.yaml, hackernoon.yaml, generic.yaml)
- `phase11-profiles/variants/*.yaml` - Quality thresholds and weights (v1.yaml)
- `phase11-data/urls/` - URL lists exported from Phase 8 database

### Core Implementation (New)
- `src/crawler.py` - Crawl4AI wrapper with profile-based configuration
- `src/content_engine.py` - Extractor (anti-nesting, deduplication) + Selector logic  
- `src/profile_loader.py` - YAML configuration loading and validation
- `crawl_compare.py` - Main script for profile comparison
- `models.py` - Data structures (URLRecord, ExtractionResult)
- `requirements.txt` - Dependencies (crawl4ai>=0.7.4, pyyaml, pydantic, etc.)

### Output Data (New)
- `phase11-data/results/markdown/` - Extracted markdown content for comparison (`{profile}_{variant}_{id}_{title}.md`)

### Planning & Legacy
- `phase11-planning/` - Design docs and specifications  
- `sqlite_reader.py` - Interface to Phase 8 database

## Dependencies & Integration

### Crawl4AI Integration
This system uses **Crawl4AI (v0.7.4+)** as the core web crawling engine:
- GitHub: https://github.com/unclecode/crawl4ai  
- Documentation: https://docs.crawl4ai.com/
- Key features: AsyncWebCrawler, extraction strategies, browser control, JavaScript rendering

### Phase Dependencies
- **Phase 8 Database**: URL sources from `index.db` (configure `DB_PATH` environment variable)
- **Phase 10 Experience**: Builds on crawl optimization experiments from previous phase
- **Crawl4AI API**: Uses AsyncWebCrawler with JsonCssExtractionStrategy and LLMExtractionStrategy

### Installation Requirements
```bash
pip install crawl4ai>=0.7.4 python-dotenv>=1.0.0 pyyaml>=6.0 pydantic>=2.0.0
```