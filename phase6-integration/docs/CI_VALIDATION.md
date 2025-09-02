# CI Validation

本地驗證指令與說明。GitHub Actions YAML 放在工作流目錄。

參考：Phase 1 → Phase 6 的 CSV 欄位對應與時間正規化，請見 `docs/INPUT_CSV.md`。

## 本地驗證

### Step 1, Step 3 和 Registry 驗證

```bash
jsonschema -i data/output/examples/step1.json docs/api/STEP1_TITLE_FILTER.schema.json
jsonschema -i data/output/examples/step3.json docs/api/STEP3_PROJECTS.schema.json

# Projects Registry 驗證（如果存在）
jsonschema -i data/catalog/projects_registry.json docs/api/PROJECTS_REGISTRY.schema.json
```

### Step 2 JSONL 逐行驗證

```python
import json, pathlib, sys, glob, os
from jsonschema import validate

BASE = pathlib.Path('.')
schema = json.loads((BASE/'docs/api/STEP2_CONTENT_CRAWL.schema.json').read_text())
item_schema = schema['properties']['crawled_articles']['items']

# 使用 items 子 schema 驗證 JSONL 記錄
def validate_step2_jsonl(jsonl_path):
    with open(jsonl_path, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
                validate(instance=record, schema=item_schema)
            except Exception as e:
                print(f'ERROR {jsonl_path}:{i} → {e}')
```

### Sidecar 完整性檢查

驗證每個 `.jsonl` 檔案都有對應的 `.meta.json` sidecar 檔案，且包含必要的 metadata 欄位：

```python
required_meta = {'schema_version','producer','generated_at','run_id','input_file','params'}

meta_file = jsonl_file.replace('.jsonl', '.meta.json')
meta = json.loads(pathlib.Path(meta_file).read_text())
missing = required_meta - set(meta.get('metadata', {}).keys())
if missing:
    print(f'ERROR: Missing metadata fields: {missing}')
```

## E2E 本地測試

完整端到端測試（本地開發用）：

```bash
# 執行乾跑
python run.py --input data/input/examples/sample_articles.csv --dry-run --format json

# 驗證產出的檔案
find data/output -name "step1_*.json" -exec jsonschema -i {} docs/api/STEP1_TITLE_FILTER.schema.json \;
find data/output -name "projects_*.json" -exec jsonschema -i {} docs/api/STEP3_PROJECTS.schema.json \;

# 驗證 Step 2 JSONL（使用與 CI 相同的邏輯）
python -c "
import json, pathlib, sys, glob, os
from jsonschema import validate
BASE = pathlib.Path('.')
schema = json.loads((BASE/'docs/api/STEP2_CONTENT_CRAWL.schema.json').read_text())
item_schema = schema['properties']['crawled_articles']['items']
required_meta = {'schema_version','producer','generated_at','run_id','input_file','params'}
for jsonl_file in glob.glob('data/output/**/step2*.jsonl', recursive=True):
    print(f'Validating {jsonl_file}')
    with open(jsonl_file, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f, 1):
            line=line.strip()
            if not line: continue
            validate(json.loads(line), item_schema)
    meta_file = jsonl_file.replace('.jsonl', '.meta.json')
    if not os.path.exists(meta_file):
        print(f'Missing sidecar: {meta_file}'); sys.exit(1)
    meta = json.loads(pathlib.Path(meta_file).read_text())
    missing = required_meta - set(meta.get('metadata', {}).keys())
    if missing:
        print(f'Missing metadata fields in {meta_file}: {missing}'); sys.exit(1)
print('E2E Step 2 validation OK')
"
```

### 其他（建議）- Step 1 白名單鍵檢查

確保 `relevant_articles.items` 未混入來源側提示欄位（例如 `keywords_matched/detected_at/phase1_confidence`）。

```python
import json, glob, pathlib, sys
ALLOWED = {"id","title","url","publish_time","source","relevance_score","urgency","confidence","project_name"}
for p in glob.glob('data/output/**/step1_*.json', recursive=True):
    doc = json.loads(pathlib.Path(p).read_text())
    for i, item in enumerate(doc.get('relevant_articles', []), 1):
        extra = set(item.keys()) - ALLOWED
        if extra:
            print(f'Extra keys in {p} item#{i}: {sorted(extra)}')
            sys.exit(1)
print('Step 1 whitelist check passed')
```

