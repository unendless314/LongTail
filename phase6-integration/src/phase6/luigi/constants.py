"""
Constants for Luigi workflow system.

Centralizes step names, regex patterns, and filename templates to avoid 
magic strings and duplication across path_resolver.py, tasks.py, and validation.py.
"""

# Step names
STEP1 = "step1"
STEP2 = "step2" 
STEP3 = "step3"
PIPELINE = "pipeline"

# Regex components
TIMESTAMP_RE = r"\d{8}T\d{6}Z"  # YYYYMMDDTHHMMSSZ format from compact_ts()
PARAMHASH6_RE = r"[a-f0-9]{6}"  # 6-character hex parameter hash
SEMVER_RE = r"\d+\.\d+\.\d+"    # Strict semantic version X.Y.Z

# File type identifiers for validation
FILE_TYPE_STEP1 = "step1"
FILE_TYPE_STEP2_JSONL = "step2_jsonl"
FILE_TYPE_STEP2_META = "step2_meta"
FILE_TYPE_STEP3 = "step3"
FILE_TYPE_DONE = "done"

# Filename patterns for glob matching
STEP1_GLOB_PATTERN = f"step1_*_{PARAMHASH6_RE}_v*.json"
STEP2_JSONL_GLOB_PATTERN = f"step2_*_{PARAMHASH6_RE}_v*.jsonl"
STEP2_META_GLOB_PATTERN = f"step2_*_{PARAMHASH6_RE}_v*.meta.json"
STEP3_GLOB_PATTERN = f"projects_*_{PARAMHASH6_RE}_v*.json"

# Regex patterns for filename parsing (with capture groups)
STEP1_FILENAME_RE = rf"step1_({TIMESTAMP_RE})_({PARAMHASH6_RE})_v({SEMVER_RE})\.json"
STEP2_JSONL_FILENAME_RE = rf"step2_({TIMESTAMP_RE})_({PARAMHASH6_RE})_v({SEMVER_RE})\.jsonl"
STEP2_META_FILENAME_RE = rf"step2_({TIMESTAMP_RE})_({PARAMHASH6_RE})_v({SEMVER_RE})\.meta\.json"
STEP3_FILENAME_RE = rf"projects_({TIMESTAMP_RE})_({PARAMHASH6_RE})_v({SEMVER_RE})\.json"

# Filename templates for generation
STEP1_FILENAME_TEMPLATE = "step1_{timestamp}_{paramhash6}_v{schema_version}.json"
STEP2_JSONL_FILENAME_TEMPLATE = "step2_{timestamp}_{paramhash6}_v{schema_version}.jsonl"
STEP2_META_FILENAME_TEMPLATE = "step2_{timestamp}_{paramhash6}_v{schema_version}.meta.json"
STEP3_FILENAME_TEMPLATE = "projects_{timestamp}_{paramhash6}_v{schema_version}.json"
DONE_MARKER_FILENAME_TEMPLATE = "{step}_{paramhash6}_v{schema_version}.done"

# Pattern mapping for file type detection
PATTERN_TO_REGEX_MAP = {
    STEP1_GLOB_PATTERN: (STEP1_FILENAME_RE, FILE_TYPE_STEP1),
    STEP2_JSONL_GLOB_PATTERN: (STEP2_JSONL_FILENAME_RE, FILE_TYPE_STEP2_JSONL),
    STEP2_META_GLOB_PATTERN: (STEP2_META_FILENAME_RE, FILE_TYPE_STEP2_META),
    STEP3_GLOB_PATTERN: (STEP3_FILENAME_RE, FILE_TYPE_STEP3),
}

def get_pattern_by_step(step: str, paramhash6: str, schema_version: str) -> str:
    """Get glob pattern for a specific step with parameters."""
    if step == STEP1:
        return f"step1_*_{paramhash6}_v{schema_version}.json"
    elif step == STEP2:
        return f"step2_*_{paramhash6}_v{schema_version}.jsonl"  # Primary JSONL pattern
    elif step == STEP3:
        return f"projects_*_{paramhash6}_v{schema_version}.json"
    else:
        raise ValueError(f"Unknown step: {step}")

def get_step2_meta_glob_pattern(paramhash6: str, schema_version: str) -> str:
    """Get Step2 meta.json glob pattern."""
    return f"step2_*_{paramhash6}_v{schema_version}.meta.json"