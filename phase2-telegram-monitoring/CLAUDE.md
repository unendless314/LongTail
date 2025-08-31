# CLAUDE.md
Development guide for Claude Code (claude.ai/code) when working with this Telegram monitoring system.


## Project Overview
Phase 2 Telegram monitoring system for early cryptocurrency project discovery. Monitors Telegram channels using Python + Telethon + SQLite, designed to complement Phase 1 RSS monitoring.

**Status**: Documentation and architecture complete, ready for Phase 2.1 implementation
**Strategy**: Code template reuse from Phase 1, Telegram schema designed for optimal data capture
**Scope**: Independent system, integration handled by Phase 6
**Workflow**: Implement → Test → Deploy (independent system)


## Quick Start
```bash
# Setup
pip3 install -r requirements.txt
python3 setup.py

# Configure Telegram API (required)
export TELEGRAM_API_ID="your_api_id"
export TELEGRAM_API_HASH="your_api_hash"  
export TELEGRAM_PHONE="your_phone_number"

# Run
python3 main.py    # Monitor Telegram channels  
python3 web.py     # Web interface (localhost:5002)

# Test
python3 -m pytest scripts/tests/

# Debug mode
LOG_LEVEL=DEBUG python3 main.py
```


## Key Resources & Documentation
- **Technical Specification**: `docs/TECHNICAL_SPEC.md`
- **System Architecture**: `docs/SYSTEM_OVERVIEW.md`
- **Product Requirements**: `Phase2-Telegram-監控系統-PRD.md`
- **Development Commands**: `docs/DEV_COMMANDS.md`
- **Channel Configuration**: `channels.csv`
- **Phase 1 Integration Guide**: See `strategies/` (shared with Phase 1)


## Critical Rules

### 🚫 FORBIDDEN
- **Never**: Create `.md` files in root directory (except `CLAUDE.md` and `README.md`)
- **Never**: Create duplicate docs (check `docs/` first)
- **Never**: Run `git commit`, `git push`, or `git init` (handled at root level per CLAUDE.md policy)
- **Never**: Modify Phase 1 files directly (coordinate through root level)
- **Never**: Hardcode Telegram API credentials in source code

### ✅ REQUIRED
- **Always**: Use kanban MCP for task management (inherited from root)
- **Always**: Follow two-phase workflow for code modifications:
  1. Planning Phase → Clear step-by-step plan
  2. Execution Phase → Implementation following Phase 1 code patterns
- **Always**: Test Telegram API connectivity before deployment
- **Always**: Use environment variables for all API credentials
- **Always**: Follow Phase 1's logging and error handling patterns
- **Always**: Design schema for optimal Telegram data capture (不削足適履)
- **Always**: Handle rate limiting with FloodWait and sleep between channels
- **Always**: Use proper file locations (data/, logs/) and update .gitignore
- **Always**: Implement incremental fetch with last_message_id tracking

### 🟢 PREFERRED
- **Prefer**: Copy Phase 1 code templates and adapt for Telegram
- **Prefer**: Natural Telegram data structures over forced compatibility
- **Prefer**: Reuse `strategies/` concept but with Telegram-optimized keywords
- **Prefer**: Same testing patterns and frameworks as Phase 1
- **Prefer**: Edit existing docs instead of creating new ones


### ⚠️ CONFLICT RESOLUTION
- **Always**: If Telegram API changes affect functionality, document workarounds
- **Always**: Prioritize optimal Telegram data capture over compatibility concerns
- **Never**: Force Telegram data into RSS-like structures


## Phase 2 Development Phases

### Phase 2.1: Fast Clone (3-5 days)
```bash
# Copy Phase 1 core files and adapt configs
cp ../phase1-rss-monitoring/{db.py,html_utils.py,dedup_utils.py,analysis.py} .
# Modify setup.py for Telegram schema
# Create basic telegram fetcher
```

### Phase 2.2: Core Adaptation (5-7 days)  
```bash
# Adapt storage.py for message storage
# Implement TelegramFetcher class
# Test basic message collection pipeline
```

### Phase 2.3: Validation & Polish (2-3 days)
```bash
# Comprehensive testing with real Telegram data
# Web interface for Telegram messages
# Performance optimization and deployment
```


## Pre-Code Checklist
- **Task reference**: Task link/ID: _____
- **Impact scope**: Affected modules and functionality: _____
- **Template source**: `rg -n "keyword" ../phase1-rss-monitoring/`
- **Check existing docs**: `find docs/ -name "*.md"`
- **Telegram API test**: Verify API credentials and channel access
- **Step-by-step plan**:
  1. Copy relevant Phase 1 code templates
  2. Adapt for Telegram message structure
  3. Test with real Telegram data
  4. Optimize for Telegram-specific features


## Data Design Philosophy

### Natural Telegram Schema
```
Telegram API → telegram_messages → potential_projects
```

**Telegram-First Design:**
- Store `text_content`, `media_type`, `views`, `reactions` as they come
- Preserve `sender_id`, `forwarded_from`, `reply_to` information  
- Extract URLs, contract addresses, mentions naturally
- Use Telegram message IDs for deduplication

### Phase 1 Template Reuse
- Copy `main.py` structure → adapt for Telegram fetching
- Copy `storage.py` patterns → adapt for message storage
- Copy `analysis.py` logic → adapt for text vs title+summary
- Copy `web.py` routes → adapt for message display


## Completion Protocol
- **Phase 2.1 Complete**: "Basic Telegram monitoring functional, ready for Phase 2.2"
- **Phase 2.2 Complete**: "Core pipeline working, ready for Phase 2.3"  
- **Phase 2.3 Complete**: "Phase 2 complete, independent system ready for deployment"
- **When done**: "Development complete, ready for git commit coordination at root level"


## Emergency Procedures
- **API Quota Exceeded**: Check rate limiting, implement backoff
- **Channel Access Denied**: Verify public channel status, update channels.csv
- **Database Issues**: Check SQLite permissions and disk space
- **Memory Issues**: Optimize message batch processing