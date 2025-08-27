# Development Commands Reference

## Prerequisites

**Required Software:**
- Python 3.8+ 
- Node.js 18+ (for kanban task management)

**Installation:**
```bash
# macOS
brew install python3 node

# Verify versions
python3 --version  # Should be 3.8+
node --version     # Should be 18+
```

## Task Management (PRIMARY WORKFLOW)

```bash
# View current tasks
npm --prefix kanban run board:list

# Create new task
npm --prefix kanban run board:create -- --title "Task Name" --owner ai:claude --due 2024-09-01

# Complete task
npm --prefix kanban run board:complete -- --id <task-id> --links "commit:abc123"

# Filter by tag
npm --prefix kanban run board:list | grep "\[EPIC\]"    # Strategic level
npm --prefix kanban run board:list | grep "\[STORY\]"   # Feature level  
npm --prefix kanban run board:list | grep "\[TASK\]"    # Daily work
```

See `kanban/docs/SOP.md` for complete kanban usage guide.

## Development Setup

```bash
# Dependencies
brew install python3
pip3 install -r requirements.txt

# Initialize system
python3 setup.py                    # Database + import OPML
```

## Core Operations

```bash
# RSS Processing
python3 main.py                     # Process RSS feeds

# Web Interface  
python3 web.py                      # Start at localhost:5001

# Strategy Management (CSV System)
python3 scripts/switch_strategy.py list     # List available strategies
RSS_STRATEGY=conservative python3 main.py  # Use specific strategy
python3 scripts/switch_strategy.py compare balanced aggressive  # Compare strategies

## Health Logging & Pruning

```bash
# Enable per-run health logging (built into main.py)
python3 main.py

# Inspect logs in DB (SQLite): tables `run_history`, `fetch_logs`

# Prune consistently failing sources (soft-disable)
python3 scripts/prune_sources.py --days 14 --min 5

# Re-enable a source manually (example: id=123)
sqlite3 data/rss.db "UPDATE sources SET disabled = 0 WHERE id = 123;"
```

## Testing & Debug

```bash
# Unit Tests - Modular Test Suite (v3.0)
python3 scripts/tests/test_fetcher.py            # Fetcher module tests (13 cases)
python3 scripts/tests/test_storage.py            # Storage module tests (15 cases)
python3 scripts/tests/test_analysis.py           # Analysis logic tests

# Legacy tests (if available)
python3 scripts/tests/test_etag.py               # ETag conditional fetch
python3 scripts/tests/test_dedup.py              # Content deduplication
python3 scripts/tests/test_retry.py              # Error retry mechanism
python3 scripts/tests/test_non_etag_error_capture.py  # Error handling

# Debug Mode - Environment Variable Approach
LOG_LEVEL=DEBUG python3 main.py                  # Detailed HTML cleaning logs
RSS_STRATEGY=balanced python3 main.py            # Use specific strategy
HEALTH_SCHEMA_BOOTSTRAP=0 python3 main.py        # Disable run-time DDL (production)
tail -f logs/rss_monitor.log                     # Monitor processing

# Statistics CLI
python3 scripts/cli/etag_stats.py                # ETag usage statistics
python3 scripts/cli/dedup_stats.py               # Deduplication statistics

# Code Backup (for major changes)
./scripts/backup.sh main.py                              # Auto-backup before changes
./scripts/backup.sh restore main.py 1                    # Restore from backup
ls .temp/                                        # View backup versions
```

## Database Operations

```bash
# Connection Best Practices
# Always use: db.get_db_connection() or db.get_direct_connection()
# Avoid: sqlite3.connect() directly

# Manual Database Tasks
sqlite3 data/rss.db "SELECT COUNT(*) FROM articles;"
sqlite3 data/rss.db "UPDATE sources SET disabled = 0 WHERE id = 123;"
```

## AI Workflow Rules

⚠️ **Important**: 
1. Work in root directory for Python development
2. Use kanban commands for task management  
3. Consult `kanban/README.md` for troubleshooting

🚫 **Forbidden**: `git commit`, `git push`, `git init` (handled by root directory)
✅ **Allowed**: Code development, testing, documentation updates

⚠️ **When Ready**: Notify user "Development complete, ready for git commit"
