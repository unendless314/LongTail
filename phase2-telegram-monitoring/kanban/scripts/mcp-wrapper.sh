#!/bin/bash

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
KANBAN_DIR="$(dirname "$SCRIPT_DIR")"

# Change to kanban directory and run MCP server
cd "$KANBAN_DIR"
exec node scripts/mcp-server.mjs