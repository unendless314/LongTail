# Phase 6 - 數據來源設計

## 🎯 設計策略

### 分階段格式演進
Phase 6 採用分階段的數據格式策略，根據系統成熟度選擇最適合的檔案格式。

## 📋 DataSource 抽象層

### 設計價值
**避免硬編碼鎖定**：透過抽象層，系統可以無痛切換不同的數據來源，無需重寫業務邏輯。

**切換場景範例**：
- MVP: CSV 檔案 → 生產: JSONL 檔案
- 單機處理 → 分散式處理
- 本地檔案 → 遠端 API → 資料庫快照

**零重構切換**：只需修改配置檔，主要處理邏輯完全不變。

### 統一介面設計
```python
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Iterator, List, Tuple

class DataSource(ABC):
    """數據來源抽象基類，支援批量處理優化"""
    
    @abstractmethod
    def get_batch(self, batch_size: int = 50, offset: int = 0) -> Tuple[List[Article], bool]:
        """批量獲取文章數據，返回 (articles, has_more)"""
        pass
    
    @abstractmethod
    def mark_processed(self, article_ids: List[str]) -> None:
        """標記文章已處理，避免重複分析"""
        pass
    
    @abstractmethod
    def get_stats(self) -> dict:
        """獲取數據來源統計信息"""
        pass
    
    def with_batch_size(self, size: int):
        """調節器：動態調整批量大小，支援成本/精度權衡"""
        self.batch_size = size
        return self
```

## 📊 MVP階段：CSV 數據源

### 設計理念
優先開發速度和除錯友好性，可接受已知限制。

### 實現範例
```python
class CSVDataSource(DataSource):
    """MVP階段 CSV 數據源，優先開發速度和 debug 友好性"""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.processed_ids = set()
        self.batch_size = 50  # 預設批量大小
        
    def get_batch(self, batch_size=None, offset=0):
        batch_size = batch_size or self.batch_size
        
        try:
            # 優先嘗試 UTF-8，失敗則用 GBK（處理中文編碼問題）
            df = pd.read_csv(self.file_path, encoding='utf-8')
        except UnicodeDecodeError:
            df = pd.read_csv(self.file_path, encoding='gbk', errors='ignore')
            
        # 批量切片  
        batch_df = df[offset:offset + batch_size]
        articles = batch_df.to_dict('records')
        has_more = (offset + batch_size) < len(df)
        
        # 匯出 debug 記錄（Excel 友好）
        if self.debug_mode:
            debug_file = f"debug/batch_{offset}_{batch_size}.csv"
            batch_df.to_csv(debug_file, index=False, encoding='utf-8-sig')
        
        return articles, has_more
```

### CSV階段優勢
- **開發速度快**：`pd.read_csv()` 一行搞定，學習成本低
- **debug 友好**：Excel 直接打開檢視，非技術人員也能查看
- **成本節省 60-80%**：批量處理攤銷 API 固定開銷
- **容錯處理**：自動處理常見的中文編碼問題

### 已知限制（可接受）
- 編碼問題可能影響部分內容準確性
- 長文本內容可能被截斷或格式化
- 複雜資料結構會被壓扁

## 🚀 生產階段：JSONL 數據源（Step 2 推薦）

### 設計理念
系統穩定後，升級為支援複雜結構和串流處理的格式。

### 實現範例
```python
class JSONLDataSource(DataSource):
    """生產階段 JSONL 數據源，支援複雜結構和 streaming 處理"""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.processed_ids = set()
        self.batch_size = 50
        
    def get_batch(self, batch_size=None, offset=0):
        batch_size = batch_size or self.batch_size
        articles = []
        
        with open(self.file_path, 'r', encoding='utf-8') as f:
            # streaming 讀取，記憶體友好
            for i, line in enumerate(f):
                if i < offset:
                    continue
                if len(articles) >= batch_size:
                    break
                    
                article = json.loads(line.strip())
                articles.append(article)
        
        has_more = len(articles) == batch_size
        return articles, has_more
```

