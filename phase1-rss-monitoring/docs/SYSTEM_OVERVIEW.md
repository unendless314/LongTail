# System Architecture Overview

## Tech Stack

- **Environment**: Mac mini (24/7 operation)
- **Language**: Python 3 + feedparser, sqlite3, flask, beautifulsoup4
- **Database**: SQLite (local, zero-config)
- **Services**: launchd (Mac native scheduling)
- **Management**: brew services
- **Testing**: unittest framework
- **Logging**: Advanced DEBUG mode

## Core Components

```
RSS Monitor Architecture
├── main.py           # RSS processing + keyword detection
├── config.py         # Configuration + keyword strategies  
├── setup.py          # Database initialization
├── web.py            # Flask web interface
├── scripts/tests/    # Test scripts directory
├── data/rss.db       # SQLite database
├── strategies/       # CSV strategy files
├── templates/        # HTML templates
└── logs/             # System logs
```

## Data Flow

```
RAW.opml (600+ feeds) → main.py → HTML cleaning → Keyword detection → SQLite → web.py → localhost:5001
                           ↓
                    scripts/tests/ (validation)
```

## Recent Upgrades (v2.0)

### HTML Content Optimization
- **Issue**: HTML tags interfere with keyword detection
- **Solution**: BeautifulSoup4 intelligent text cleaning
- **Impact**: 30%+ accuracy improvement
- **Files**: main.py (clean_html_content function)

### CSV Strategy System  
- **Goal**: Replace hardcoded keywords with maintainable CSV files
- **Strategies**: conservative.csv, balanced.csv, aggressive.csv
- **Usage**: `RSS_STRATEGY=conservative python3 main.py`

### Debug Logging System
- **Control**: Set `LOG_LEVEL = "DEBUG"` in config.py
- **Output**: Detailed before/after comparison in logs/rss_monitor.log
- **Purpose**: Observe HTML cleaning effects, diagnose detection issues

### Unit Testing Framework
- **Location**: scripts/tests/
- **Coverage**: Keyword detection, project name extraction, HTML cleaning
- **Execution**: 8 comprehensive test cases
- **Value**: Confident configuration changes

### Port Configuration
- **Change**: Web interface moved from port 5000 → 5001
- **Reason**: macOS AirPlay service conflicts
- **Access**: http://localhost:5001

## Development Principles

1. **Mac Native** - Use launchd, brew, Console.app
2. **SQLite First** - Upgrade to PostgreSQL only when necessary
3. **Simple Deploy** - 30min setup vs Docker complexity  
4. **Resource Light** - <200MB RAM target