# JSON 抽取模組技術規格文檔

## 1. 功能概述

### 1.1 目標
從 Phase 18 生成的 Markdown 檔案中抽取結構化 JSON 內容，為後續的社交平台 API 串接（Twitter、Threads、Instagram、YouTube 等）提供標準化的資料格式。

### 1.2 設計原則
- **零重構風險**：完全獨立於現有 `main.py` 流程
- **向後相容**：不影響現有輸出格式和工作流程
- **可選執行**：用戶可選擇是否執行 JSON 抽取
- **錯誤隔離**：JSON 抽取失敗不影響原始 Markdown 生成

## 2. 系統架構設計

### 2.1 處理流程圖
```
Phase 18 Main Flow              JSON Extraction Flow
┌─────────────────┐            ┌─────────────────┐
│   main.py       │            │ extract_json.py │
│                 │            │                 │
│ Input Articles  │            │ Read Markdown   │
│       ↓         │            │       ↓         │
│ Generate MD     │            │ Parse JSON      │
│       ↓         │            │       ↓         │
│ Save to         │────────────▶│ Validate        │
│ data/output/    │            │       ↓         │
└─────────────────┘            │ Save to         │
                               │ data/json/      │
                               └─────────────────┘
```

### 2.2 輸出目錄結構
```
data/
├── output/                     # 現有 Markdown 輸出
│   ├── gemini/
│   │   ├── 18379_Twitter.md
│   │   ├── 18379_LinkedIn.md
│   │   └── 18379_IG.md
│   └── chatgpt/
│       ├── 18379_Twitter.md
│       ├── 18379_LinkedIn.md
│       └── 18379_IG.md
└── json/                       # 新增 JSON 輸出
    ├── gemini/
    │   ├── 18379_Twitter.json
    │   ├── 18379_LinkedIn.json
    │   └── 18379_IG.json
    └── chatgpt/
        ├── 18379_Twitter.json
        ├── 18379_LinkedIn.json
        └── 18379_IG.json
```

## 3. 技術實作規格

### 3.1 核心模組設計

#### 3.1.1 JSONExtractor 類別
```python
class JSONExtractor:
    """JSON 內容抽取器"""

    def __init__(self, input_base_path: str, output_base_path: str):
        self.input_base_path = input_base_path    # data/output/
        self.output_base_path = output_base_path  # data/json/

    def extract_all(self) -> Dict[str, Any]:
        """抽取所有檔案的 JSON 內容"""

    def extract_file(self, file_path: str) -> Dict[str, Any]:
        """抽取單一檔案的 JSON 內容"""

    def parse_json_blocks(self, content: str) -> List[Dict]:
        """解析文件中的 JSON 區塊"""

    def validate_json_structure(self, data: Dict, platform: str) -> bool:
        """驗證 JSON 結構是否符合平台要求"""
```

#### 3.1.2 PlatformValidator 類別
```python
class PlatformValidator:
    """平台特定的 JSON 格式驗證器"""

    @staticmethod
    def validate_twitter(data: List[Dict]) -> Tuple[bool, str]:
        """驗證 Twitter JSON 格式"""

    @staticmethod
    def validate_linkedin(data: List[Dict]) -> Tuple[bool, str]:
        """驗證 LinkedIn JSON 格式"""

    @staticmethod
    def validate_ig(data: List[Dict]) -> Tuple[bool, str]:
        """驗證 Instagram JSON 格式"""
```

### 3.2 JSON 格式規範

#### 3.2.1 Twitter 格式
```json
[
  {
    "content": "第一條推文內容",
    "image": "",
    "time": ""
  },
  {
    "content": "第二條推文內容",
    "image": "",
    "time": ""
  }
]
```

#### 3.2.2 LinkedIn/IG 格式（統一多段落格式）
```json
[
  {
    "content": "第一段內容",
    "image": "",
    "time": ""
  },
  {
    "content": "第二段內容",
    "image": "",
    "time": ""
  },
  {
    "content": "第三段內容",
    "image": "",
    "time": ""
  }
]
```

**使用說明**：
- **IG carousel**：每個物件對應一張卡片
- **LinkedIn 長文**：後續可用程式合併 content 欄位
- **保持 1:1 檔案對應**：避免檔名混亂


## 4. 使用方式

### 4.1 命令列介面
```bash
# 基本使用：抽取所有檔案
python extract_json.py
```

## 5. 測試策略

手動測試即可：
- 用現有的 `data/output/gemini/` 檔案測試抽取
- 檢查生成的 JSON 格式是否正確
- 確認錯誤處理（如果 JSON 格式有問題會跳過並記錄）

## 6. 性能考量

### 6.1 處理效率
- **預期處理量**：幾十筆檔案，順序處理即可
- **記憶體使用**：單檔案處理，避免全部載入記憶體

### 6.2 擴展性設計
- **新平台支援**：只需添加新的驗證器類別
- **格式演進**：版本化的 JSON Schema 支援
- **自訂欄位**：支援平台特定的擴展欄位

## 7. 錯誤處理

簡單的 CLI 錯誤顯示：
- 讀取檔案失敗：顯示檔案路徑和錯誤原因
- JSON 解析失敗：顯示檔案名稱，跳過繼續處理
- 完成後顯示處理統計：總數、成功數、失敗數

---

*本文檔版本：v1.0*
*建立日期：2025-09-29*
*負責人：JSON 抽取模組開發團隊*