# Scripts Directory

This directory contains utility scripts and tools for the RSS monitoring system.

## Contents

- **`opml2Text.py`** - Original OPML processing utility
- **`tests/`** - All test scripts (moved from root directory for better organization)
  - Core logic tests
  - Deduplication tests  
  - ETag optimization tests
  - Retry mechanism tests
  - Project extraction comparison tests

## Usage

All scripts should be run from the project root directory:

```bash
# Utility scripts
python3 scripts/opml2Text.py

# Test scripts
python3 scripts/tests/test_analysis.py
```

See `tests/README.md` for detailed testing documentation.