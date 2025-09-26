# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **Threads Auto-Scheduling System** for Meta's Threads platform. It automatically posts content from CSV/JSON files to Threads using the Graph API v1.0. The system supports scheduled posting, image uploads, threaded conversations, and comprehensive error handling.

## Common Commands

```bash
# Install dependencies
npm install

# Run the application
npm start

# Development mode with auto-restart
npm run dev

# Run all tests
npm test

# Run tests in watch mode
npm run test:watch

# Run a single test file
npm test tests/scheduler.test.js
npm test tests/client.test.js
npm test tests/parser.test.js

# Code formatting
npm run format
npm run format:check
```

## Architecture Overview

### Core Module Flow
The system follows a 4-stage pipeline:
1. **Config** (`src/config.js`) - Loads YAML config and environment variables
2. **FileParser** (`src/fileParser.js`) - Parses CSV/JSON files from `posts/` directory
3. **ThreadsClient** (`src/threadsClient.js`) - Handles Threads API two-step posting (createContainer → publishContainer)
4. **PostExecutor** (`src/scheduler.js`) - Orchestrates the posting flow with timing, retries, and logging

### Key Design Patterns

**Two-Step API Flow**: All Threads posts use Meta's required pattern:
- `createContainer()` - Creates a post container with content/media
- `publishContainer()` - Actually publishes the container to Threads

**Thread Chaining**: Multiple posts in the same file automatically chain together:
- First post creates main thread
- Subsequent posts reply to previous post, creating conversation thread
- Configurable interval between posts (`post_interval` in config.yaml)

**File-Based Organization**:
- Each file in `posts/csv/` or `posts/json/` becomes one posting session
- Files are processed in alphabetical order
- Successfully processed files are moved to `processed/` directory

### Configuration System

**Environment Variables** (`.env`):
- `THREADS_ACCESS_TOKEN` - Meta API token
- `TOKEN_EXPIRES_IN` - Token validity period (seconds)
- `TOKEN_CREATED_AT` - Token creation timestamp (ISO 8601)

**YAML Configuration** (`config.yaml`):
- Input formats, directory paths, API settings
- Posting behavior (intervals, timezone, retries)
- File processing options (backup, deletion)
- Logging configuration

### Error Handling Strategy

**Multi-Level Retry System**:
- API failures trigger automatic retry with exponential backoff
- Image upload failures fall back to text-only posting
- Failed files are preserved for manual retry

**Graceful Degradation**:
- Invalid images are skipped, post continues as text-only
- Invalid time formats default to immediate posting
- Individual post failures don't stop file processing

### Testing Architecture

Tests use Jest with comprehensive mocking:
- **parser.test.js** - File parsing logic and validation
- **client.test.js** - Threads API client with mocked HTTP calls
- **scheduler.test.js** - End-to-end posting flow with timing logic

Mock data is embedded in test files rather than external fixtures.

## Development Notes

### Input File Formats

**CSV Structure**: `content,image,time`
**JSON Structure**: `[{"content": "...", "image": "...", "time": "..."}]`

- `content`: Post text (max 500 chars)
- `image`: Filename in `images/` directory (optional)
- `time`: ISO timestamp or empty for immediate posting

### Token Management

The system expects long-lived Threads tokens with explicit expiration tracking. Token validation happens at startup and warns 7 days before expiration.

### Logging System

Winston-based logging with:
- Daily log rotation in `logs/` directory
- Console output with colors for development
- Structured logging with module tags and timestamps
- Automatic log cleanup (configurable retention period)

### File Processing Lifecycle

1. Scan `posts/csv/` and `posts/json/` directories
2. Parse and validate all files before any posting begins
3. Sort files alphabetically for deterministic processing order
4. Execute each file's posts in sequence with configured intervals
5. Move successful files to `processed/` directory
6. Preserve failed files for retry

This architecture ensures data integrity and provides clear audit trails for all posting activities.