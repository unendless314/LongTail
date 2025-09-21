# Lightboard（臨時筆記看板）AI 使用SOP

適用對象：在專案中以「臨時筆記／工作記錄」方式使用的 AI 協作者（2–3 位）。
目標：零依賴、單檔看板、可於新專案直接攜帶，最少學習成本即可安全協作。

---

## 核心原則
- 單一資料來源：只使用模組目錄內的 `kanban/docs/BOARD.md`（分區：`TODO | BLOCKED | DONE`）。
- 一律用 CLI 操作：請勿手改 `BOARD.md`，避免格式與競態問題。
- 輕量最優先：不做自動重試與重度流程控管；保持易攜、易替換。
- 可追溯：Commit/PR 需引用 `board:<id>`，DONE 可附 `(pr|commit|spec|prd)` 連結。

## 快速上手
**MCP 方式**：無需設定，AI 可直接使用上述 MCP 工具
**CLI 方式**：需要 Node.js 18+，系統會自動建立初始看板檔案

## 💡 推薦：MCP (Model Context Protocol) 使用方式

**適用對象**：Claude Code 或其他支援 MCP 的 AI 工具。
**優勢**：無需記憶複雜指令語法，AI 可直接調用看板功能。

### MCP 工具列表
AI 可直接使用以下工具：
- `mcp__kanban__kanban_create` - 建立新任務 (需要: title, owner; 可選: due)
- `mcp__kanban__kanban_complete` - 標記任務完成 (需要: id; 可選: links)
- `mcp__kanban__kanban_block` - 阻塞任務 (需要: id, reason, review)
- `mcp__kanban__kanban_unblock` - 解除阻塞 (需要: id)
- `mcp__kanban__kanban_move` - 移動任務 (需要: id, to)
- `mcp__kanban__kanban_edit` - 編輯任務 (需要: id; 可選: title, owner, due)
- `mcp__kanban__kanban_list` - 列出所有任務
- `mcp__kanban__kanban_archive` - 歸檔已完成任務

**參數格式：**
- `owner`: `ai:claude` 或 `human:username`
- `due/review`: `YYYY-MM-DD` 格式
- `to`: `TODO` 或 `BLOCKED`
- `links`: `pr:#123` 或 `commit:abc123`

### 備選：CLI 使用方式

**執行方式**：在 kanban 目錄內執行，或在根目錄使用 `npm --prefix kanban run`

**常用指令**：
```bash
npm run board:create  -- --title "修正登入錯誤" --owner ai:your-ai [--due 2025-08-20]
npm run board:edit    -- --id 20250811-fix-login --title "調整登入驗證" [--owner human:you] [--due YYYY-MM-DD]
npm run board:block   -- --id 20250811-fix-login --reason "等待後端API" --review 2025-08-21
npm run board:unblock -- --id 20250811-fix-login
npm run board:complete-- --id 20250811-fix-login --links "pr:#123 | spec:SPEC-AUTH"
npm run board:move    -- --id 20250811-fix-login --to TODO|BLOCKED  # 不可直接移動到 DONE，請用 complete
npm run board:list
npm run board:archive
npm run lint:board
npm run validate:pr   # 由CI在PR上執行，也可本地檢查
npm run board:clean-lock
```

## 看板條目格式（供AI理解與Lint）
- ID：`YYYYMMDD-<slug>(-N)`；CLI 會自動去重（`-2`, `-3` …）。**支持中文字符**
- 擁有者：`ai:<name>` 或 `human:<name>`（小寫、數字、`._-`）。
- 日期：UTC `YYYY-MM-DD`（`due | review | completed`）。
- 區塊格式（摘要）：
  - TODO：`- [ ] <id> — <title> (owner: ...) [due: YYYY-MM-DD]`
  - BLOCKED：`- [ ] ... [blocked: <reason>; review: YYYY-MM-DD]`
  - DONE：`- [x] ... [completed: YYYY-MM-DD] (pr|commit|spec|prd: ...)`

## 標題格式說明

**基本格式：**
- 支援中文標題，如：`修正登入錯誤`
- 系統自動生成 ID 格式：`20250828-修正登入錯誤`

**層級化標籤（方便評估工作量）：**
- `[EPIC]` - 大方向里程碑（週-月級別）
- `[STORY]` - 功能塊（2-5天級別）  
- `[TASK]` - 具體工作（半天-1天級別）
- `[BUG]` - 問題修復
- `[DOC]` - 文檔更新

**使用範例：**
```bash
# 大方向（Epic 層級）
mcp__kanban__kanban_create --title "[EPIC]Phase6智能分析系統" --owner ai:claude

# 功能塊（Story 層級）
mcp__kanban__kanban_create --title "[STORY]建立批量處理機制" --owner ai:claude

# 具體任務（Task 層級）
mcp__kanban__kanban_create --title "[TASK]實作文章標題過濾" --owner ai:claude
```

**快速過濾檢視：**
- 只看大方向：搜尋 `[EPIC]` 標籤
- 只看具體任務：搜尋 `[TASK]` 標籤

## 基本使用流程

**MCP 方式（推薦）：**
1. 建立任務：使用 `mcp__kanban__kanban_create`
2. 查看任務：使用 `mcp__kanban__kanban_list`
3. 完成任務：使用 `mcp__kanban__kanban_complete`

**CLI 方式（備選）：**
```bash
# 建立任務
npm run board:create -- --title "撰寫 README" --owner ai:claude

# 查看任務
npm run board:list

# 完成任務
npm run board:complete -- --id <任務ID> --links "pr:#123"

# 歸檔舊任務
npm run board:archive
```


## 併發處理
- 多人同時操作時會顯示忙碌訊息，請稍後重試
- 如持續無法操作，可執行：`npm run board:clean-lock`

## Git 整合
- 完成任務時可在 `--links` 參數中附上 PR 或 commit 資訊
- 例如：`--links "pr:#123 | commit:abc123"`

## 系統維護
- 檢查格式：`npm run lint:board`
- 歸檔舊任務：`npm run board:archive`

## 常見問題
- **看板忙碌**：稍後重試，必要時執行 `board:clean-lock`
- **找不到任務 ID**：使用 `board:list` 查看所有任務
- **無法移動到完成**：使用 `complete` 指令而非 `move` 指令

## 使用建議
- 任務名稱要具體明確
- 阻塞任務必須說明原因和檢視日期
- 完成任務時建議附上相關連結
- 定期歸檔舊任務保持看板清潔

---

本輕量看板系統支援多人 AI 協作，提供簡潔的任務管理功能。推薦優先使用 MCP 方式，更加直覺方便。
