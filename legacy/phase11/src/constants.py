"""
Phase 11 Constants and Configuration
Centralized configuration values for improved maintainability and testing.
"""

# =============================================================================
# Content Filtering Configuration
# =============================================================================

# Default content quality thresholds
DEFAULT_WORD_COUNT_THRESHOLD = 50
DEFAULT_MIN_CONTENT_LENGTH = 50  # Characters

# Default excluded tags for content cleaning
DEFAULT_EXCLUDED_TAGS = ['script', 'style', 'nav', 'header', 'footer']

# Raw mode excluded tags (minimal filtering)
RAW_EXCLUDED_TAGS = ['script', 'style', 'nav', 'header', 'footer']

# Extended excluded tags for aggressive filtering
EXTENDED_EXCLUDED_TAGS = ['script', 'style', 'nav', 'header', 'footer', 'aside', 'form']

# =============================================================================
# Crawl4AI Configuration Defaults
# =============================================================================

# Page loading and timeout settings
DEFAULT_PAGE_TIMEOUT_MS = 10000  # 10 seconds
DEFAULT_DELAY_BEFORE_RETURN_HTML = 2.0  # seconds
MAX_DELAY_BEFORE_RETURN_HTML = 3.0  # Maximum delay cap

# Performance and resource settings
DEFAULT_PROCESS_IFRAMES = False
DEFAULT_REMOVE_OVERLAY_ELEMENTS = True
DEFAULT_SCAN_FULL_PAGE = False

# JavaScript and rendering settings
DEFAULT_JS_ENABLED = False
DEFAULT_SCROLL_DELAY = 0.2
DEFAULT_SCROLL_AMOUNT = 0.3  # 30% of page

# =============================================================================
# Profile and Variant Defaults
# =============================================================================

# Default profile and variant names
DEFAULT_PROFILE = "generic"
DEFAULT_VARIANT = "v1"
FALLBACK_PROFILE = "raw"

# Profile matching patterns
WILDCARD_MATCH = "*"

# =============================================================================
# File and Directory Configuration
# =============================================================================

# Directory structure
PROFILES_DIR = "phase11-profiles"
SITE_PROFILES_SUBDIR = "site-profiles"
VARIANTS_SUBDIR = "variants"
RESULTS_DIR = "phase11-data/results/markdown"

# File extensions and patterns
YAML_EXTENSION = "*.yaml"
MARKDOWN_EXTENSION = ".md"

# =============================================================================
# Database Configuration
# =============================================================================

# SQLite configuration
DB_PATH_ENV_VAR = "DB_PATH"
DEFAULT_DB_PATH = "../phase8-smart-screening/data/index.db"

# Query defaults
DEFAULT_SAMPLE_SIZE = 10
DEFAULT_RESULT_FILTER = "relevant"

# =============================================================================
# Content Quality Assessment
# =============================================================================

# Content feature weights for quality scoring
DEFAULT_QUALITY_WEIGHTS = {
    "length": 0.3,
    "paragraphs": 0.3,
    "link_density": 0.2,
    "structure": 0.2
}

# Content feature normalization targets
LENGTH_NORMALIZATION_TARGET = 2000  # characters
PARAGRAPHS_NORMALIZATION_TARGET = 10  # paragraphs

# Link density thresholds
LOW_LINK_DENSITY_THRESHOLD = 0.1
HIGH_LINK_DENSITY_THRESHOLD = 0.5

# =============================================================================
# Logging and Output Configuration
# =============================================================================

# Log levels and formats
DEFAULT_LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# Terminal output configuration
TERMINAL_SUMMARY_MAX_FILES = 10
FILENAME_MAX_LENGTH = 150
TITLE_MAX_LENGTH = 100

# Progress indicators
PROGRESS_INDICATORS = {
    "success": "✓",
    "error": "✗",
    "processing": "🔍",
    "saving": "💾"
}

# =============================================================================
# Strategy Path Names (for logging and debugging)
# =============================================================================

STRATEGY_PATHS = {
    "content_filtering": "content_filtering",
    "css_targeting": "css_targeting",
    "element_exclusion": "element_exclusion",
    "raw_extraction": "raw_extraction",
    "js_rendering": "js_rendering",
    "markdown_conversion": "markdown_conversion",
    "basic_crawl": "basic_crawl"
}

# =============================================================================
# Validation and Error Handling
# =============================================================================

# Validation thresholds
MIN_URL_LENGTH = 10
MAX_FILENAME_LENGTH = 200
MIN_PROFILE_NAME_LENGTH = 1
MAX_PROFILE_NAME_LENGTH = 50

# Error message templates
ERROR_MESSAGES = {
    "db_not_found": "Database not found at path: {path}",
    "profile_not_found": "Profile '{name}' not found",
    "variant_not_found": "Variant '{name}' not found",
    "invalid_url": "Invalid URL format: {url}",
    "crawl_timeout": "Crawl operation timed out after {timeout}ms",
    "content_too_short": "Content too short (length: {length})"
}

# =============================================================================
# Testing Configuration
# =============================================================================

# Test data configuration
TEST_SAMPLE_SIZE = 2
TEST_TIMEOUT_MS = 5000
TEST_MIN_CONTENT_DIFFERENCE_RATIO = 0.1  # 10% difference expected between profiles

# Mock data for testing
TEST_URL = "https://example.com/test-article"
TEST_DOMAIN = "example.com"
TEST_CONTENT_LENGTH = 1000
