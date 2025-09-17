# Phase 13 - LLM 內容增強系統技術規格

## 1. 系統概覽

### 1.1 設計原則
- **簡單直接**：MVP 優先，避免過度設計
- **LLM 原生**：由 LLM 直接生成報告，不做二次解析
- **即時反饋**：CLI 動態顯示處理進度
- **容錯處理**：跳過錯誤文件，不中斷流程

### 1.2 核心流程
```
Markdown 文件 + YAML 配置
        ↓
[結構提取器] → 解析文章結構
        ↓
[總覽生成器] → 生成 overview.json
        ↓
[API 處理器] → LLM API → report.md
```

### 1.3 技術棧
- **Python 3.9+**
- **核心依賴**：
  - `python-frontmatter`: YAML front matter 解析
  - `mistune`: Markdown 標題提取
  - `openai`: LLM API 調用
  - `pyyaml`: 配置管理

## 2. 模組設計

### 2.1 結構提取器 (StructureExtractor)

**職責**：批量解析 markdown 文件，提取結構化數據

```python
class StructureExtractor:
    def __init__(self, config: Config):
        self.config = config

    def extract_all(self, input_dir: Path) -> List[ArticleData]:
        """批量提取所有文件的結構"""

    def extract_single(self, file_path: Path) -> Optional[ArticleData]:
        """提取單個文件，失敗返回 None"""

    def _extract_id_from_filename(self, filename: str) -> int:
        """從檔名提取 URL ID: 使用正則表達式 r'^(\d+)_' 提取開頭連續數字，轉為整數
        範例：001_title.md → 1, 1001_title.md → 1001, 123456_title.md → 123456"""

    def _extract_title_from_filename(self, filename: str) -> str:
        """從檔名提取標題: 001_Bitcoin_breaks_100K.md → Bitcoin breaks 100K"""

    def _parse_frontmatter(self, content: str) -> dict:
        """解析 YAML front matter"""

    def _extract_headings(self, markdown: str) -> List[str]:
        """提取標題結構"""
```

**核心功能**：
- 檔名解析：`{數字ID}_{title}.md` → 提取數字轉整數 (如 001→1, 1297→1297) + 標題
- YAML 驗證：必需欄位 `summary`, `keywords`
- 標題提取：H1-H6 標題列表
- 錯誤處理：解析失敗返回 None，不中斷流程

### 2.2 總覽生成器 (OverviewGenerator)

**職責**：將結構化數據彙整為 LLM 友好的 JSON

```python
class OverviewGenerator:
    def __init__(self, config: Config):
        self.config = config

    def generate(self, articles: List[ArticleData]) -> List[dict]:
        """生成總覽數據"""

    def save_json(self, articles: List[dict], output_path: Path):
        """保存為 JSON 格式"""

    def save_csv(self, articles: List[dict], output_path: Path):
        """可選：保存為 CSV 格式"""
```

**輸出格式** (overview.json - metadata 動態結構)：
```json
{
  "articles": [
    {
      "id": 1297,
      "title": "Bitcoin breaks 100K milestone amid institutional adoption",
      "summary": "Bitcoin 突破 10 萬美元...",
      "keywords": ["Bitcoin", "100K"],
      "metadata": {
        "reflection_question": "..."
      },
      "headings": ["H1: Bitcoin breaks 100K", "H2: Market Analysis"]
    }
  ]
}
```

**結構說明**：
- **固定結構**：`id`, `title`, `summary`, `keywords`, `headings` - 格式和內容固定
- **動態結構**：僅 `metadata` 欄位為動態，自動包含除 required 之外的所有 YAML 欄位
- **無上限擴展**：metadata 內可包含任意數量和類型的欄位
- **零配置**：不需要預先定義 metadata 欄位名稱清單

**處理邏輯**：
```python
# 提取邏輯
front_matter = parse_yaml(content)
required_fields = {"summary", "keywords"}

# 提取 required 欄位
summary = front_matter.pop("summary")
keywords = front_matter.pop("keywords")

# 剩餘的全部放入 metadata
metadata = front_matter  # 可能包含任意欄位
```

