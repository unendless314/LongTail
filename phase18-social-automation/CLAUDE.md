# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Phase 18 is a **production-ready** social media automation system that transforms high-quality cryptocurrency articles into optimized content for Twitter, LinkedIn, and Instagram. The system uses dual LLM APIs (Gemini and ChatGPT) with web search capabilities to create platform-specific social media posts.

**Status**: ✅ MVP Complete - Phase 4 finished, all core functionality implemented and tested.

## Architecture

### Core Components

- **ConfigManager**: Unified configuration management from YAML files
- **PlatformRouter**: Routes articles to appropriate platform processors
- **APIManager**: Manages dual API calls (Gemini + ChatGPT) with unified response format
- **UniversalPlatformMaster**: Dynamic platform processor that loads configuration-driven prompts
- **OutputManager**: Handles file output with API provider separation

### Platform Masters

Each platform has specialized content generation:
- **TwitterMaster**: 280-character Twitter threads with hashtag strategy
- **LinkedInMaster**: 600-1200 word professional articles with business insights
- **IGMaster**: Multi-slide carousel content (2-10 cards) with visual elements

### Dual API Architecture

The system supports both Gemini and ChatGPT APIs simultaneously:
- Parallel processing for A/B testing comparisons
- Individual enable/disable toggles in configuration
- Separate output directories: `data/output/gemini/` and `data/output/chatgpt/`
- Unified token usage tracking and error handling

## Configuration

### Main Config: `config/settings.yaml`

```yaml
apis:
  gemini:
    enabled: true
    model: "gemini-2.5-flash"
  chatgpt:
    enabled: true
    model: "gpt-5-mini"
    web_search_enabled: true

platforms:
  Twitter:
    system_prompt_file: "prompts/twitter_master.txt"
    enabled: true
  LinkedIn:
    system_prompt_file: "prompts/linkedin_master.txt"
    enabled: true
  IG:
    system_prompt_file: "prompts/ig_master.txt"
    enabled: true

input:
  folder_path: "data/input"

output:
  base_path: "data/output"
  file_format: "{article_id}_{platform}.md"
```

### Environment Variables

Required API keys (never commit these):
```bash
GEMINI_API_KEY=your_gemini_api_key
OPENAI_API_KEY=your_openai_api_key
```

## Development Commands

### Setup
```bash
pip install -r requirements.txt
```

### Main Execution
```bash
# Process all files in configured input folder
python main.py

# Use custom config
python main.py --config config/dev.yaml

# Debug mode with verbose logging
python main.py --log-level DEBUG
```

### Testing
```bash
# Run unit tests
pytest tests/

# Test specific module
pytest tests/test_platform_masters.py
```

## Data Flow

1. **Input**: Markdown files from `data/input/` (format: `{id}_title.md`)
2. **Processing**: Parallel API calls to enabled providers for each enabled platform
3. **Output**: Structured markdown files in provider-specific directories

### Output Structure
```
data/output/
├── gemini/
│   ├── 2370_Twitter.md
│   ├── 2370_LinkedIn.md
│   └── 2370_IG.md
└── chatgpt/
    ├── 2370_Twitter.md
    ├── 2370_LinkedIn.md
    └── 2370_IG.md
```

## Adding New Platforms

No code changes required - purely configuration-driven:

1. Add platform config to `config/settings.yaml`:
```yaml
platforms:
  YT:
    system_prompt_file: "prompts/youtube_master.txt"
    enabled: true
```

2. Create prompt file at `prompts/youtube_master.txt`

The system will automatically:
- Route articles to the new platform
- Generate output files with correct naming
- Include the platform in parallel processing

## Error Handling

- **Retry Logic**: Exponential backoff for API failures
- **Graceful Degradation**: Continue processing other platforms if one fails (returns empty list instead of throwing exceptions)
- **Comprehensive Logging**: Structured logs with token usage tracking
- **Configuration Validation**: Startup checks for required settings
- **Batch Processing Resilience**: Individual article failures don't interrupt batch processing

## Token Usage Tracking

Both APIs provide detailed token metrics with unified tracking and reporting.

## Development Patterns

### Configuration-First Design
All platform and API behavior is controlled through YAML configuration rather than code changes.

### Parallel Processing
The system maximizes efficiency by processing all platform/API combinations concurrently using asyncio.

### Unified Response Format
Both APIs return standardized `APIResponse` objects with consistent error handling and token reporting.

### Modular Prompt System
Platform-specific behavior is entirely defined in external prompt files, enabling rapid iteration without code deployment.


## Production Usage

The system is production-ready and has been validated with real API keys and articles:

```bash
# Production batch processing
python main.py --config config/settings.yaml

# Monitor processing with detailed logs
python main.py --config config/settings.yaml --log-level INFO

# Cost-optimized single platform testing
python main.py --config config/dev.yaml
```

### System Validation
- Production-tested with real APIs and cryptocurrency articles
- Batch processing verified with 100% success rate
- All Code Review issues resolved