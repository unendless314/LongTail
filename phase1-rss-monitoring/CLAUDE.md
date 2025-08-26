# CLAUDE.md
Development guide for Claude Code (claude.ai/code) when working with this RSS monitoring system.


## Project Overview
Web3 RSS monitoring system for early cryptocurrency project discovery. Processes 600+ RSS feeds on a Mac mini using Python + SQLite.

**Status**: MVP completed - 191 potential projects discovered 
**Next Phase**: See strategic tasks tagged `[EPIC]` in `kanban/docs/BOARD.md`
**Workflow**: Choose tasks from `kanban/docs/BOARD.md` → implement → test → complete


## Quick Start
```bash
# Setup
pip3 install -r requirements.txt
python3 setup.py

# Run
python3 main.py    # Process RSS feeds  
python3 web.py     # Web interface (localhost:5001)

# Test
python3 scripts/tests/test_analysis.py

# Debug mode (edit config.py: LOG_LEVEL = "DEBUG" first)
```


## Key Resources & Documentation
- **Kanban Usage Guide**: `kanban/docs/SOP.md`
- **Development Commands**: `docs/DEV_COMMANDS.md`
- **System Architecture**: `docs/SYSTEM_OVERVIEW.md`
- **Testing Guide**: `docs/TESTING.md`
- **Future Improvements**: `docs/FUTURE_IMPROVEMENTS.md`
- **User README**: `README.md`
- **Archive References**: `docs/archive/`


## Critical Rules

### 🚫 FORBIDDEN
- **Never**: Create `.md` files in root directory (except `CLAUDE.md` and `README.md`)
- **Never**: Create duplicate docs (run `grep/find` to check first)
- **Never**: Run `git commit`, `git push`, or `git init` (these are handled at the root level)

### ✅ REQUIRED
- **Always**: Use kanban CLI for task management
- **Always**: Follow a two-phase workflow for any code modification
  1. Planning Phase → Output a clear step-by-step plan of the intended changes
  2. Execution Phase → Apply the plan and output final code
- **Always**: Seek approval before adding new packages; document rationale in commit message and update `requirements.txt`
- **Always**: Use environment variables instead of hardcoded values
- **Always**: Move outdated content to `archive/`
- **Always**: Place temporary files in `temp/` and confirm if deletion is needed when done


### 🟢 PREFERRED
- **Prefer**: Edit `CLAUDE.md` only for indexing/guidance update; place detailed procedures in subdirectories
- **Prefer**: Edit existing docs instead of creating new ones, unless there is a clear gap or modularization need


### ⚠️ CONFLICT RESOLUTION
- **Always**: If rules appear contradictory or unclear, pause execution and request clarification from the user  
- **Never**: Make assumptions or proceed without explicit confirmation


## Pre-Code Checklist
- **Task reference**: Task link/ID: _____
- **Impact scope** (required): Affected modules/files/behavior: _____
- **Check existing code**: `rg -n "keyword"` or `grep -R "keyword" .`
- **Check duplicate docs**: `find . -name "*.md"`
- **Backup critical files** (if needed): `cp target-file temp/backup_$(date +%Y%m%d)`
- **Step-by-step plan of the intended changes**:


## Completion Protocol
- When done: "Development complete, ready for git commit"