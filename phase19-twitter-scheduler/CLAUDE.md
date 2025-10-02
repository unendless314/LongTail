# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Phase 19: Twitter Automated Scheduling System**

Python-based automated tweet scheduler using X API v2. Supports single tweets and threaded conversations with CSV/JSON input formats, image uploads, and time-based scheduling.

**Status**: Production-ready MVP (v1.0) with known Thread retry limitations

## Development Commands

### Setup
```bash
# Install dependencies
pip3 install -r requirements.txt

# Configure API credentials
cp .env.example .env
# Edit .env with your Twitter API credentials
```

### Running
```bash
# Standard execution (scans posts/, processes files, posts to Twitter)
python3 main.py

# Batch add timestamps to JSON files (utility script)
python3 scripts/add-timestamps.py --dry-run  # Preview
python3 scripts/add-timestamps.py             # Execute

# Run tests
python3 -m pytest tests/

# Run specific test
python3 -m pytest tests/test_twitter_client.py -v
```

### Configuration
- Main config: `config.yaml` (YAML format)
- API credentials: `.env` (environment variables)
- Edit `config.yaml` to change posting intervals, timezone, retry behavior

## System Architecture

### Execution Flow
```
main.py → Config → FileParser → PostExecutor → TwitterClient
```

1. **main.py**: Entry point, orchestrates entire workflow
   - Loads configuration and validates credentials
   - Initializes all modules
   - Scans and parses files
   - Executes posting plan
   - Handles file cleanup/backup

2. **src/config.py**: Configuration management
   - Loads `config.yaml` (YAML) and `.env` (environment variables)
   - Validates Twitter API credentials (Bearer Token + OAuth 1.0a)
   - Provides timezone-aware datetime helpers
   - Returns configuration objects for different modules

3. **src/file_parser.py**: File parsing and validation
   - Scans `posts/csv/` and `posts/json/` directories
   - Parses CSV (pandas) and JSON files
   - Validates content length, image paths, time formats
   - Groups posts by source file (preserves Thread grouping)

4. **src/scheduler.py**: Posting execution and scheduling
   - Sorts files by earliest post time
   - Executes threads sequentially (maintains reply chain)
   - Handles scheduled vs immediate posting
   - Implements retry logic on failure
   - Tracks success/failure per file

5. **src/twitter_client.py**: Twitter API client wrapper
   - Uses tweepy for X API v2 interactions
   - Handles media upload (images)
   - Creates tweets and reply chains
   - Implements rate limiting awareness
   - Provides session usage statistics

### Thread Handling

**Critical**: Posts within the same file form a Thread (conversation chain):
- First post creates main tweet
- Subsequent posts reply to previous tweet
- Posts are executed with `post_interval` delay between them
- If one post fails mid-thread, retry may cause duplicate tweets (see KNOWN_ISSUES.md)

### File Processing Modes

Configured in `config.yaml` under `file_processing`:
- `delete_after_post: false` - Keep original files
- `backup_processed: true` - Copy to `processed/` folder
- Failed files are NEVER deleted/moved (for manual retry)

### Utility Scripts

**add-timestamps.py**: Batch timestamp generator for JSON files
- Auto-calculates next full hour as start time
- Default 60-minute interval between files
- Supports custom start time and intervals
- Dry-run mode for preview
- See `scripts/README.md` for detailed usage

## Key Configuration

### config.yaml Structure
```yaml
input_format: csv|json|both
paths:
  posts_csv: "posts/csv"
  posts_json: "posts/json"
  images: "images"
  logs: "logs"
posting:
  post_interval: 60        # Seconds between Thread posts
  timezone: "Asia/Taipei"  # pytz timezone
api:
  retry_attempts: 3
  retry_delay: 60
  timeout: 30
```

### Environment Variables (.env)
```bash
BEARER_TOKEN=...           # X API v2 Bearer Token
CONSUMER_KEY=...           # OAuth 1.0a Consumer Key
CONSUMER_SECRET=...        # OAuth 1.0a Consumer Secret
ACCESS_TOKEN=...           # OAuth 1.0a Access Token
ACCESS_TOKEN_SECRET=...    # OAuth 1.0a Access Token Secret
```

## Input Format Specifications

