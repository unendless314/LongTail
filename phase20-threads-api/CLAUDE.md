# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **Threads API Sample App** - a Node.js Express application that demonstrates integration with Meta's Threads Publishing API. The app provides OAuth authentication, content publishing, thread management, and insights features.

## Development Commands

```bash
# Install dependencies
npm install

# Start the development server
npm start

# Format code
npm run format:write
npm run format:check
```

## Local Development Setup

This app requires HTTPS and custom domain mapping for OAuth to work:

1. **Environment Setup**: Copy `.env.template` to `.env` and configure:
   - `APP_ID` and `API_SECRET` from Meta Threads App dashboard
   - `HOST` domain (default: threads-sample.meta)
   - `REDIRECT_URI` matching app dashboard configuration

2. **Domain Mapping**: Add to `/etc/hosts`:
   ```
   127.0.0.1   threads-sample.meta
   ```

3. **SSL Certificate**: Create using mkcert:
   ```bash
   mkcert threads-sample.meta
   ```

4. **Access**: Navigate to `https://threads-sample.meta:8000`

## Architecture

### Core Structure
- **`src/index.js`**: Main Express server with all routes and API integration
- **`views/`**: Pug templates for web interface
- **`public/`**: Static assets and client-side JavaScript
- **Authentication**: OAuth 2.0 flow with session management
- **API Integration**: Direct axios calls to Threads Graph API

### Key Features
- OAuth authentication with comprehensive scopes
- Thread publishing (text, images, carousels, polls)
- Thread insights and analytics
- Reply management and hiding
- Mention monitoring
- User profile management

### API Scopes
The app requests extensive Threads API permissions:
- `threads_basic`: Basic profile access
- `threads_content_publish`: Publishing threads
- `threads_manage_insights`: Analytics access
- `threads_manage_replies`: Reply management
- `threads_read_replies`: Reply reading
- `threads_keyword_search`: Search functionality
- `threads_manage_mentions`: Mention management
- `threads_delete`: Thread deletion
- `threads_location_tagging`: Location features
- `threads_profile_discovery`: Profile discovery

## Code Conventions

- **Formatting**: Prettier with single quotes, 4-space tabs
- **Constants**: Uppercase with `FIELD__` prefix for API field names
- **Session Management**: Express sessions with configurable secrets
- **Error Handling**: Try-catch blocks with user-friendly error pages
- **File Uploads**: Multer middleware for media handling

## Project Documentation

- **`docs/`** - Complete project documentation and design discussions
  - `討論紀錄-自動排程系統設計.md` - Full requirements analysis and technical architecture
  - `README.md` - Documentation index and navigation
- **`references/`** - Meta's official Threads API sample code (reference only)
  - Contains original OAuth implementation and API calling patterns
  - Used as reference for our custom scheduler implementation

## Development Notes

- The official sample is designed as a comprehensive demo showcasing all Threads API capabilities
- OAuth flow requires HTTPS - localhost URLs are not supported by Threads API
- Session persistence allows bypassing auth during development via `INITIAL_ACCESS_TOKEN`/`INITIAL_USER_ID`
- Graph API version can be configured via `GRAPH_API_VERSION` environment variable

## Our Implementation

This project develops a **CLI-based automated scheduling system** that differs significantly from the official web-based sample:

- **Architecture**: Mixed approach - web auth (one-time) + CLI scheduler (automated)
- **Content Management**: CSV/JSON files instead of web forms
- **Execution**: Automated timing-based publishing vs. manual user-triggered posts
- **Use Case**: Content marketing automation vs. real-time social interaction

See `docs/討論紀錄-自動排程系統設計.md` for complete technical discussion and requirements analysis.