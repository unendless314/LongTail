# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Phase 6 is an intelligent analysis system that processes thousands of RSS articles from Phase 1 to automatically discover unknown crypto projects. It uses file-based architecture for modular isolation and Luigi workflows for reliable task orchestration.

**Key Design Principles:**
- File-exchange architecture (CSV/JSONL) for zero coupling between phases
- Custom AI modules calling OpenAI API directly for full control
- Multi-layer crawler strategy (Crawl4AI + requests fallback)
- Batch processing optimization to save 60-80% API costs
- Staged evolution from MVP (CSV, manual) to production (JSONL, automated)

**Status**: Framework Ready - Complete technical documentation, configuration system, and project structure

**Current Implementation Status**: 
- **Framework Ready**: Complete technical documentation, configuration system, and project structure
- **Reference Libraries Available**: Luigi and Crawl4AI reference codebases downloaded in `references/` 
- **Implementation Pending**: Core business logic in `src/` directories awaits development
- **Configuration System Complete**: Full environment variable system with crawler compliance features

**Next Phase**: See strategic tasks tagged `[EPIC]` in `kanban/docs/BOARD.md`

**Workflow**: Choose tasks from `kanban/docs/BOARD.md` → implement → test → complete

## Key Resources & Documentation

- **Kanban Usage Guide**: `kanban/docs/SOP.md`
- **System Architecture**: `docs/ARCHITECTURE.md` - Detailed system architecture and design decisions
- **Product Requirements**: `docs/PRD.md` - Product requirements and success metrics  
- **Technical Specification**: `docs/TECHNICAL_SPEC.md` - Technical specification overview and navigation
- **Configuration Reference**: `docs/CONFIG_REFERENCE.md` - Complete configuration options reference
- **Processing Flow**: `docs/PROCESSING_FLOW.md` - Detailed processing step implementation
- **Data Sources**: `docs/DATA_SOURCES.md` - Data source abstraction and batch processing
- **File Formats**: `docs/FILE_FORMATS.md` - Input/output file format specifications
- **Reference Libraries**: `references/luigi-reference/` and `references/crawl4ai-reference/`

## **Critical Rules**

### **🚫 FORBIDDEN**

- **Never**: Create `.md` files in root directory (except `CLAUDE.md` and `README.md`)
- **Never**: Create duplicate docs (run `grep/find` to check first)
- **Never**: Run `git commit`, `git push`, or `git init` (these are handled at the root level)

### ✅ REQUIRED

- **Always**: Use kanban MCP for task management (see `kanban/docs/SOP.md` for MCP tools)
- **Always**: Follow a two-phase workflow for any code modification
    
    1. Planning Phase → Output a clear step-by-step plan of the intended changes
    2. Execution Phase → Apply the plan and output final code
    
- **Always**: Seek approval before adding new packages; document rationale in commit message and update `requirements.txt`
- **Always**: Use environment variables (.env file) instead of hardcoded values
- **Always**: Move outdated content to `archive/`
- **Always**: Place temp files in `temp/` and confirm if deletion is needed when done

### **🟢 PREFERRED**

- **Prefer**: Edit `CLAUDE.md` only for indexing/guidance update; place detailed procedures in subdirectories
- **Prefer**: Edit existing docs instead of creating new ones, unless there is a clear gap or modularization need
- **Prefer**: Use environment variables (.env file) for configuration instead of hardcoded values
- **Prefer**: Reference existing documentation modules in `docs/` rather than duplicating content


### **⚠️ CONFLICT RESOLUTION**

- **Always**: If rules appear contradictory or unclear, pause execution and request clarification from the user
- **Never**: Make assumptions or proceed without explicit confirmation

## Pre-Code Checklist

- **Task reference**: Task link/ID from `kanban/docs/BOARD.md`: _____
- **Impact scope** (required): Affected modules/files/behavior: _____
- **Check existing code**: `rg -n "keyword"` or `grep -R "keyword" .`
- **Check duplicate docs**: `find . -name "*.md"`
- **Environment setup**: Verify `.env` file with OPENAI_API_KEY if AI processing involved
- **Backup critical files** (if needed): `cp target-file temp/backup_$(date +%Y%m%d)`
- Step-by-step plan of the intended changes:

## Completion Protocol

- **Update kanban**: Mark task as completed using MCP kanban tools
- **Clean up**: Move temp files to appropriate locations, update documentation if needed
- When done: "Development complete, ready for git commit"