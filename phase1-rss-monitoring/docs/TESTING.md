# Testing Guide

## Quick Testing

```bash
# Run all tests
python3 scripts/tests/test_analysis.py

# Expected output: 8 tests passed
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
# Edit config.py
LOG_LEVEL = "DEBUG"

# Run with detailed logging
python3 main.py
tail -f logs/rss_monitor.log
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
python3 switch_strategy.py compare balanced aggressive
```

## Performance Testing

### Basic Performance Metrics
- Processing time per RSS source
- Memory usage monitoring
- Database query performance
- False positive/negative rates

### Load Testing (Optional)
```bash
# Process single source for timing
time python3 main.py --single-source

# Memory usage monitoring  
top -pid $(pgrep -f "python3 main.py")
```

## Test-Driven Development

### Before Major Changes
1. Run full test suite: `python3 scripts/tests/test_analysis.py`
2. Create backup: `./backup.sh main.py`
3. Implement changes incrementally
4. Validate after each step

### Adding New Tests
- Follow existing test patterns in `test_analysis.py`
- Test both positive and negative cases
- Include edge cases and error conditions
- Maintain test independence (no dependencies between tests)