**實際範例**：
```json
// 當前欄位
"metadata": {
  "reflection_question": "..."
}

// 未來新增任意欄位
"metadata": {
  "reflection_question": "...",
  "difficulty_level": "intermediate",
  "target_audience": "professional",
  "reading_time": "5min",
  "complexity_score": 8.5,
  "related_topics": ["DeFi", "trading"]
}
```

### 2.3 API 處理器 (APIProcessor)

**職責**：調用 LLM API，直接生成 markdown 報告

```python
from openai import OpenAI

class APIProcessor:
    def __init__(self, config: Config):
        self.config = config
        self.client = OpenAI()  # 自動從環境變數 OPENAI_API_KEY 讀取
        self.system_prompt = self._load_system_prompt()

    def _load_system_prompt(self) -> str:
        """從配置指定的路徑加載 system prompt"""
        template_path = Path(self.config.get("prompt_template"))
        if not template_path.exists():
            raise FileNotFoundError(f"Prompt template not found: {template_path}")
        return template_path.read_text(encoding='utf-8')

    def process(self, articles: List[dict]) -> APIResult:
        """執行完整的 API 處理流程"""

    def build_user_message(self, articles: List[dict]) -> str:
        """將文章數據格式化為 JSON 字符串"""
        return json.dumps({"articles": articles}, ensure_ascii=False, indent=2)

    def call_api(self, system_message: str, user_message: str) -> APIResponse:
        """調用 LLM API，包含重試機制"""

    def save_report(self, content: str, output_path: Path):
        """保存 markdown 報告"""
```

**重試機制**：
- 網路錯誤：最多重試 3 次
- API 限流：指數退避重試
- 格式錯誤：不重試，直接返回原始回應

## 3. 數據結構

### 3.1 核心數據類型

```python
@dataclass
class ArticleData:
    id: int                    # 從檔名提取的 URL ID，轉為整數 (如 001→1, 1297→1297)
    title: str                 # 從檔名提取的文章標題
    summary: str               # 摘要 (必需)
    keywords: List[str]        # 關鍵詞 (必需)
    metadata: dict            # 其他 YAML 欄位
    headings: List[str]       # 標題列表

# 簡化設計：直接使用 List[dict] 作為文章列表數據類型

@dataclass
class TokenStats:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

@dataclass
class APIResult:
    content: str              # LLM 生成的報告內容
    token_stats: TokenStats   # Token 使用統計
    success: bool            # 是否成功
```

### 3.2 配置結構

**配置檔案路徑**：`config/settings.yaml`（預設路徑，可透過 CLI `--config` 參數指定）

**環境變數設定**：
```bash
# .env.example
OPENAI_API_KEY=your_openai_api_key_here
```

```yaml
# config/settings.yaml - Phase 13 LLM 內容增強系統配置

# LLM API 設定
llm:
  model: "gpt-5-mini"              # OpenAI 模型名稱
  temperature: 1                   # 創造性參數 (0-2)
  max_completion_tokens: 8000      # 最大回應 token 數
  timeout: 120                     # API 超時秒數
  # API Key 從環境變數讀取：OPENAI_API_KEY

# 處理選項
processing:
  extract_only: false              # true: 僅提取結構，不調用 LLM
  generate_csv: false              # true: 額外生成 CSV 格式總覽

# YAML Front Matter 處理
yaml_fields:
  required: ["summary", "keywords"]  # 必需欄位，缺少則跳過文件
  # 其他欄位自動加入 metadata，無需預先定義

# 模板配置
prompt_template: "config/prompts/evaluation.txt"  # System prompt 模板

# 檔案路徑
paths:
  input_dir: "data/input"          # 預設輸入目錄 (CLI 可覆蓋)
  output_dir: "data/output"        # 輸出目錄

# 輸出檔案命名 (自動加上日期)
output_format:
  report_filename: "report.md"           # 最終報告：YYYYMMDD_report.md
  overview_filename: "overview.json"    # 中間產物：YYYYMMDD_overview.json
  overview_csv_filename: "overview.csv" # 可選 CSV 格式：YYYYMMDD_overview.csv
```

