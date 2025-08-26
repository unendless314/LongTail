# Test Scripts Directory

This directory contains all test scripts for the RSS monitoring system.

## Available Tests

### Core Logic Tests
- **`test_analysis.py`** - Tests keyword detection and project name extraction
- **`test_dedup.py`** - Tests content deduplication mechanisms (URL, GUID, content hash)
- **`test_etag.py`** - Tests ETag conditional fetching optimization
- **`test_retry.py`** - Tests network retry and backoff mechanisms
- **`test_project_name_extraction.py`** - Compares old vs new project name extraction algorithms

## Running Tests

```bash
# From project root directory:

# Core logic tests (recommended for regular testing)
python3 scripts/tests/test_analysis.py

# Deduplication tests
python3 scripts/tests/test_dedup.py

# ETag optimization tests
python3 scripts/tests/test_etag.py

# Network retry mechanism tests
python3 scripts/tests/test_retry.py

# Project name extraction comparison
python3 scripts/tests/test_project_name_extraction.py
```

## Test Dependencies

All test scripts automatically add the project root to Python path, so they can import modules like:
- `main` (RSSMonitor class)
- `config` (configuration settings)
- `dedup_utils` (deduplication utilities)
- `etag_utils` (ETag management)
- `retry_utils` (retry mechanisms)

## Adding New Tests

When creating new test scripts:

1. Place them in this `scripts/tests/` directory
2. Add the import path setup at the top:
   ```python
   import sys
   import os
   sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))
   ```
3. Follow existing naming convention: `test_<feature>.py`
4. Update documentation references in main project files

## Integration with Development Workflow

These tests are referenced in:
- `CLAUDE.md` - Developer quick reference
- `README.md` - Main project documentation
- `docs/TESTING.md` - Testing guide
- `docs/DEV_COMMANDS.md` - Development commands
- `docs/SYSTEM_OVERVIEW.md` - Architecture overview