### 輸入時間正規化（重要）
- Phase 1 → Phase 6 的輸入為 CSV；來源時間欄位可能缺少時區。
- 在寫出 Step 1/2/3 任何產出前，請將時間正規化為 ISO 8601 並補上時區：
  - 若來源含時區：保留該時區。
  - 若來源無時區：以 `.env` 中 `INPUT_TZ_FALLBACK`（預設 `+00:00`）補上時區。
  - 解析失敗：跳過該筆並記錄警告（行號＋原字串）。

Python 參考片段（除錯用）：
```python
from datetime import datetime, timezone, timedelta
import os

def normalize_ts(s: str) -> str:
    tz_fb = os.getenv('INPUT_TZ_FALLBACK', '+00:00')
    # 嘗試 ISO 8601 / RFC 格式；最後回退常見的 'YYYY-MM-DD HH:MM[:SS]'
    for fmt in ('%Y-%m-%dT%H:%M:%S%z','%Y-%m-%dT%H:%M:%S','%a, %d %b %Y %H:%M:%S %Z','%Y-%m-%d %H:%M:%S','%Y-%m-%d %H:%M'):
        try:
            dt = datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                # 補上預設時區
                sign = 1 if tz_fb.startswith('+') else -1
                hh, mm = map(int, tz_fb[1:].split(':'))
                offset = sign * (hh*60 + mm)
                tz = timezone.utc if offset == 0 else timezone(timedelta(minutes=offset))
                dt = dt.replace(tzinfo=tz)
            return dt.isoformat().replace('+00:00','Z')
        except Exception:
            pass
    raise ValueError(f'Cannot parse timestamp: {s!r}')
```

## 統一驗證工具

推薦使用統一的驗證工具進行所有格式檢查：

```bash
# 驗證目錄中的所有文件
python tools/validate_jsonl.py --input-dir data/output --strict

# 驗證特定文件類型  
python tools/validate_jsonl.py --input "projects_*.json" --strict

# 驗證 registry 文件（如果存在）
python tools/validate_jsonl.py --input "data/catalog/projects_registry*.json" --strict
```

## 跨 Run 統計分析

分析項目重複率和漂移檢測：

```bash
# 基本統計分析
python run.py stats project-summary --input-dir data/output

# 生成 JSON 報告
python run.py stats project-summary --input-dir data/output --summary-json temp/registry_summary.json

# 僅分析項目 ID 重複
python run.py stats project-summary --input-dir data/output --by id
```

## GitHub Actions

CI 驗證工作流詳見 `.github/workflows/validate.yml`

### Registry 驗證（CI 建議）

如果 `data/catalog/projects_registry*.json*` 存在，則執行以下驗證：

```bash
# Schema 驗證
python tools/validate_jsonl.py --input-dir data/catalog --strict

# 統計健康度檢查
python run.py stats project-summary --input-dir data/output --summary-json temp/ci_registry_check.json
```

### 可選：時區後綴檢查（本地）

```python
import json, pathlib, re, glob, sys
BASE = pathlib.Path('.')
tz_re = re.compile(r'(Z|[+-]\d{2}:\d{2})$')

def ok(s):
    return bool(tz_re.search(s or ''))

for p in glob.glob('data/output/**/step1_*.json', recursive=True):
    doc = json.loads(pathlib.Path(p).read_text())
    if not ok(doc.get('metadata',{}).get('generated_at')): sys.exit('missing TZ: '+p)
    for r in doc.get('relevant_articles', []):
        if r.get('publish_time') and not ok(r.get('publish_time')): sys.exit('missing TZ: '+p)
for p in glob.glob('data/output/**/step2*.jsonl', recursive=True):
    for i, line in enumerate(pathlib.Path(p).read_text().splitlines(), 1):
        if not line.strip(): continue
        ts = json.loads(line).get('crawl_timestamp')
        if ts and not ok(ts): sys.exit(f'missing TZ: {p}:{i}')
for p in glob.glob('data/output/**/projects_*.json', recursive=True):
    doc = json.loads(pathlib.Path(p).read_text())
    if not ok(doc.get('metadata',{}).get('generated_at')): sys.exit('missing TZ: '+p)
    for r in doc.get('projects', []):
        if r.get('discovered_at') and not ok(r.get('discovered_at')): sys.exit('missing TZ: '+p)
print('Timezone checks passed')
```