### JSONL階段優勢
- **串流處理** - 大檔案不需要全部載入記憶體
- **結構完整** - 支援複雜的嵌套資料結構
- **Unicode安全** - 完美支援中文、emoji 等特殊字符
- **工具友好** - 可用 `jq`, `grep` 等標準工具處理

## 🔄 升級策略

### 升級觸發條件
- **CSV 準確性影響**：編碼問題影響分析結果
- **複雜資料需求**：需要嵌套結構或陣列資料
- **高流量處理**：檔案大小超過記憶體限制

### 遷移路徑
1. **Phase 1 雙格式匯出**：同時產生 CSV 和 JSONL（或提供 SQLite 只讀視圖；見 `docs/DB_INTEGRATION_GUIDE.md`）
2. **Phase 6 配置切換**：修改 `DATA_SOURCE_TYPE=jsonl`（或 `sqlite://...`）
3. **驗證對比**：確保結果一致性
4. **停止 CSV 匯出**：減少 Phase 1 負載

## 📈 格式對比

| 特性 | CSV | JSONL | 直接資料庫視圖 |
|------|-----|-------|-----------|
| 開發速度 | ⭐⭐⭐ | ⭐⭐ | ⭐ |
| debug友好 | ⭐⭐⭐ | ⭐⭐ | ⭐ |
| 結構完整性 | ⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| 記憶體效率 | ⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| 模組隔離 | ⭐⭐⭐ | ⭐⭐⭐ | ⭐ |
| 運維複雜度 | ⭐⭐⭐ | ⭐⭐⭐ | ⭐ |

## 🎛️ 批量處理配置

### 處理模式
```python
PROCESSING_MODES = {
    'economy': {'batch_size': 50, 'precision': 'medium', 'cost_target': 'minimal'},
    'balanced': {'batch_size': 20, 'precision': 'high', 'cost_target': 'optimal'},  
    'precision': {'batch_size': 1, 'precision': 'ultra', 'cost_target': 'maximum'}
}
```

### 使用方式
```python
# 節省成本模式
datasource = CSVDataSource('articles.csv').with_batch_size(50)

# 平衡模式  
datasource = JSONLDataSource('articles.jsonl').with_batch_size(20)

# 精度優先模式
datasource = CSVDataSource('articles.csv').with_batch_size(1)
```

## 🔧 除錯和監控

### CSV 除錯輸出
```
debug/
├── batch_0_50.csv      # 第一批次資料
├── batch_50_50.csv     # 第二批次資料
└── processed_log.csv   # 處理記錄
```

### JSONL 結構化日誌
```
logs/
├── processed.jsonl     # 結構化處理記錄
└── errors.jsonl        # 錯誤分析日誌
```

## 📤 OutputStorage 抽象層

### 輸出側抽象設計
```python
class OutputStorage(ABC):
    """輸出存儲抽象基類，支援多種存儲方式"""
    
    @abstractmethod
    def save_projects(self, projects: List[Project]) -> None:
        """保存發現的項目"""
        pass
        
    @abstractmethod 
    def save_batch_result(self, batch_id: str, result: dict) -> None:
        """保存批次處理結果"""
        pass
```

### 實作範例
```python
# 檔案存儲
class FileStorage(OutputStorage):
    def save_projects(self, projects):
        # 存成 CSV/JSON/JSONL
        pass

# 資料庫存儲        
class DatabaseStorage(OutputStorage):
    def save_projects(self, projects):
        # 直接存入 SQLite/PostgreSQL
        pass
```

### 切換優勢
**配置切換**：從檔案存儲切換到資料庫存儲，核心處理邏輯零變動
**混合存儲**：同時輸出檔案（除錯用）和資料庫（查詢用）
**擴展性**：未來可加入 API 推送、消息隊列等存儲方式
