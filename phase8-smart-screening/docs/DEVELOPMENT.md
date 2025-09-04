# Phase 8 開發指南

本文檔提供開發環境設置、測試、調試等實用指南。

## 開發環境設置

### 系統需求
```bash
Python 3.8+
SQLite 3.35+
磁碟空間: 10GB+ (內容存儲)
穩定網路連接 (LLM API 和 RSS 抓取)
```

### 快速設置
```bash
# 1. 克隆項目
git clone <repository>
cd phase8-smart-screening

# 2. 安裝依賴
pip install -r requirements.txt  # 如果有的話

# 3. 初始化數據庫
python3 scripts/init_database.py

# 4. 驗證安裝
python3 -c "import sqlite3; print('SQLite OK')"
```

## 測試指南

### 模組測試
```bash
# RSS 源管理測試
cd src/rss_sources
python3 integration_test.py

# Stage 1 篩選測試
cd src/stage1  
python3 integration_test.py

# 存儲系統測試
cd src/storage
python3 integration_test.py  # 如果存在
```

### 單元測試架構
```python
# tests/test_rss_fetcher.py (建議添加)
import unittest
from src.rss_sources.rss_fetcher import RSSFetcher

class TestRSSFetcher(unittest.TestCase):
    def setUp(self):
        self.fetcher = RSSFetcher(':memory:', 'test_content')
    
    def test_content_hash_generation(self):
        article = {'title': 'Test', 'url': 'http://test.com', 'content': 'Test content'}
        hash_value = self.fetcher._generate_content_hash(article)
        self.assertEqual(len(hash_value), 64)  # SHA256 length
    
    def test_duplicate_detection(self):
        # 測試去重邏輯
        pass

if __name__ == '__main__':
    unittest.main()
```

### 整合測試流程
```bash
# 完整系統測試
./scripts/run_integration_tests.sh

# 性能基準測試
python3 tests/benchmark_processing.py

# 數據完整性測試
python3 tests/verify_data_integrity.py
```

## 調試工具

### 數據庫調試
```bash
# 進入 SQLite 命令行
sqlite3 data/index.db

# 常用調試查詢
.tables                     # 列出所有表
.schema articles_index      # 查看表結構
SELECT COUNT(*) FROM articles_index WHERE stage1_processed = 0;  # 未處理文章數
```

### 日誌配置
```python
import logging

# 開發環境詳細日誌
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s:%(lineno)d - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/debug.log'),
        logging.StreamHandler()
    ]
)

# 生產環境簡化日誌  
logging.basicConfig(level=logging.INFO)
```

### 性能分析
```python
import cProfile
import pstats

# 性能分析裝飾器
def profile_function(func):
    def wrapper(*args, **kwargs):
        profiler = cProfile.Profile()
        profiler.enable()
        result = func(*args, **kwargs)
        profiler.disable()
        
        stats = pstats.Stats(profiler)
        stats.sort_stats('cumulative').print_stats(20)
        return result
    return wrapper

# 使用範例
@profile_function
def process_large_batch():
    # 處理邏輯
    pass
```

## 代碼規範

### 文件結構
```python
# 標準模組結構
src/
├── module_name/
│   ├── __init__.py          # 模組初始化
│   ├── core_class.py        # 核心功能類
│   ├── helper_functions.py  # 輔助函數
│   └── integration_test.py  # 整合測試
```

### 類別設計原則
```python
class ModuleProcessor:
    """模組處理器
    
    負責特定功能的處理邏輯，遵循單一職責原則。
    """
    
    def __init__(self, config: Dict):
        """初始化
        
        Args:
            config: 配置字典，包含必要參數
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
    
    def process(self, data: Any) -> Dict[str, Any]:
        """主要處理方法
        
        Args:
            data: 輸入數據
            
        Returns:
            Dict: 處理結果，包含狀態和數據
            
        Raises:
            ProcessingError: 處理失敗時拋出
        """
        try:
            result = self._internal_process(data)
            return {'status': 'success', 'data': result}
        except Exception as e:
            self.logger.error(f"處理失敗: {e}")
            return {'status': 'error', 'error': str(e)}
```

### 錯誤處理模式
```python
# 統一錯誤處理
class Phase8Error(Exception):
    """Phase 8 基礎異常"""
    pass

class NetworkError(Phase8Error):
    """網路相關錯誤"""
    pass

class ProcessingError(Phase8Error):
    """處理邏輯錯誤"""
    pass

# 錯誤處理裝飾器
def handle_errors(error_types=(Exception,), default_return=None):
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except error_types as e:
                logger.error(f"{func.__name__} 失敗: {e}")
                return default_return
        return wrapper
    return decorator
```

## 配置管理

### 配置文件結構
```python
# config/development.py
DATABASE_PATH = 'data/index.db'
CONTENT_ROOT = 'data/content'
RSS_FETCH_TIMEOUT = 30
BATCH_SIZE_STAGE1 = 50
LOG_LEVEL = 'DEBUG'

# config/production.py  
DATABASE_PATH = '/opt/phase8/data/index.db'
CONTENT_ROOT = '/opt/phase8/data/content'
RSS_FETCH_TIMEOUT = 60
BATCH_SIZE_STAGE1 = 100
LOG_LEVEL = 'INFO'
```

### 環境變量
```bash
# .env 文件
PHASE8_ENV=development
PHASE8_DB_PATH=data/index.db
OPENAI_API_KEY=your_api_key
CLAUDE_API_KEY=your_api_key
```

## 常見開發問題

### Q: RSS 抓取速度太慢？
```python
# 解決方案：調整並發設置
fetcher = RSSFetcher(
    request_timeout=15,    # 降低超時時間
    request_delay=0.5,     # 減少請求間隔
    max_retries=2          # 減少重試次數
)
```

### Q: 數據庫鎖定問題？
```python
# 解決方案：使用 WAL 模式
with sqlite3.connect('data/index.db') as conn:
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA synchronous=NORMAL')
```

### Q: 內存使用過高？
```python
# 解決方案：批次處理和清理
def process_large_dataset():
    batch_size = 100
    total_processed = 0
    
    while True:
        batch = get_next_batch(batch_size)
        if not batch:
            break
            
        process_batch(batch)
        total_processed += len(batch)
        
        # 定期清理內存
        if total_processed % 1000 == 0:
            gc.collect()
```

## 部署準備

### 預生產檢查清單
```bash
# 1. 代碼品質
pylint src/
black src/              # 代碼格式化
mypy src/              # 類型檢查

# 2. 測試覆蓋率
coverage run -m pytest
coverage report -m

# 3. 安全檢查
bandit -r src/

# 4. 性能基準
python3 tests/benchmark.py

# 5. 數據遷移
python3 scripts/migrate_database.py --dry-run
```

### 監控指標
```python
# 關鍵性能指標 (KPI)
{
    'articles_processed_per_hour': int,
    'api_success_rate': float,
    'average_processing_time': float,
    'error_rate': float,
    'database_size_mb': float,
    'active_sources_count': int
}
```

## Git 工作流程

### 分支策略
```bash
main        # 生產版本
develop     # 開發主分支  
feature/*   # 功能分支
hotfix/*    # 緊急修復
```

### 提交規範
```bash
git commit -m "feat(stage1): 新增批次處理並行化支援"
git commit -m "fix(rss): 修復 SSL 憑證驗證問題"  
git commit -m "docs(api): 更新 API 文檔範例"
git commit -m "test(integration): 新增端到端測試案例"
```