#!/usr/bin/env node
import { fileURLToPath } from 'url';
import path from 'path';
import fs from 'fs/promises';
import { execSync } from 'child_process';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Import BoardCLI from existing board.mjs
// We'll create a module export version of BoardCLI
// Note: Avoid capturing cwd at module load; resolve dynamically per call.
const CONFIG_PATH = path.join(process.cwd(), '.boardrc.json');

// Simple CLI-based implementation for maximum compatibility
export class KanbanMCP {
  constructor() {
    this.boardScript = path.join(__dirname, 'board.mjs');
  }

  async runCommand(args) {
    try {
      // Dynamically resolve board path each time based on current cwd
      // If running from the kanban dir, BOARD.md lives in ./docs
      // Otherwise assume a ./kanban/docs layout from the caller's cwd
      const cwdNow = process.cwd();
      const boardPath = cwdNow.endsWith(path.sep + 'kanban') || path.basename(cwdNow) === 'kanban'
        ? path.join(cwdNow, 'docs', 'BOARD.md')
        : path.join(cwdNow, 'kanban', 'docs', 'BOARD.md');

      const result = execSync(`node ${this.boardScript} ${args.join(' ')}`, {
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
      throw new Error(`Command failed: ${error.message}`);
    }
  }

  // MCP Tool implementations
  async create(params) {
    const { title, owner, due } = params;
    if (!title) throw new Error('title is required');
    if (!owner) throw new Error('owner is required');
    
    const args = ['create', '--title', `"${title}"`, '--owner', owner];
    if (due) args.push('--due', due);
    
    await this.runCommand(args);
    return { success: true, message: `Created task: ${title}` };
  }

  async complete(params) {
    const { id, links } = params;
    if (!id) throw new Error('id is required');
    
    const args = ['complete', '--id', id];
    if (links) args.push('--links', `"${links}"`);
    
    await this.runCommand(args);
    return { success: true, message: `Completed task: ${id}` };
  }

  async block(params) {
    const { id, reason, review } = params;
    if (!id) throw new Error('id is required');
    if (!reason) throw new Error('reason is required');
    if (!review) throw new Error('review date is required');
    
    await this.runCommand(['block', '--id', id, '--reason', `"${reason}"`, '--review', review]);
    return { success: true, message: `Blocked task: ${id}` };
  }

  async unblock(params) {
    const { id } = params;
    if (!id) throw new Error('id is required');
    
    await this.runCommand(['unblock', '--id', id]);
    return { success: true, message: `Unblocked task: ${id}` };
  }

  async move(params) {
    const { id, to } = params;
    if (!id) throw new Error('id is required');
    if (!to) throw new Error('target section is required');
    
    await this.runCommand(['move', '--id', id, '--to', to]);
    return { success: true, message: `Moved task: ${id} to ${to}` };
  }

  async edit(params) {
    const { id, title, owner, due } = params;
    if (!id) throw new Error('id is required');
    
    const args = ['edit', '--id', id];
    if (title) args.push('--title', `"${title}"`);
    if (owner) args.push('--owner', owner);
    if (due) args.push('--due', due);
    
    await this.runCommand(args);
    return { success: true, message: `Edited task: ${id}` };
  }

  async list() {
    try {
      const output = await this.runCommand(['list']);
      return { success: true, board: output };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async archive() {
    await this.runCommand(['archive']);
    return { success: true, message: 'Archive completed' };
  }
}

// MCP Server Protocol Implementation
class MCPKanbanServer {
  constructor() {
    this.kanban = new KanbanMCP();
    this.tools = {
      'kanban_create': {
        description: 'Create a new task in the Kanban board',
        inputSchema: {
          type: 'object',
          properties: {
            title: { type: 'string', description: 'Task title' },
            owner: { type: 'string', description: 'Task owner (ai:<name> or human:<name>)' },
            due: { type: 'string', description: 'Due date (YYYY-MM-DD, optional)' }
          },
          required: ['title', 'owner']
        }
      },
      'kanban_complete': {
        description: 'Mark a task as completed',
        inputSchema: {
          type: 'object',
          properties: {
            id: { type: 'string', description: 'Task ID' },
            links: { type: 'string', description: 'Links (pr:#123 | commit:abc, optional)' }
          },
          required: ['id']
        }
      },
      'kanban_block': {
        description: 'Block a task with reason and review date',
        inputSchema: {
          type: 'object',
          properties: {
            id: { type: 'string', description: 'Task ID' },
            reason: { type: 'string', description: 'Blocking reason' },
            review: { type: 'string', description: 'Review date (YYYY-MM-DD)' }
          },
          required: ['id', 'reason', 'review']
        }
      },
      'kanban_unblock': {
        description: 'Unblock a task',
        inputSchema: {
          type: 'object',
          properties: {
            id: { type: 'string', description: 'Task ID' }
          },
          required: ['id']
        }
      },
      'kanban_move': {
        description: 'Move a task to different section',
        inputSchema: {
          type: 'object',
          properties: {
            id: { type: 'string', description: 'Task ID' },
            to: { type: 'string', description: 'Target section (TODO|BLOCKED)' }
          },
          required: ['id', 'to']
        }
      },
      'kanban_edit': {
        description: 'Edit task properties',
        inputSchema: {
          type: 'object',
          properties: {
            id: { type: 'string', description: 'Task ID' },
            title: { type: 'string', description: 'New title (optional)' },
            owner: { type: 'string', description: 'New owner (optional)' },
            due: { type: 'string', description: 'New due date (optional)' }
          },
          required: ['id']
        }
      },
      'kanban_list': {
        description: 'List all tasks in the board',
        inputSchema: {
          type: 'object',
          properties: {},
          required: []
        }
      },
      'kanban_archive': {
        description: 'Archive completed tasks',
        inputSchema: {
          type: 'object',
          properties: {},
          required: []
        }
      }
    };
  }

  async handleRequest(request) {
    try {
      switch (request.method) {
        case 'initialize':
          return {
            id: request.id,
            result: {
              protocolVersion: '2024-11-05',
              capabilities: {
                tools: {}
              },
              serverInfo: {
                name: 'kanban-mcp-server',
                version: '1.0.0'
              }
            }
          };

        case 'tools/list':
          return {
            id: request.id,
            result: {
              tools: Object.entries(this.tools).map(([name, tool]) => ({
                name,
                description: tool.description,
                inputSchema: tool.inputSchema
              }))
            }
          };

        case 'tools/call':
          const toolName = request.params.name;
          const params = request.params.arguments || {};
          
          let result;
          switch (toolName) {
            case 'kanban_create':
              result = await this.kanban.create(params);
              break;
            case 'kanban_complete':
              result = await this.kanban.complete(params);
              break;
            case 'kanban_block':
              result = await this.kanban.block(params);
              break;
            case 'kanban_unblock':
              result = await this.kanban.unblock(params);
              break;
            case 'kanban_move':
              result = await this.kanban.move(params);
              break;
            case 'kanban_edit':
              result = await this.kanban.edit(params);
              break;
            case 'kanban_list':
              result = await this.kanban.list(params);
              break;
            case 'kanban_archive':
              result = await this.kanban.archive(params);
              break;
            default:
              throw new Error(`Unknown tool: ${toolName}`);
          }

          return {
            id: request.id,
            result: {
              content: [{
                type: 'text',
                text: result.board || result.message || JSON.stringify(result)
              }]
            }
          };

        default:
          throw new Error(`Unknown method: ${request.method}`);
      }
    } catch (error) {
      return {
        id: request.id,
        error: {
          code: -32603,
          message: error.message
        }
      };
    }
  }

  async start() {
    // Standard MCP server using stdio
    process.stdin.setEncoding('utf8');
    process.stdout.setEncoding('utf8');
    
    // Send server info immediately
    console.error('MCP Kanban Server starting...');
    
    let buffer = '';
    process.stdin.on('data', async (chunk) => {
      buffer += chunk;
      let lines = buffer.split('\n');
      buffer = lines.pop(); // Keep incomplete line in buffer
      
      for (const line of lines) {
        if (line.trim()) {
          try {
            const request = JSON.parse(line);
            console.error('Received request:', request.method);
            const response = await this.handleRequest(request);
            const responseStr = JSON.stringify(response);
            process.stdout.write(responseStr + '\n');
            console.error('Sent response for:', request.method);
          } catch (error) {
            console.error('Parse error:', error);
            if (line.trim().startsWith('{')) {
              // Try to extract ID for error response
              try {
                const partialReq = JSON.parse(line);
                const errorResponse = {
                  id: partialReq.id || null,
                  error: {
                    code: -32700,
                    message: 'Parse error'
                  }
                };
                process.stdout.write(JSON.stringify(errorResponse) + '\n');
              } catch (e) {
                // Can't parse at all, ignore
              }
            }
          }
        }
      }
    });

    process.stdin.on('end', () => {
      console.error('stdin ended');
      process.exit(0);
    });

    // Handle graceful shutdown
    process.on('SIGINT', () => {
      console.error('SIGINT received');
      process.exit(0);
    });

    process.on('SIGTERM', () => {
      console.error('SIGTERM received');
      process.exit(0);
    });

    // Keep process alive
    process.stdin.resume();
  }
}

// Start server if run directly
if (import.meta.url === `file://${process.argv[1]}`) {
  const server = new MCPKanbanServer();
  await server.start();
}

export { MCPKanbanServer };