## 4. 錯誤處理策略

### 4.1 文件級錯誤
- **YAML 缺失**：跳過文件，計入失敗統計
- **必需欄位缺失**：跳過文件，計入失敗統計（只檢查 `summary`, `keywords`）
- **metadata 為空**：允許，輸出 `"metadata": {}`
- **檔名格式錯誤**：跳過文件，計入失敗統計

### 4.2 API 級錯誤
- **網路問題**：重試 3 次
- **API 限流**：指數退避重試
- **回應格式錯誤**：不重試，記錄原始回應

### 4.3 系統級錯誤
- **配置錯誤**：啟動時檢查，直接中止
- **權限問題**：啟動時檢查，直接中止

## 5. 用戶介面

### 5.1 CLI 介面

```bash
# 基本使用（使用配置中的預設路徑）
python main.py

# 指定不同的輸入目錄
python main.py custom_input/

# 僅提取結構，不調用 LLM
python main.py --extract-only

# 生成 CSV 文件
python main.py --generate-csv

# 詳細輸出
python main.py --verbose

# 組合使用
python main.py batch1/ --generate-csv --verbose
```

### 5.2 CLI 輸出顯示

**即時動態更新**：
```
Processing: 3 success, 1 failed, 4/10 total
API Token Usage: 1,234 prompt + 567 completion = 1,801 total
```

**最終統計**：
```
=== Processing Complete ===
Files: 8 success, 2 failed, 10 total (80% success rate)
API Tokens: 2,456 prompt + 1,234 completion = 3,690 total
Output: data/output/20241216_report.md
```

**輸出檔案命名規則**：
- **格式**：`YYYYMMDD_report.md`
- **位置**：`data/output/` 目錄
- **範例**：`20241216_report.md`（2024年12月16日生成）

## 6. 檔案結構

```
phase13-llm-enhancement/
├── main.py                       # CLI 入口
├── config.py                     # 配置管理
├── structure_extractor.py        # 結構提取器
├── overview_generator.py         # 總覽生成器
├── api_processor.py             # API 處理器
├── data_types.py                # 數據結構定義
├── utils.py                     # 工具函數
├── config/
│   ├── settings.yaml            # 主配置
│   └── prompts/
│       └── evaluation.txt       # LLM prompt 模板
├── data/
│   ├── input/                   # 輸入 markdown 文件
│   └── output/                  # 輸出報告文件
├── tests/                       # 測試文件
├── requirements.txt             # 依賴清單
├── .env.example                 # 環境變數範例
└── README.md                    # 使用說明
```

## 7. 實作重點

### 7.1 設計決策
- **單一職責**：每個模組只負責一個明確功能
- **容錯優先**：部分失敗不影響整體流程
- **即時反饋**：處理過程中持續更新統計
- **配置驅動**：關鍵參數外部化

### 7.2 關鍵實作細節
- **檔名解析**：正則表達式 `r'^(\d+)_'` 提取開頭數字轉整數 + 標題 (下劃線轉空格)
- **YAML 驗證**：使用配置中的 required 欄位列表
- **CLI 參數**：輸入目錄變可選，預設使用配置中的 `input_dir`
- **動態更新**：每處理一個文件後更新 CLI 顯示
- **Token 統計**：從 API 回應中提取並累積

### 7.3 測試策略
- **單元測試**：每個模組的核心功能
- **集成測試**：完整流程端到端測試
- **錯誤測試**：各種錯誤情況的處理

---

**技術規格總結**：
- **極簡設計**：3 個核心模組，單向數據流
- **LLM 原生**：直接生成報告，無二次處理
- **實用主義**：CLI 顯示 + 容錯處理，專注可用性
- **MVP 導向**：避免過度工程，快速實現核心功能