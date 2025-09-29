# Repository Guidelines

## Project Structure & Module Organization
- Root docs: `docs/` (plans, decisions) and `legacy/` (deprecated phases). Shared assets in `shared/`; datasets in `data/`.
- **Active phases (Phase 16-21)**: Core content pipeline and social automation completed
  - `phase16-url-collection/` - URL collection and storage system
  - `phase17-llm-screening/` - LLM content filtering and screening
  - `phase18-social-automation/` - Gemini API with web search automation
  - `phase19-twitter-scheduler/` - Twitter automated posting API
  - `phase20-threads-api/` - Meta Threads OAuth authentication system
  - `phase21-threads-scheduler/` - Threads automated posting with CSV/JSON support
- **Legacy phases**: `phase1-rss-monitoring/` through `phase15-chatgpt-extraction/` (functionality superseded)
- **Architecture**: Each phase self‑contained; avoid cross‑phase imports. Iterative experimentation approach.

## Build, Test, and Development Commands

### Active Phases (16-21)

**Python phases (16-19)**:
- `cd phase{16|17|18|19}-{module-name}`
- `pip install -r requirements.txt` — install Python dependencies
- `python main.py` or `python3 main.py` — run main pipeline
- `python -m pytest` — run test suite

**Node.js phases (20-21)**:
- `cd phase{20|21}-{module-name}`
- `npm install` — install Node.js dependencies
- `npm start` — run application
- `npm run dev` — development mode with auto-restart
- `npm test` — run test suite

### Phase-Specific Examples
- **Phase 16**: `python scripts/opml_to_yaml.py --input raw-base/RAW.opml --outdir .`
- **Phase 17**: `python main.py` for LLM content screening
- **Phase 18**: `python main.py --config config/settings.yaml` for social automation
- **Phase 19**: `python3 main.py` for Twitter posting
- **Phase 20**: `npm start` for Threads API authentication
- **Phase 21**: `npm start` for Threads posting from `posts/csv/` or `posts/json/`

### Legacy Commands
- Optional: `npm --prefix kanban run board:list` — task board helpers if available

## Coding Style & Naming Conventions

### Python phases (16-19)
- Python PEP 8; 4‑space indent. `snake_case` for files/functions; `PascalCase` for classes.
- Async/await patterns for I/O operations. Use `asyncio` and `aiohttp` for concurrent processing.
- Environment variables via `.env` files. Use `python-dotenv` for loading.
- Logging default: `INFO`. For troubleshooting: `LOG_LEVEL=DEBUG python main.py`

### Node.js phases (20-21)
- Modern ES6+ syntax with async/await patterns.
- `camelCase` for variables/functions; `PascalCase` for classes/constructors.
- Environment variables via `.env` files with validation.
- Winston-based structured logging with JSON output for production.

## Testing Guidelines

### Python phases (16-19)
- Use pytest framework; tests in `tests/` directory or alongside code
- Mock external APIs and HTTP requests for consistent testing
- Run: `python -m pytest` for full suite, `python -m pytest tests/test_module.py` for specific tests
- Include integration tests with sample data fixtures

### Node.js phases (20-21)
- Use Jest framework with comprehensive mocking
- Test structure: `tests/*.test.js` with embedded mock data
- Run: `npm test` for full suite, `npm run test:watch` for development
- Cover API client logic, file parsing, and posting workflows

## Development Strategy & Git Guidelines

### Iterative Experimentation Approach
- **Phase lifecycle**: MVP → Test boundaries → Learn lessons → New phase iteration
- **Technology debt isolation**: Avoid extending existing phases; prefer new phases for clean architecture
- **Phase states**: ✅ Complete | 🚧 Development | 📋 Ready | ⏸️ Paused | 🔄 Superseded

### Git Collaboration Model
- **Root directory Claude**: Handles all git operations (add, commit, push) from repo root
- **Subdirectory agents**: Focus solely on code development; notify "ready to commit" when complete
- **Workflow**: Development complete → Notify root → Unified review & commit
- **Commit format**: Conventional Commits (e.g., `feat(phase21): add Threads scheduler`)
- **Branch strategy**: Work on master; individual phases are self-contained experiments

## Security & Configuration Tips

### Environment Management
- **Active phases**: Copy `.env.example` to `.env` in each phase directory
- **Python phases**: `GEMINI_API_KEY`, `OPENAI_API_KEY`, `LOG_LEVEL` via python-dotenv
- **Node.js phases**: `THREADS_ACCESS_TOKEN`, `NODE_ENV`, Winston logging config
- **Never commit**: `.env`, `data/`, `logs/`, `processed/`, `db/` directories

### API Security
- Store API keys in environment variables only; never hardcode in source
- Use token validation and expiration checking (especially Phase 20-21)
- Implement retry logic with exponential backoff for API failures
- Log API usage and costs for monitoring

