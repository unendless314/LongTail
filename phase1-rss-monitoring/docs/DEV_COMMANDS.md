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
python3 switch_strategy.py list     # List available strategies
RSS_STRATEGY=conservative python3 main.py  # Use specific strategy
python3 switch_strategy.py compare balanced aggressive  # Compare strategies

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
```

## Testing & Debug

```bash
# Unit Tests
python3 scripts/tests/test_analysis.py            # Run detection logic tests

# Debug Mode
# Edit config.py: LOG_LEVEL = "DEBUG" then:
python3 main.py                     # Detailed HTML cleaning logs
tail -f logs/rss_monitor.log       # Monitor processing

# Code Backup (for major changes)
./backup.sh main.py                 # Auto-backup before changes
./backup.sh restore main.py 1       # Restore from backup
ls .temp/                           # View backup versions
```

## AI Workflow Rules

⚠️ **Important**: 
1. Work in root directory for Python development
2. Use kanban commands for task management  
3. Consult `kanban/README.md` for troubleshooting

🚫 **Forbidden**: `git commit`, `git push`, `git init` (handled by root directory)
✅ **Allowed**: Code development, testing, documentation updates

⚠️ **When Ready**: Notify user "Development complete, ready for git commit"
