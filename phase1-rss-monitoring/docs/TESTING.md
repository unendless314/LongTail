# Testing Guide

## Quick Testing

```bash
# Complete Test Suite
python3 scripts/tests/test_analysis.py            # Detection logic tests (8 tests)
python3 scripts/tests/test_etag.py               # ETag conditional fetch tests  
python3 scripts/tests/test_dedup.py              # Content deduplication tests
python3 scripts/tests/test_retry.py              # Error retry mechanism tests
python3 scripts/tests/test_non_etag_error_capture.py  # Error handling tests

# Expected output: All tests passed across modules
```

## Test Coverage

### 1. Keyword Detection Tests
- High confidence keywords detection
- Medium confidence keywords detection  
- Low confidence keywords detection
- Mixed confidence level handling

### 2. Project Name Extraction Tests
- Pattern-based name extraction
- Edge case handling
- Common word filtering

### 3. HTML Cleaning Tests  
- HTML tag removal
- Content preservation
- Text normalization

### 4. Integration Tests
- End-to-end processing pipeline
- Error handling validation

## Debug Testing

### Enable Debug Mode
```bash  
# Environment variable approach (no config.py editing)
LOG_LEVEL=DEBUG python3 main.py

# Monitor detailed logging
tail -f logs/rss_monitor.log

# Debug with specific configurations
RSS_STRATEGY=balanced LOG_LEVEL=DEBUG python3 main.py
HEALTH_SCHEMA_BOOTSTRAP=0 python3 main.py  # Production mode
```

### Debug Output Analysis
- Before/after HTML cleaning comparison
- Keyword matching details  
- Project name extraction steps
- Processing time metrics

## Strategy Testing

### Test Different Strategies
```bash
# Test conservative strategy
RSS_STRATEGY=conservative python3 scripts/tests/test_analysis.py

# Test aggressive strategy  
RSS_STRATEGY=aggressive python3 scripts/tests/test_analysis.py

# Compare results
python3 scripts/switch_strategy.py compare balanced aggressive
```

## Performance Testing

### Basic Performance Metrics
- Processing time per RSS source
- Memory usage monitoring
- Database query performance
- False positive/negative rates

### Load Testing (Optional)
```bash
# Reduce scope for testing (use small test DB or disable most sources)
# Note: --single-source CLI parameter not currently implemented
# Alternative approaches:
# 1. Use test database with limited sources
# 2. Temporarily set MAX_ARTICLES_PER_SOURCE=1 via environment
# 3. Disable most sources in SQLite: UPDATE sources SET disabled=1 WHERE id > 5

# Memory usage monitoring  
top -pid $(pgrep -f "python3 main.py")
```

## Test-Driven Development

### Before Major Changes
1. Run complete test suite: All scripts/tests/test_*.py files
2. Create backup: `./scripts/backup.sh main.py`  
3. Implement changes incrementally
4. Validate after each step

### Statistics and Monitoring
```bash
# Runtime statistics
python3 scripts/cli/etag_stats.py                # ETag usage efficiency
python3 scripts/cli/dedup_stats.py               # Deduplication effectiveness

# Database health monitoring  
sqlite3 data/rss.db "SELECT COUNT(*) FROM run_history;"
sqlite3 data/rss.db "SELECT COUNT(*) FROM fetch_logs WHERE outcome IN ('error','error_temp','error_perm','error_auth') ;"
```

### Adding New Tests
- Follow existing test patterns in `test_analysis.py`
- Test both positive and negative cases
- Include edge cases and error conditions
- Maintain test independence (no dependencies between tests)
