# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Web3 RSS monitoring system for early cryptocurrency project discovery. Processes 600+ RSS feeds on a Mac mini using Python + SQLite.

**✅ Current Status**: MVP v2.0 completed - 191 potential projects discovered  
**🚀 Next Phase**: Optimization stage - see [ROADMAP.md](./ROADMAP.md) for development plans

## Key Resources

- `RAW.opml` - 600+ curated Web3 RSS feeds
- `scripts/opml2Text.py` - OPML extraction utility  
- `MVP_SPEC.md` - Simple "kite" version design (START HERE)
- `kanban/docs/BOARD.md` - Active task management (PRIMARY WORKFLOW)
- `docs/archive/` - Future reference docs (ROADMAP, TECHNICAL_SPEC, etc.)

## Tech Stack (Updated)

- **Environment**: Mac mini (24/7 operation)
- **Language**: Python 3 + feedparser, sqlite3, flask, beautifulsoup4 🆕
- **Database**: SQLite (local, zero-config)
- **Services**: launchd (Mac native scheduling)
- **Management**: brew services
- **Testing**: unittest framework 🆕
- **Logging**: Advanced DEBUG mode 🆕

## Development Commands (Updated)

```bash
# Task Management (PRIMARY WORKFLOW)
npm run board:list          # View current tasks
npm run board:complete -- --id <task-id> --links "commit:abc123"
npm run board:block -- --id <task-id> --reason "waiting for..."

# Development Setup (Updated)
brew install python3
pip3 install -r requirements.txt    # 🆕 Install all dependencies
python3 setup.py                    # Initialize database + import OPML
python3 main.py                     # Process RSS feeds
python3 web.py                      # 🆕 Start web interface (port 5001)

# 🆕 New Testing & Debug Commands  
python3 test_analysis.py            # Run unit tests for detection logic
# Edit config.py: LOG_LEVEL = "DEBUG" then:
python3 main.py                     # Run with detailed HTML cleaning logs
tail -f rss_monitor.log            # Monitor detailed processing logs
```

## 🆕 Recent Upgrades (v2.0)

### HTML Content Optimization
- **Issue**: RSS feeds contain HTML tags that interfere with keyword detection
- **Solution**: BeautifulSoup4 intelligent cleaning, pure text analysis
- **Impact**: 30%+ improvement in project name extraction accuracy
- **Files**: main.py (clean_html_content function), requirements.txt

### Debug Logging System
- **Purpose**: Observe HTML cleaning effects, diagnose detection issues  
- **Control**: Set LOG_LEVEL = "DEBUG" in config.py
- **Output**: Detailed before/after comparison logged to rss_monitor.log
- **Usage**: Enable only when troubleshooting detection problems

### Unit Testing Framework
- **File**: test_analysis.py
- **Coverage**: Keyword detection, project name extraction, HTML cleaning
- **Execution**: python3 test_analysis.py (8 comprehensive tests)
- **Value**: Ensures detection logic accuracy, enables confident configuration changes

### Port Configuration  
- **Change**: Web interface moved from port 5000 → 5001
- **Reason**: macOS AirPlay service conflicts on port 5000
- **Access**: http://localhost:5001

## Development Principles

1. **Mac Native** - Use launchd, brew, Console.app
2. **SQLite First** - Upgrade to PostgreSQL only when necessary  
3. **Simple Deploy** - 30min setup vs Docker complexity
4. **Resource Light** - <200MB RAM target

## Git Management Rules

🚫 **STRICTLY FORBIDDEN:**
- `git commit` - All commits handled by root directory
- `git push` - Prevents accidental pushes to wrong repos
- `git init` - Avoids nested repository conflicts

✅ **ALLOWED:**
- Code development and file creation/modification
- Testing and program execution  
- Documentation updates

⚠️ **WORKFLOW:**
When ready for commit, notify user: "Development complete, ready for git commit"

## Code Safety During Development

🛡️ **Temp Backup System** (Recommended for complex refactoring):

```bash
# Before major code changes, use the lightweight backup system:
./backup.sh main.py              # Auto-increments to main_v2.py, main_v3.py, etc.
./backup.sh restore main.py 1    # Quick restore from .temp/main_v1.py
ls .temp/                        # View all versions
```

**When to use temp backups:**
- ✅ Refactoring existing working code (especially main.py, web.py)  
- ✅ Experimental features that might break core functionality
- ✅ Large multi-file changes where git stash isn't available
- ⚠️ **Alternative**: For new files or low-risk changes, direct development is fine

**Benefits over manual copying:**
- Auto-incrementing version numbers (v1, v2, v3...)
- Standardized naming convention  
- Quick restoration with helper script
- No pollution of main directory
- Lightweight and git-compliant (respects git restrictions)

## 🚀 Next Development Phase (Optimization Stage)

**MVP Status**: ✅ Successfully completed - system validated with 191 detected projects

**Current Focus**: System optimization and enhancement. See [ROADMAP.md](./ROADMAP.md) for complete development plan.

### 🎯 Recommended Starting Point

**Phase 1.1: CSV Configuration System** - Priority #1
- **Goal**: Replace hardcoded keywords in Python with maintainable CSV files
- **Impact**: Dramatically reduce keyword maintenance costs
- **Files to modify**: config.py, main.py
- **Why first**: Foundation for all subsequent optimizations

### 📋 Development Phases Overview

1. **Phase 1**: Data-driven Strategy Optimization (CSV config + evaluation framework)
2. **Phase 2**: Production-grade Deployment 
3. **Phase 3**: Intelligent Hybrid System (Rules + AI)

### 🔄 Development Workflow for Optimization

```bash
# 1. Verify current system works
python3 test_analysis.py

# 2. Choose a phase from ROADMAP.md
# 3. Use backup system for major changes
./backup.sh main.py

# 4. Implement incrementally with tests
# 5. Validate with evaluation framework
```

**Note**: All optimization work should maintain backward compatibility with existing MVP functionality.