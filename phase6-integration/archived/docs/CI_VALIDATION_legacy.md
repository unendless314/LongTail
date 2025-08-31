# CI Validation for Phase 6 Artifacts

Purpose: prevent interface drift and ensure all inter-step artifacts remain valid and reproducible.

## Validation Pipeline

### 1. Golden File Validation
**Purpose**: Ensure reference examples remain schema-compliant.

**Location**: `data/output/examples/*`
- `step1.json`         - Step 1 title filter output (object)
- `step2.jsonl`        - Step 2 content crawl records (JSONL, one record per line)
- `step2.meta.json`    - Step 2 sidecar metadata (object with `metadata` only)
- `step3.json`         - Step 3 project analysis output (object)

**Commands**:
```bash
# Validate step1 / step3 objects directly
jsonschema -i data/output/examples/step1.json docs/api/STEP1_TITLE_FILTER.schema.json
jsonschema -i data/output/examples/step3.json docs/api/STEP3_PROJECTS.schema.json

# Validate step2 JSONL per-line records against crawled_articles.items schema (Python snippet suggested)
python - << 'PY'
import json, pathlib
from jsonschema import validate

BASE = pathlib.Path('.').resolve()
schema = json.loads((BASE/ 'docs/api/STEP2_CONTENT_CRAWL.schema.json').read_text())
item_schema = schema['properties']['crawled_articles']['items']

with open(BASE/'data/output/examples/step2.jsonl', 'r', encoding='utf-8') as f:
    for i, line in enumerate(f, 1):
        if not line.strip():
            continue
        record = json.loads(line)
        validate(instance=record, schema=item_schema)
print('step2.jsonl records: OK')
PY

# Validate step2 sidecar metadata has required fields (lightweight check)
python - << 'PY'
import json, pathlib
BASE = pathlib.Path('.')
meta = json.loads((BASE/'data/output/examples/step2.meta.json').read_text())
required = {'schema_version','producer','generated_at','run_id','input_file','params'}
missing = required - set(meta.get('metadata', {}).keys())
assert not missing, f"Missing metadata fields: {missing}"
print('step2.meta.json: OK')
PY
```

### 2. End-to-End Validation
**Purpose**: Verify complete pipeline produces schema-compliant artifacts.

**Command**:
```bash
python run.py --input data/input/examples/sample_articles.csv --dry-run --format json
```

**Validation**:
```bash
# Step 1 / 3 direct validation
find data/output/ -name "*_step1.json" -exec jsonschema -i {} docs/api/STEP1_TITLE_FILTER.schema.json \;
find data/output/ -name "*_projects.json" -exec jsonschema -i {} docs/api/STEP3_PROJECTS.schema.json \;

# Step 2: validate records per-line and sidecar metadata (use the Python snippets above)
```

### 3. Code Quality Checks
```bash
black .         # Python formatting
flake8 .        # Linting (docs unaffected but recommended)
mypy src/       # Type checking if type hints present
```

## Schema Strictness Policy

**Default**: `additionalProperties: false` - Strict validation, no unexpected fields allowed.

**Extensions**:
- **Structured extensions**: Use dedicated objects like `analysis{}` or `params{}` for extensible data
- **Schema-specified flexibility**: Mark specific objects as extensible in schema (e.g., `analysis: {additionalProperties: true}`)
- **No top-level drift**: Never add fields to root level without schema updates

**Example - Extensible vs Non-Extensible**:
```json
// ✅ Allowed - extensions in designated objects
{
  "id": "proj_001",
  "name": "DefiProtocol", 
  "analysis": {
    "custom_metric": "high",           // OK: analysis allows extensions
    "proprietary_score": 8.5
  }
}

// ❌ Rejected - top-level extension
{
  "id": "proj_001", 
  "name": "DefiProtocol",
  "custom_field": "value"              // FAIL: top-level additionalProperties: false
}
```

## Example (pytest)
```python
import json, pathlib
from jsonschema import validate

BASE = pathlib.Path(__file__).parents[1]
SCHEMAS = BASE/"docs"/"api"

schemas = {
    "step1": json.loads((SCHEMAS/"STEP1_TITLE_FILTER.schema.json").read_text()),
    "step2": json.loads((SCHEMAS/"STEP2_CONTENT_CRAWL.schema.json").read_text()),
    "step3": json.loads((SCHEMAS/"STEP3_PROJECTS.schema.json").read_text()),
}

def test_step1_example_valid():
    sample = json.loads((BASE/"data"/"output"/"examples"/"step1.json").read_text())
    validate(instance=sample, schema=schemas["step1"])  # no exception → pass
```

## CI Integration

### GitHub Actions / CI Runner Setup
```yaml
# .github/workflows/validate.yml
name: Phase 6 Validation
on: [push, pull_request]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v3
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: |
          pip install jsonschema
          pip install -r requirements.txt
      - name: Validate golden examples
        run: |
          jsonschema -i data/output/examples/step1.json docs/api/STEP1_TITLE_FILTER.schema.json
          jsonschema -i data/output/examples/step2.jsonl docs/api/STEP2_CONTENT_CRAWL.schema.json
          jsonschema -i data/output/examples/step3.json docs/api/STEP3_PROJECTS.schema.json
      - name: E2E validation test
        run: |
          python run.py --input data/input/examples/sample_articles.csv --dry-run --format json
          # Validate outputs (commands from section 2 above)
```

### Local Development
```bash
# Quick validation during development
make validate-schemas   # Validate golden examples
make test-e2e          # Run E2E dry-run test
make lint              # Code quality checks
```
