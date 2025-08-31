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

### 規範性文檔（Normative - 機器可驗證）
- **系統約定**: `docs/CONVENTIONS.md` - RFC 2119 規範的系統約定（MUST/SHOULD/MAY）
- **API 契約**: `docs/API_CONTRACTS.md` - 三步驟處理契約索引
- **Schema 規格**: `docs/api/*.schema.json` - 機器可驗證的嚴格格式規範

### 說明性文檔（Non-normative - 導航和概覽）
- **文檔導航**: `docs/README.md` - 規範性 vs 非規範性說明
- **檔案格式**: `docs/FILE_FORMATS.md` - 範例路徑和格式說明
- **處理流程**: `docs/PROCESSING_FLOW.md` - 流程概覽
- **存儲策略**: `docs/STORAGE_STRATEGY.md` - 外掛存儲和保留策略
- **CI 驗證**: `docs/CI_VALIDATION.md` - 本地和 CI 驗證指令

### 產品和技術文檔
- **產品需求**: `docs/PRD.md` - Product requirements and success metrics  
- **技術規格**: `docs/TECHNICAL_SPEC.md` - Technical specification overview and navigation
- **系統架構**: `docs/ARCHITECTURE.md` - Detailed system architecture and design decisions
- **配置參考**: `docs/CONFIG_REFERENCE.md` - Complete configuration options reference
- **數據來源**: `docs/DATA_SOURCES.md` - Data source abstraction and batch processing

### 開發資源
- **Kanban 使用**: `kanban/docs/SOP.md`
- **參考程式庫**: `references/luigi-reference/` 和 `references/crawl4ai-reference/`
- **爬蟲範例**: `docs/CRAWLER_RECIPES.md` - 非規範性技術實作範例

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
    
- **Always**: 遵守規範性文檔的規則 - 所有輸出必須符合 `docs/CONVENTIONS.md` 和對應的 schema
- **Always**: 進行 CI 驗證前檢查 - 使用 `docs/CI_VALIDATION.md` 的本地驗證指令
- **Always**: Seek approval before adding new packages; document rationale in commit message and update `requirements.txt`
- **Always**: Use environment variables (.env file) instead of hardcoded values
- **Always**: Move outdated content to `archived/`
- **Always**: Place temp files in `temp/` and confirm if deletion is needed when done

### **🟢 PREFERRED**

- **Prefer**: Edit `CLAUDE.md` only for indexing/guidance update; place detailed procedures in subdirectories
- **Prefer**: Edit existing docs instead of creating new ones, unless there is a clear gap or modularization need
- **Prefer**: Use environment variables (.env file) for configuration instead of hardcoded values
- **Prefer**: Reference existing documentation modules in `docs/` rather than duplicating content
- **Prefer**: 查閱規範性文檔 (`docs/CONVENTIONS.md`, `docs/API_CONTRACTS.md`) 而非重複內容
- **Prefer**: 使用 `docs/FILE_FORMATS.md` 的範例路徑和格式說明


### **⚠️ CONFLICT RESOLUTION**

- **Always**: If rules appear contradictory or unclear, pause execution and request clarification from the user
- **Never**: Make assumptions or proceed without explicit confirmation

## Pre-Code Checklist

- **Task reference**: Task link/ID from `kanban/docs/BOARD.md`: _____
- **Impact scope** (required): Affected modules/files/behavior: _____
- **Check existing code**: `rg -n "keyword"` or `grep -R "keyword" .`
- **Check duplicate docs**: `find . -name "*.md"`
- **規範性檢查**: 確認輸出符合 `docs/CONVENTIONS.md` 規範（命名、時區、metadata 等）
- **Schema 驗證準備**: 如果產出檔案，確認對應 `docs/api/*.schema.json`
- **Environment setup**: Verify `.env` file with OPENAI_API_KEY if AI processing involved
- **Backup critical files** (if needed): `cp target-file temp/backup_$(date +%Y%m%d)`
- Step-by-step plan of the intended changes:

## Completion Protocol

- **Update kanban**: Mark task as completed using MCP kanban tools
- **Clean up**: Move temp files to appropriate locations, update documentation if needed
- When done: "Development complete, ready for git commit"