### CSV Format (posts/csv/*.csv)
```csv
content,image,time
"Tweet content","image.jpg","2024-01-01T10:00:00"
"Thread 1/2","","2024-01-01T11:00:00"
"Thread 2/2","end.png",""
```

### JSON Format (posts/json/*.json)
```json
[
  {
    "content": "Tweet content",
    "image": "image.jpg",
    "time": "2024-01-01T12:00:00"
  }
]
```

**Field Rules**:
- `content`: Required, max 280 chars (strictly validated - files rejected if any tweet exceeds limit)
- `image`: Optional, must exist in `images/` directory (auto-fallback to text-only if missing)
- `time`: Optional, ISO format or "YYYY-MM-DD HH:mm:ss", empty = immediate posting

**Validation Behavior** (as of 2025-10-02):
- **File-level strict validation**: If any tweet in a file violates rules (empty content, >280 chars), the ENTIRE file is rejected
- Other files continue processing normally
- This prevents incomplete Threads from being posted

## Testing

### Test Structure
- `tests/__init__.py`: Shared fixtures and test utilities
- Individual test files for each module
- Uses pytest framework

### Running Tests
```bash
# All tests
python3 -m pytest tests/

# Specific module
python3 -m pytest tests/test_twitter_client.py

# Verbose output
python3 -m pytest -v

# With coverage
python3 -m pytest --cov=src tests/
```

## Common Development Tasks

### Adding New Configuration Options

1. Update `config.yaml` with new section/key
2. Modify `src/config.py`:
   - Add default in `_set_defaults()`
   - Create getter method (e.g., `get_new_config()`)
3. Update modules that need the config
4. Add tests for new configuration

### Adding New Input Format

1. Add parser in `src/file_parser.py`:
   - Create `_parse_<format>_file()` method
   - Add format to `_determine_file_format()`
2. Update `scan_and_parse_all()` to handle new format
3. Add validation rules
4. Update `config.yaml` input_format options
5. Add test cases

### Modifying API Client

- All API interactions go through `src/twitter_client.py`
- Tweepy client is initialized in `__init__` with OAuth 1.0a
- Media upload uses `api.media_upload()` (v1.1 endpoint)
- Tweet posting uses `client.create_tweet()` (v2 endpoint)
- Always update session statistics in tracking methods

## Important Implementation Notes

### Error Handling Philosophy
- Configuration errors: Fail fast (ConfigError)
- File parsing errors: Log and skip file (FileParseError)
- API errors: Retry with backoff (TwitterAPIError)
- Thread partial failure: Mark entire file as failed for manual review

### Timezone Handling
- All datetime comparisons use timezone-aware objects
- Timezone set in `config.yaml` under `posting.timezone`
- Use `config.get_timezone()` for pytz timezone object
- Parse times with `config.parse_datetime_with_timezone()`

### Logging Strategy
- Module-level loggers: `logging.getLogger(__name__)`
- Log levels: DEBUG (detailed), INFO (progress), WARNING (issues), ERROR (failures)
- Log files: `logs/YYYY-MM-DD.log` (auto-rotated by date)
- Console + file dual output
- Auto-cleanup after `retention_days` (config.yaml)

### API Rate Limiting
- Free Tier: 500 posts/month
- No built-in rate limiter (relies on API error responses)
- Session usage tracked in `twitter_client.get_session_usage()`
- Manual monitoring recommended via logs

## Known Issues & Limitations

See `KNOWN_ISSUES.md` for details:
- Thread partial failure can cause duplicate tweets on retry
- No transaction-like rollback for failed threads
- Image upload errors fallback to text-only posts

## Related Documentation

- `README.md`: User-facing setup and usage guide
- `KNOWN_ISSUES.md`: Known risks and workarounds
- `scripts/README.md`: Utility scripts documentation
- `docs/TECH_SPEC.md`: Detailed technical specifications
- `docs/PRD.md`: Product requirements
- `docs/IMPLEMENTATION_PLAN.md`: Development roadmap

## Code Style Guidelines

- Python 3.8+ required
- Type hints encouraged but not mandatory
- Docstrings: Google style (Args, Returns, Raises)
- Module docstrings describe purpose and key functionality
- Emoji in console output for UX (✅, ❌, 📋, etc.)
