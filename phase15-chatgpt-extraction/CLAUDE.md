# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is **Phase 15** of the LongTail cryptocurrency discovery project - a ChatGPT API-based content extraction system that replaces Phase 14's Gemini implementation to avoid Google's content policy restrictions on cryptocurrency-related content.

**Core Purpose**: Extract and clean web content from crypto-related URLs using ChatGPT API + Web Search Tool, producing structured Markdown files with YAML frontmatter.

## Architecture

The system follows a 6-module architecture pattern established in Phase 14:

```
src/
├── config_manager.py      # Layered config: .env + YAML + defaults
├── logging_utils.py       # Unified logging with monthly rotation
├── url_loader.py          # SQLite queries & URLRecord data structure
├── chatgpt_client.py      # ChatGPT Responses API client (NEW)
├── content_processor.py   # Main processing logic
├── error_logger.py        # Monthly error logs with retry classification
└── utils.py               # File naming and validation utilities
```

**Key Data Flow**: Database → URL Loader → Content Processor → ChatGPT Client → Markdown Output

## Development Commands

**Run the system:**
```bash
python3 main.py                              # Default configuration
python3 main.py --limit 10                   # Process 10 URLs only
python3 main.py --url "https://example.com"  # Test single URL
python3 main.py --sample 5                   # Random sample mode
python3 main.py --id 8508                    # Process specific URL ID
python3 main.py --dry-run                    # Preview mode
python3 main.py --stats-only                 # Show database statistics only
```

**Configuration:**
```bash
python3 main.py --config config/custom.yaml  # Custom config file
python3 main.py --result relevant,uncertain  # Filter by AI classification
python3 main.py --log-level DEBUG            # Enable debug logging
```

## Configuration Structure

**Environment Variables** (`.env` file):
- `OPENAI_API_KEY` - ChatGPT API key (required)
- `DB_PATH` - Path to Phase 8 SQLite database

**YAML Configuration** (`config/settings.yaml`):
```yaml
chatgpt:
  model: "gpt-5-mini"          # Cost-effective option
  timeout: 120
  max_retries: 3
  prompt_file: "config/prompts/default.txt"

query:
  result: ["relevant"]                # AI classification filters: relevant, irrelevant, uncertain, error
  confidence: ["high"]                # Confidence levels: high, medium, low, unknown
  limit: 100                         # Number of URLs to process (null = all, NOT recommended)
  published_after: "2025-09-14"      # Start date filter (YYYY-MM-DD)
  published_before: null             # End date filter (YYYY-MM-DD), null = no limit
  order_by: "published"              # Sort field: published, id, title
  order_direction: "DESC"            # Sort direction: DESC, ASC

output:
  markdown_dir: "data/output/markdown"
  logs_dir: "data/output/logs"
  skip_existing: true               # Skip already processed files

processing:
  min_content_length: 300          # Quality threshold (reduced from 500)
  enable_retry: true               # Retry failed requests
```

## Key Components

**URLRecord** - Core data structure from Phase 8 database:
- `id`: Database primary key
- `url`: Target URL for content extraction
- `title`: Article title from RSS feed
- `published`: Publication date
- `result`: AI classification (relevant/irrelevant/uncertain/error)
- `confidence`: Classification confidence (high/medium/low/unknown)

**ContentProcessor** - Main orchestration logic:
- Integrates ChatGPT API calls with file output
- Handles batch processing with progress callbacks
- Manages quality validation and error recovery
- Supports concurrent processing within API limits

**Error Classification System**:
- **Retryable**: `API_RATE_LIMIT`, `NETWORK_TIMEOUT`, `SERVER_ERROR_5XX`
- **Non-retryable**: `CONTENT_QUALITY_LOW`, `INVALID_RESPONSE`, `URL_INACCESSIBLE`

## Output Format

Files saved as: `{id}_{sanitized_title}.md`

**Dynamic Structure**: YAML frontmatter format is determined by system prompt templates in `config/prompts/` directory, not fixed schema. The output format can be customized by modifying the prompt template without code changes.

Example structure (varies based on prompt configuration):
```markdown
---
[Dynamic YAML frontmatter based on system prompt]
---

[Cleaned markdown content]
```

## Development Notes

- **Implementation Status**: ✅ Complete - All Phase 15 components implemented and tested
- **API Integration**: OpenAI Responses API with Web Search Tool (not Chat Completions)
- **Data Source**: Reads from Phase 8 SQLite database (`../phase8-smart-screening/data/index.db`)
- **Content Policy**: ChatGPT API has more permissive policies for crypto content vs Gemini
- **Cost Optimization**: Uses GPT-5-mini model for cost efficiency
- **Error Handling**: Monthly error logs with automatic retry classification
- **Query Enhancement**: Added `published_before` filtering and improved SQL query controls
- **Safety Features**: Default 100 URL limit prevents system crashes from large datasets

**Testing Strategy**:
1. Single URL test: `--url` parameter for API validation
2. Sample mode: `--sample N` for random testing
3. Dry run: `--dry-run` for query validation
4. Progressive limits: `--limit N` for controlled testing

## Project Context

This is part of a larger cryptocurrency early-discovery system. Phase 15 replaces Phase 14's Gemini implementation due to Google's content policy restrictions. The goal is maintaining identical functionality while using ChatGPT API + Web Search Tool for improved success rates on crypto-related content.