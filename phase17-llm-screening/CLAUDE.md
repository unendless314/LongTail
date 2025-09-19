# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Phase 17 is the LLM Screening Module that provides pure processing layer functionality for filtering URLs collected from Phase 16. The module reads unscreened URLs from Phase 16's SQLite database, performs batch semantic analysis using ChatGPT API, and writes classification results back to the database.

## Current Status (2025-09-19)

**PRODUCTION READY** 🚀
Configuration optimized through extensive testing:
- **Batch Size**: 150 (sweet spot between efficiency and reliability)
- **Token Optimization**: URL removal saves 15-20% API costs
- **Stability Testing**: 200+ articles processed successfully
- **Error Handling**: Robust retry logic with partial result recovery

**Milestone 3 COMPLETED** ✅
- **Architecture**: BatchProcessor extracted and integrated successfully
- **Testing**: 100% test coverage (16/16 tests passing)
- **Code Quality**: Production-ready, follows TECH_SPEC design
- **CLI Features**: All parameters working (--dry-run, --stats-only, --limit)
- **Integration**: Seamless connection with Phase 16 database
- **Optimization**: URL removal from API calls for 15-20% token cost reduction
- **Performance**: Optimal batch size determined (150 articles per batch)

**Status**: Production-ready, configuration optimized through real-world testing

## Core Architecture

### System Components
```
phase17-llm-screening/
├── src/
│   ├── config_manager.py     # Configuration management system
│   ├── database_adapter.py   # Phase 16 database interface
│   ├── chatgpt_screener.py   # ChatGPT API screening client
│   ├── batch_processor.py    # Batch processing logic
│   └── logging_utils.py      # Logging system
├── config/
│   ├── settings.yaml         # Main configuration file
│   ├── .env                  # Environment variables
│   └── prompts/
│       ├── system.txt        # System prompt (role and rules)
│       └── user.txt          # User message template
├── logs/                     # Log output directory
├── main.py                   # Main program entry point
└── requirements.txt          # Python dependencies
```

### Data Flow
```
Phase 16 SQLite → DatabaseAdapter → BatchProcessor → ChatGPTScreener → Results back to DB
```

## Development Commands

### Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your OpenAI API key and database path
```

### Running the Application
```bash
# Full processing
python main.py

# Limited processing (for testing)
python main.py --limit 100

# Dry run (preview without execution)
python main.py --dry-run

# Statistics only (no processing)
python main.py --stats-only
```

### Testing
```bash
# Run all tests
python test_all.py

# Run individual test modules
python test_components.py          # Core components (ChatGPTScreener, DatabaseAdapter)
python test_batch_processor.py     # BatchProcessor functionality
python test_config_manager.py      # Configuration management

# Test coverage: 16/16 tests passing (100% success rate)
# - Core components: 4/4 tests
# - BatchProcessor: 6/6 tests
# - ConfigManager: 6/6 tests
```

## Key Configuration

### Environment Variables (.env)
- `OPENAI_API_KEY`: OpenAI API key for ChatGPT access
- `OPENAI_TIMEOUT`: API timeout (default: 120 seconds)
- `DB_PATH`: Path to Phase 16 SQLite database (../phase16-url-collection/db/rss.db)
- `LOG_LEVEL`: Logging level (INFO, DEBUG, ERROR)
- `LOG_DIR`: Log directory path (default: logs)

### Main Configuration (config/settings.yaml)
- ChatGPT API parameters (model: gpt-5-mini, max_completion_tokens: 15000, temperature: 1.0)
- Processing settings (batch_size: 150, max_retries: 3)
- Timeout settings (120 seconds for API calls)
- Database and output configurations

## Database Interface

### Input (from Phase 16)
```sql
SELECT id, title, url, summary, published
FROM urls
WHERE result IS NULL AND summary IS NOT NULL AND summary != ''
```

### Output (to Phase 16)
```sql
UPDATE urls
SET result = ?, confidence = ?, evaluated_at = ?
WHERE id = ?
```

### Classification Results
- `result`: "relevant", "irrelevant", or "uncertain"
- `confidence`: "high", "medium", or "low"

## Core Design Principles

1. **Modular Architecture**: Each component has a single responsibility
2. **Batch Processing**: 150 articles per API call for optimal cost-performance balance
3. **Configuration-Driven**: All parameters externalized to config files
4. **Error Resilience**: Retry logic with exponential backoff
5. **Monitoring**: Comprehensive logging and metrics collection

## Performance Targets

- **Batch Size**: 150 articles per batch (tested optimal)
- **Processing Speed**: 60-90 seconds per batch
- **Accuracy**: >85% classification accuracy (target)
- **Cost**: <$0.08 per 1000 articles (optimized through URL removal)
- **API Stability**: max_completion_tokens=15000, timeout=120s for reliability

## Integration Notes

- **Dependencies**: Requires Phase 16 SQLite database with specific schema
- **API Requirements**: OpenAI API access with sufficient quota
- **Data Requirements**: URLs must have non-empty summary field for processing
- **Output Format**: JSON array with id, result, and confidence fields

## Monitoring and Logs

### Log Structure
```
logs/
├── phase17_YYYY_MM.log        # Main application log (monthly rotation)
├── errors_YYYY_MM.log         # Error-specific log
├── api_calls_YYYY_MM.log      # API call log
└── raw_responses/             # Raw API responses (debugging)
```

### Key Metrics
- Total processed articles
- Classification distribution (relevant/irrelevant/uncertain)
- Processing success rate
- API call count and token usage
- Processing time per batch
- Error rate and retry statistics