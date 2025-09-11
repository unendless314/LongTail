# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Phase 10 - Crawl4AI Filter Parameter Optimizer** is a minimal web crawler testing tool designed to compare raw vs filtered crawling results using different crawl4ai parameters. This is part of a larger crypto project discovery system (LongTail project).

### Core Purpose
- Test crawl4ai filtering effectiveness by comparing raw and filtered crawling results
- Determine optimal filtering parameters through manual comparison
- Single-purpose tool: input Phase 8 URLs → output raw/filtered markdown files → manual evaluation

## Architecture

### Extreme Simplicity Design
- **Single main file**: `crawl_test.py` handles all core functionality
- **Dual crawling**: Each URL generates both raw and filtered results for comparison
- **Manual evaluation**: User manually compares results to determine best filter settings
- **Zero complexity**: No configuration management, auto-analysis, or report generation

### Key Components
- `crawl_test.py` - Main crawler with dual execution (raw + filtered)
- `sqlite_reader.py` - Database reader (copied from Phase 9 for consistency)  
- `filter_config.py` - Filter parameter configuration (user-modifiable)
- `results/` - Output directory with `raw/` and `filtered/` subdirectories

## Commands

### Installation
```bash
pip install crawl4ai>=0.7.0 python-dotenv>=1.0.0
```

### Environment Setup
```bash
cp .env.example .env
# Edit .env to set PHASE8_DB_PATH=/path/to/phase8-smart-screening/data/index.db
```

### Basic Usage
```bash
# Test with 10 URLs (default)
python crawl_test.py --sample 10

# Test with custom sample size
python crawl_test.py --sample 20
```

### Parameter Optimization Workflow
```bash
# 1. Run initial test
python crawl_test.py --sample 10

# 2. Compare results manually
diff results/raw/123_example.md results/filtered/123_example.md
ls -la results/raw/ results/filtered/

# 3. Adjust filter parameters
vim filter_config.py

# 4. Re-test (overwrites filtered/ results)
python crawl_test.py --sample 10

# 5. Repeat until satisfied with filtering quality
```

## Configuration

### Filter Parameters (`filter_config.py`)
Modify the `FILTER_PARAMS` dictionary to test different crawl4ai filtering options:

```python
FILTER_PARAMS = {
    'excluded_tags': ['header', 'footer', 'nav', 'aside'],
    'exclude_social_media_links': True,
    'word_count_threshold': 15,
    # Any crawl4ai-supported parameters
}
```

### Database Connection (`.env`)
```bash
DB_PATH=/path/to/phase8-smart-screening/data/index.db
```

## File Structure

### Output Format
- **Raw results**: `results/raw/{article_id}_{safe_title}.md`
- **Filtered results**: `results/filtered/{article_id}_{safe_title}.md`
- **Naming convention**: Article ID + sanitized title, limited to 50 characters

### Dependencies
- **Phase 8**: SQLite database source for URL sampling
- **Phase 9**: Database reader component (copied for consistency)

## Development Guidelines

### Code Reuse Strategy
- SQLiteReader is directly copied from Phase 9 to ensure database query consistency
- No modifications to Phase 9 code - pure copy for isolation
- Filter config changes only affect this phase

### Performance Limits
- **Recommended sample size**: 5-50 URLs (manual comparison constraint)
- **Processing mode**: Sequential (avoid concurrency complexity)
- **Timeout per URL**: 30 seconds
- **Storage estimate**: ~1MB per 10 URLs

### Error Handling
- Single URL failures don't stop processing
- Database connection errors exit early with clear messages
- Crawling errors are logged but non-fatal

## Integration with Other Phases

### Data Flow
```
Phase 8 SQLite → Sample URLs → Dual Crawl → results/ → Manual Review → Copy best params to Phase 9
```

### Phase 9 Integration
After determining optimal filter parameters, copy the final `FILTER_PARAMS` configuration to Phase 9's WebCrawler implementation.

## Documentation References

- **[CRAWL4AI_FILTERING_GUIDE.md](CRAWL4AI_FILTERING_GUIDE.md)** - Comprehensive filtering parameter reference
- **[docs/SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md)** - Detailed system design
- **[docs/IMPLEMENTATION_REFERENCE.md](docs/IMPLEMENTATION_REFERENCE.md)** - Code structure and API specifications
- **[Crawl4AI Official Docs](https://docs.crawl4ai.com/)** - Latest API reference

## Project Context

This is Phase 10 of the LongTail crypto project discovery system. The broader project uses an iterative experimentation approach: MVP → test boundaries → learn → new phase iteration. Phase 10 focuses specifically on optimizing crawl4ai filtering parameters through comparative testing.

### Phase Status in LongTail Project
- **Phase 9**: ✅ URL-to-Markdown crawler (completed)
- **Phase 10**: 🚧 Crawl4AI filter optimization (current phase)
- **Phase 8**: 🔄 Smart screening system (data source)