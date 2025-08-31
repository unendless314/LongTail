#!/usr/bin/env node

import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { z } from 'zod';
import { fileURLToPath } from 'url';
import path from 'path';
import { execSync } from 'child_process';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Ensure we're in the kanban directory
const KANBAN_ROOT = path.resolve(__dirname, '..');
process.chdir(KANBAN_ROOT);

// Create MCP server
const mcpServer = new McpServer({
  name: 'kanban-mcp-server',
  version: '1.0.0'
});

// Helper function to run kanban CLI commands
function runKanbanCommand(args) {
  try {
    const cwdNow = process.cwd();
    const boardPath = cwdNow.endsWith(path.sep + 'kanban') || path.basename(cwdNow) === 'kanban'
      ? path.join(cwdNow, 'docs', 'BOARD.md')
      : path.join(cwdNow, 'kanban', 'docs', 'BOARD.md');
    const result = execSync(`node scripts/board.mjs ${args}`, {
      encoding: 'utf8',
      cwd: cwdNow,
      env: {
        ...process.env,
        BOARD_PATH: boardPath,
        BOARD_LOCK_FILE: path.join(path.dirname(boardPath), '.board.lock'),
        BOARD_ARCHIVE_DIR: path.join(path.dirname(boardPath), 'board-archive'),
      },
      stdio: ['inherit', 'pipe', 'pipe']
    });
    return result.trim();
  } catch (error) {
    throw new Error(`Kanban command failed: ${error.message}`);
  }
}

// Register tools
mcpServer.registerTool('kanban_create', {
  description: 'Create a new task in the Kanban board',
  inputSchema: {
    title: z.string().describe('Task title'),
    owner: z.string().describe('Task owner (ai:<name> or human:<name>)'),
    due: z.string().optional().describe('Due date (YYYY-MM-DD, optional)')
  }
}, async ({ title, owner, due }) => {
  let cmd = `create --title "${title}" --owner ${owner}`;
  if (due) cmd += ` --due ${due}`;
  
  runKanbanCommand(cmd);
  return {
    content: [{
      type: 'text',
      text: `Created task: ${title}`
    }]
  };
});

mcpServer.registerTool('kanban_complete', {
  description: 'Mark a task as completed',
  inputSchema: {
    id: z.string().describe('Task ID'),
    links: z.string().optional().describe('Links (pr:#123 | commit:abc, optional)')
  }
}, async ({ id, links }) => {
  let cmd = `complete --id ${id}`;
  if (links) cmd += ` --links "${links}"`;
  
  runKanbanCommand(cmd);
  return {
    content: [{
      type: 'text',
      text: `Completed task: ${id}`
    }]
  };
});

mcpServer.registerTool('kanban_block', {
  description: 'Block a task with reason and review date',
  inputSchema: {
    id: z.string().describe('Task ID'),
    reason: z.string().describe('Blocking reason'),
    review: z.string().describe('Review date (YYYY-MM-DD)')
  }
}, async ({ id, reason, review }) => {
  runKanbanCommand(`block --id ${id} --reason "${reason}" --review ${review}`);
  return {
    content: [{
      type: 'text',
      text: `Blocked task: ${id}`
    }]
  };
});

mcpServer.registerTool('kanban_unblock', {
  description: 'Unblock a task',
  inputSchema: {
    id: z.string().describe('Task ID')
  }
}, async ({ id }) => {
  runKanbanCommand(`unblock --id ${id}`);
  return {
    content: [{
      type: 'text',
      text: `Unblocked task: ${id}`
    }]
  };
});

mcpServer.registerTool('kanban_move', {
  description: 'Move a task to different section',
  inputSchema: {
    id: z.string().describe('Task ID'),
    to: z.string().describe('Target section (TODO|BLOCKED)')
  }
}, async ({ id, to }) => {
  runKanbanCommand(`move --id ${id} --to ${to}`);
  return {
    content: [{
      type: 'text',
      text: `Moved task: ${id} to ${to}`
    }]
  };
});

mcpServer.registerTool('kanban_edit', {
  description: 'Edit task properties',
  inputSchema: {
    id: z.string().describe('Task ID'),
    title: z.string().optional().describe('New title (optional)'),
    owner: z.string().optional().describe('New owner (optional)'),
    due: z.string().optional().describe('New due date (optional)')
  }
}, async ({ id, title, owner, due }) => {
  let cmd = `edit --id ${id}`;
  if (title) cmd += ` --title "${title}"`;
  if (owner) cmd += ` --owner ${owner}`;
  if (due) cmd += ` --due ${due}`;
  
  runKanbanCommand(cmd);
  return {
    content: [{
      type: 'text',
      text: `Edited task: ${id}`
    }]
  };
});

mcpServer.registerTool('kanban_list', {
  description: 'List all tasks in the board',
  inputSchema: {}
}, async () => {
  const output = runKanbanCommand('list');
  return {
    content: [{
      type: 'text',
      text: output
    }]
  };
});

mcpServer.registerTool('kanban_archive', {
  description: 'Archive completed tasks',
  inputSchema: {}
}, async () => {
  runKanbanCommand('archive');
  return {
    content: [{
      type: 'text',
      text: 'Archive completed'
    }]
  };
});

// Start server
async function main() {
  const transport = new StdioServerTransport();
  await mcpServer.connect(transport);
  console.error('Kanban MCP Server connected');
}

main().catch(console.error);
