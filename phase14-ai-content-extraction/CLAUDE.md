# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Phase 14 is an AI-native content extraction system that leverages Gemini 2.5 Flash's web browsing capabilities to extract and clean web content. It replaces complex web crawling with AI-powered content processing, focusing on quality over technical complexity.

**Core Philosophy**: Delegate complex webpage parsing and content cleaning entirely to AI, focusing on result processing and quality monitoring.

## Architecture

This is a minimalist 6-module system designed for rapid iteration:

- `src/config_manager.py` - YAML configuration loading and management
- `src/url_loader.py` - SQLite querying and URLRecord data structure
- `src/gemini_client.py` - Gemini API calls and ContentResult data structure
- `src/content_processor.py` - Main processing logic
- `src/error_logger.py` - Monthly error logging
- `src/utils.py` - File naming utilities
- `main.py` - CLI entry point

## Development Commands

### Environment Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Setup environment variables
cp .env.example .env
# Edit .env with your GEMINI_API_KEY and other settings
```

### Running the System
```bash
# Basic usage with default config
python3 main.py

# Custom configuration file
python3 main.py --config config/custom_settings.yaml

# Override specific parameters
python3 main.py --limit 50 --result relevant,uncertain

# Test single URL (if implemented)
python3 main.py --url "https://example.com/article"

# Enable verbose logging
python3 main.py --log-level DEBUG

# Enable file logging
python3 main.py --enable-file-logging
```

### Testing
```bash
# Run with a small test batch
python3 main.py --limit 5 --result relevant

# Check error logs
tail -f data/output/logs/$(date +%Y-%m)-errors.log
```

## Configuration System

The system uses a layered configuration approach:

1. **Environment Variables** (`.env`) - Sensitive data like API keys
2. **YAML Config** (`config/settings.yaml`) - Business logic settings
3. **CLI Arguments** - Runtime overrides

## Logging System

Phase 14 uses a unified logging initialization approach for consistency and maintainability:

### Logging Setup (Required)
All main programs must initialize logging **before** using any other modules:

```python
from config_manager import ConfigManager
from logging_utils import setup_phase14_logging, get_logger

# 1. Load configuration first
config_manager = ConfigManager("config/settings.yaml")

# 2. Initialize logging system (CRITICAL STEP)
setup_phase14_logging(
    config_manager=config_manager,
    enable_file_logging=True,     # Optional file logging
    console_level='INFO'          # Console log level override
)

# 3. Now modules can safely use loggers
logger = get_logger(__name__)
logger.info("Application starting...")
```

### Logging Configuration
Configure logging behavior in `config/settings.yaml`:

```yaml
logging:
  level: INFO                    # Global log level
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  module_levels:                 # Per-module log levels
    gemini_client: DEBUG
    url_loader: INFO
```

### Important Notes
- **Order matters**: Initialize logging before importing/using other Phase 14 modules
- **Centralized**: All modules use `logging.getLogger()` - no direct handler setup
- **Flexible**: Supports both console and file logging with different levels

### Key Configuration Files

- `.env` - API keys, database paths (not in version control)
- `config/settings.yaml` - Query filters, processing settings, output configuration
- `config/default_prompt.txt` - Default AI prompt template
- `config/custom_prompt.txt` - Custom prompt templates (optional)

## Data Flow

```
Phase 8 SQLite → URL Loading → Gemini API → YAML+Markdown Output
```

1. **Input**: Loads URLs from Phase 8 database (`../phase8-smart-screening/data/index.db`)
2. **Processing**: Sequential Gemini API calls with intelligent retry logic
3. **Output**: Structured markdown files with YAML frontmatter in `data/output/markdown/`
4. **Logging**: Monthly error logs in `data/output/logs/`

## Key Data Structures

### URLRecord (Input from Phase 8)
```python
@dataclass
class URLRecord:
    id: int                         # Database ID
    url: str                        # Target URL
    title: str                      # Original title
    published: Optional[datetime]   # Publication date
    result: str                     # relevant/irrelevant/uncertain/error
    confidence: str                 # high/medium/low/unknown
```

### ContentResult (Processing Output)
```python
@dataclass
class ContentResult:
    url_id: int                     # Corresponding URLRecord ID
    success: bool                   # Processing success
    content: str                    # YAML frontmatter + Markdown content
    error_message: Optional[str]    # Error details if failed
```

## Output Format

The system generates structured markdown files with customizable YAML frontmatter:

```yaml
---
summary: "One-sentence summary"
keywords: ["keyword1", "keyword2", "keyword3"]
related_topics: ["topic1", "topic2"]
---

# Article Title

Cleaned article content in Markdown format...
```

**Important**: The YAML structure is completely customizable by modifying the prompt template in `config/prompts/`. The system only validates YAML format correctness, not content structure.

## Error Handling and Retry Logic

### Retry-Worthy Errors (up to 3 attempts)
- API rate limits
- Network timeouts
- Server errors (5xx)

### No-Retry Errors (logged but not retried)
- Content quality issues
- Invalid response format
- Inaccessible URLs
- Unsupported file types (audio, video, etc.)
- Authentication failures

## File Organization

```
data/output/
├── markdown/                    # Cleaned content
│   ├── 001_Bitcoin_breaks_100K.md
│   └── 002_DeFi_protocol_news.md
└── logs/                       # Monthly error logs
    ├── 2025-01-errors.log
    └── 2025-02-errors.log
```

**Naming Convention**: `{url_id}_{sanitized_title}.md`

## Dependencies and Integration

### Required Dependencies
- `google-generativeai` - Gemini API client
- `python-dotenv` - Environment variable management
- `python-frontmatter` - YAML frontmatter parsing
- `PyYAML` - Configuration file parsing

### Phase Dependencies
- **Phase 8 Database**: Primary data source at `../phase8-smart-screening/data/index.db`
- **Future Integration**: Phase 13 (content enhancement) will consume Phase 14 outputs

## Performance and Cost Considerations

- **Target Speed**: < 2 minutes per URL (including API calls and retries)
- **Processing**: Sequential processing to avoid API rate limits
- **Success Rate**: Target > 70% URL processing success
- **API Cost Monitoring**: Track API calls and token consumption

## Quality Control

### Format Validation
- YAML frontmatter syntax correctness using `python-frontmatter`
- Minimum content length checks (configurable)
- Basic markdown structure validation

### Quality Indicators (CLI Output)
- Real-time processing progress (X/Y completed)
- Success rate percentage
- Average processing time per URL
- API call statistics

## Common Issues and Troubleshooting

### Database Connection
- Ensure Phase 8 database exists at configured path
- Verify read permissions on database file
- Check database schema compatibility

### API Issues
- Verify GEMINI_API_KEY in `.env` file
- Check API quota and rate limits
- Monitor network connectivity for timeout issues

### Output Issues
- Ensure output directories exist and are writable
- Check disk space for large batch processing
- Verify file naming doesn't conflict with filesystem restrictions

## Development Tips

1. **Start Small**: Test with `--limit 5` before processing large batches
2. **Monitor Logs**: Watch error logs during processing for patterns
3. **Custom Prompts**: Modify `config/prompts/default.txt` to customize output format
4. **Configuration Testing**: Use custom config files to test different settings
5. **Error Recovery**: The system skips existing output files, supporting interruption recovery

## Future Roadmap

- **v1.1**: Processing statistics output, interruption recovery
- **v1.2**: Advanced quality assessment, content analysis
- **v2.0**: ChatGPT integration, multi-AI service comparison