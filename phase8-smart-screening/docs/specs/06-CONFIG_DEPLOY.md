# 配置管理與部署

## 模組職責
提供統一的配置管理、環境設定、部署腳本和系統初始化功能。

## 核心配置

### 1. 主配置文件

```python
# config.py
import os
from pathlib import Path

# 基本路徑設定
PROJECT_ROOT = Path(__file__).parent
DATA_ROOT = PROJECT_ROOT / "data"
CONTENT_ROOT = DATA_ROOT / "content"
RESULTS_ROOT = DATA_ROOT / "results"
TEMP_ROOT = PROJECT_ROOT / "temp"
RAW_BASE_ROOT = PROJECT_ROOT / "raw-base"

# 資料庫設定
DATABASE_CONFIG = {
    'INDEX_DB_PATH': DATA_ROOT / "index.db",
    'SQLITE_TIMEOUT': 30,
    'ENABLE_WAL_MODE': True,  # 提升並行效能
    'VACUUM_INTERVAL_DAYS': 7
}

# RSS 抓取設定
RSS_CONFIG = {
    'USER_AGENT': "Phase8-SmartScreening/1.0 (+https://github.com/yourorg/phase8)",
    'REQUEST_TIMEOUT': 30,
    'MAX_RETRIES': 3,
    'RETRY_DELAY': 5,
    'CONCURRENT_FETCHES': 3,
    'RESPECT_ROBOTS_TXT': True,
    
    # 內容限制
    'MAX_CONTENT_LENGTH': 50000,  # 50KB
    'LEAD_LENGTH_LIMIT': 200,
    
    # ETag 支援
    'ENABLE_ETAG': True,
    'ETAG_CACHE_DAYS': 1
}

# LLM API 設定
LLM_CONFIG = {
    'PROVIDER': os.getenv('LLM_PROVIDER', 'openai'),  # openai, anthropic, etc.
    'API_KEY': os.getenv('LLM_API_KEY'),
    'MODEL': os.getenv('LLM_MODEL', 'gpt-4'),
    'BASE_URL': os.getenv('LLM_BASE_URL'),  # 自定義端點
    
    # 請求設定
    'TEMPERATURE': 0.1,
    'MAX_TOKENS': 500,
    'REQUEST_TIMEOUT': 60,
    'MAX_RETRIES': 3,
    'RETRY_DELAY': 10,
    
    # 速率限制
    'REQUESTS_PER_MINUTE': 50,
    'TOKENS_PER_MINUTE': 50000,
    'ENABLE_RATE_LIMITING': True
}

# 批次處理設定
BATCH_CONFIG = {
    'STAGE1_BATCH_SIZE': int(os.getenv('STAGE1_BATCH_SIZE', 50)),
    'STAGE2_BATCH_SIZE': int(os.getenv('STAGE2_BATCH_SIZE', 10)),
    'MAX_CONCURRENT_BATCHES': 1,  # 避免 API 限制
    'BATCH_TIMEOUT_MINUTES': 30,
    
    # 錯誤處理
    'MAX_ERRORS_PER_BATCH': 5,
    'SKIP_ERROR_ARTICLES': True,
    'ERROR_LOG_LEVEL': 'WARNING'
}

# 儲存設定
STORAGE_CONFIG = {
    'CONTENT_COMPRESSION': False,  # 暫時禁用以提升效能
    'MAX_FILE_SIZE_MB': 10,
    'FILE_ENCODING': 'utf-8',
    
    # 清理策略
    'AUTO_CLEANUP_ORPHANED_FILES': True,
    'CLEANUP_INTERVAL_DAYS': 30,
    'KEEP_TEMP_FILES_DAYS': 7,
    
    # 備份
    'ENABLE_BACKUP': False,  # 生產環境建議啟用
    'BACKUP_INTERVAL_DAYS': 7
}

# WebFetch 設定 (可選)
WEBFETCH_CONFIG = {
    'ENABLED': os.getenv('WEBFETCH_ENABLED', 'false').lower() == 'true',
    'TIMEOUT': 15,
    'MAX_RETRIES': 2,
    'USER_AGENT': RSS_CONFIG['USER_AGENT'],
    'RESPECT_ROBOTS_TXT': True,
    
    # JavaScript 渲染 (如果使用 Playwright)
    'ENABLE_JS_RENDERING': False,
    'JS_TIMEOUT': 10
}

# 日誌設定
LOGGING_CONFIG = {
    'LEVEL': os.getenv('LOG_LEVEL', 'INFO'),
    'FORMAT': '[%(asctime)s] %(levelname)s in %(module)s: %(message)s',
    'FILE_PATH': TEMP_ROOT / "phase8.log",
    'MAX_FILE_SIZE_MB': 10,
    'BACKUP_COUNT': 5,
    'ENABLE_CONSOLE': True
}

# 安全設定
SECURITY_CONFIG = {
    'VALIDATE_SSL': True,
    'ALLOWED_DOMAINS': [],  # 空列表表示允許所有域名
    'BLOCKED_DOMAINS': ['malware.com', 'spam.net'],
    'MAX_REDIRECTS': 5
}
```

### 2. 環境變數管理

```python
# env_manager.py
import os
from typing import Dict, Any
from pathlib import Path

class EnvironmentManager:
    """環境變數和配置管理器"""
    
    def __init__(self):
        self.env_file = Path('.env')
        self.load_env_file()
    
    def load_env_file(self):
        """載入 .env 檔案"""
        if self.env_file.exists():
            with open(self.env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        os.environ.setdefault(key.strip(), value.strip())
    
    def validate_required_env(self) -> Dict[str, Any]:
        """驗證必要的環境變數"""
        required_vars = {
            'LLM_API_KEY': 'LLM API 金鑰',
        }
        
        missing_vars = []
        for var, description in required_vars.items():
            if not os.getenv(var):
                missing_vars.append(f"{var} ({description})")
        
        if missing_vars:
            raise EnvironmentError(f"缺少必要環境變數: {', '.join(missing_vars)}")
        
        return {
            'llm_api_key': os.getenv('LLM_API_KEY'),
            'llm_provider': os.getenv('LLM_PROVIDER', 'openai'),
            'llm_model': os.getenv('LLM_MODEL', 'gpt-4'),
            'log_level': os.getenv('LOG_LEVEL', 'INFO'),
            'stage1_batch_size': int(os.getenv('STAGE1_BATCH_SIZE', 50)),
            'stage2_batch_size': int(os.getenv('STAGE2_BATCH_SIZE', 10))
        }
    
    def create_env_template(self):
        """建立 .env 範本檔案"""
        template_content = """# Phase 8 智能篩選系統 - 環境配置

# === 必要配置 ===
LLM_API_KEY=your_api_key_here
LLM_PROVIDER=openai
LLM_MODEL=gpt-4

# === 可選配置 ===
# 批次大小
STAGE1_BATCH_SIZE=50
STAGE2_BATCH_SIZE=10

# 日誌等級
LOG_LEVEL=INFO

# WebFetch 支援
WEBFETCH_ENABLED=false

# 自定義 API 端點 (可選)
# LLM_BASE_URL=https://api.example.com/v1
"""
        
        env_example_file = Path('.env.example')
        with open(env_example_file, 'w', encoding='utf-8') as f:
            f.write(template_content)
        
        print(f"環境變數範本已建立: {env_example_file}")
        print("請複製到 .env 並填入實際值")
```

### 3. 系統初始化

```python
# setup.py  
import sqlite3
import os
from pathlib import Path
from config import *
from env_manager import EnvironmentManager

class SystemInitializer:
    """系統初始化管理器"""
    
    def __init__(self):
        self.env_manager = EnvironmentManager()
    
    def run_setup(self, force_recreate: bool = False):
        """執行完整系統設定"""
        print("🚀 Phase 8 智能篩選系統初始化...")
        
        try:
            # 1. 驗證環境
            self._validate_environment()
            
            # 2. 建立目錄結構
            self._create_directories()
            
            # 3. 初始化資料庫
            self._initialize_database(force_recreate)
            
            # 4. 匯入 RSS 源
            self._import_rss_sources()
            
            # 5. 驗證設定
            self._validate_setup()
            
            print("✅ 系統初始化完成!")
            self._display_next_steps()
            
        except Exception as e:
            print(f"❌ 初始化失敗: {e}")
            raise
    
    def _validate_environment(self):
        """驗證環境設定"""
        print("📋 驗證環境設定...")
        
        # 檢查 Python 版本
        import sys
        if sys.version_info < (3, 8):
            raise RuntimeError("需要 Python 3.8 或更高版本")
        
        # 檢查環境變數
        env_vars = self.env_manager.validate_required_env()
        print(f"   LLM Provider: {env_vars['llm_provider']}")
        print(f"   LLM Model: {env_vars['llm_model']}")
        
        # 檢查必要套件
        self._check_required_packages()
    
    def _check_required_packages(self):
        """檢查必要的 Python 套件"""
        required_packages = [
            'sqlite3',
            'feedparser', 
            'requests',
            'beautifulsoup4',
            'openai'  # 或其他 LLM 客戶端
        ]
        
        missing_packages = []
        for package in required_packages:
            try:
                __import__(package)
            except ImportError:
                missing_packages.append(package)
        
        if missing_packages:
            print(f"⚠️  缺少套件: {', '.join(missing_packages)}")
            print("請執行: pip install -r requirements.txt")
    
    def _create_directories(self):
        """建立目錄結構"""
        print("📁 建立目錄結構...")
        
        directories = [
            DATA_ROOT,
            CONTENT_ROOT,
            RESULTS_ROOT / "projects",
            RESULTS_ROOT / "reports", 
            TEMP_ROOT,
            TEMP_ROOT / "error_logs"
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            print(f"   ✓ {directory}")
    
    def _initialize_database(self, force_recreate: bool):
        """初始化資料庫"""
        print("🗄️  初始化資料庫...")
        
        db_path = DATABASE_CONFIG['INDEX_DB_PATH']
        
        if force_recreate and db_path.exists():
            db_path.unlink()
            print("   舊資料庫已刪除")
        
        # 建立資料庫表格
        with sqlite3.connect(db_path) as conn:
            conn.executescript(self._get_database_schema())
            
            # 啟用 WAL 模式提升效能
            if DATABASE_CONFIG['ENABLE_WAL_MODE']:
                conn.execute("PRAGMA journal_mode=WAL")
            
            conn.execute("PRAGMA foreign_keys=ON")
        
        print(f"   ✓ 資料庫建立: {db_path}")
    
    def _get_database_schema(self) -> str:
        """獲取資料庫架構 SQL"""
        return """
        -- RSS 源表
        CREATE TABLE IF NOT EXISTS sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            xml_url TEXT UNIQUE NOT NULL,
            html_url TEXT,
            category TEXT,
            last_checked TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            active BOOLEAN DEFAULT TRUE
        );

        -- 文章索引表
        CREATE TABLE IF NOT EXISTS articles_index (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            lead TEXT,
            published TIMESTAMP,
            found_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            
            -- 檔案儲存索引
            content_file_path TEXT,
            content_hash TEXT UNIQUE,
            content_size INTEGER,
            
            -- 處理狀態追蹤
            stage1_processed BOOLEAN DEFAULT FALSE,
            stage1_result TEXT,
            stage1_confidence TEXT,
            stage1_processed_at TIMESTAMP,
            
            stage2_processed BOOLEAN DEFAULT FALSE,
            stage2_data_path TEXT,
            stage2_processed_at TIMESTAMP,
            
            FOREIGN KEY (source_id) REFERENCES sources(id)
        );

        -- 批次處理記錄
        CREATE TABLE IF NOT EXISTS processing_batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            stage INTEGER NOT NULL,
            batch_size INTEGER NOT NULL,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            articles_processed INTEGER DEFAULT 0,
            success_count INTEGER DEFAULT 0,
            error_count INTEGER DEFAULT 0,
            notes TEXT
        );

        -- 建立索引
        CREATE INDEX IF NOT EXISTS idx_articles_stage1_pending 
        ON articles_index(stage1_processed) WHERE stage1_processed = FALSE;

        CREATE INDEX IF NOT EXISTS idx_articles_stage2_candidates 
        ON articles_index(stage1_result, stage1_confidence) WHERE stage1_result = 'relevant';

        CREATE INDEX IF NOT EXISTS idx_articles_published ON articles_index(published DESC);
        CREATE INDEX IF NOT EXISTS idx_articles_content_hash ON articles_index(content_hash);
        CREATE INDEX IF NOT EXISTS idx_sources_active ON sources(active) WHERE active = TRUE;
        """
    
    def _import_rss_sources(self):
        """匯入 RSS 源"""
        print("📡 匯入 RSS 源...")
        
        opml_path = RAW_BASE_ROOT / "RAW.opml"
        if not opml_path.exists():
            print(f"   ⚠️  找不到 OPML 檔案: {opml_path}")
            print("   請確保 raw-base 目錄包含 RAW.opml 檔案")
            return
        
        # 使用 RSS 源管理器匯入
        from rss_sources import OPMLParser, RSSSourceManager
        
        source_manager = RSSSourceManager(str(DATABASE_CONFIG['INDEX_DB_PATH']))
        imported_count = source_manager.import_sources_from_opml()
        
        print(f"   ✓ 匯入 {imported_count} 個 RSS 源")
    
    def _validate_setup(self):
        """驗證設定完整性"""
        print("🔍 驗證設定...")
        
        # 檢查資料庫
        with sqlite3.connect(DATABASE_CONFIG['INDEX_DB_PATH']) as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM sources WHERE active = TRUE")
            active_sources = cursor.fetchone()[0]
            
            if active_sources == 0:
                raise SetupError("沒有找到啟用的 RSS 源")
            
            print(f"   ✓ {active_sources} 個 RSS 源就緒")
        
        # 檢查目錄權限
        test_file = TEMP_ROOT / "setup_test.txt"
        try:
            test_file.write_text("test")
            test_file.unlink()
            print("   ✓ 目錄權限正常")
        except Exception:
            raise SetupError("目錄權限不足")
    
    def _display_next_steps(self):
        """顯示下一步操作指引"""
        print("\\n📋 下一步操作:")
        print("   1. 執行 RSS 抓取: python -m scripts.fetch_rss")
        print("   2. 啟動互動式處理: python -m scripts.interactive_processor")
        print("   3. 或執行自動化處理: python -m scripts.auto_processor")
        print("\\n📖 詳細文檔: docs/specs/")
```

### 4. 部署腳本

```python
# deploy.py
import shutil
import subprocess
from pathlib import Path
from setup import SystemInitializer

class DeploymentManager:
    """部署管理器"""
    
    def __init__(self):
        self.initializer = SystemInitializer()
    
    def deploy_production(self):
        """生產環境部署"""
        print("🚀 生產環境部署...")
        
        # 1. 環境檢查
        self._check_production_requirements()
        
        # 2. 安裝依賴
        self._install_dependencies()
        
        # 3. 系統初始化
        self.initializer.run_setup()
        
        # 4. 設定排程任務 (可選)
        self._setup_cron_jobs()
        
        print("✅ 生產環境部署完成!")
    
    def _check_production_requirements(self):
        """檢查生產環境需求"""
        # 檢查系統資源
        import psutil
        
        # 記憶體檢查 (建議 4GB+)
        memory_gb = psutil.virtual_memory().total / (1024**3)
        if memory_gb < 4:
            print(f"⚠️  記憶體: {memory_gb:.1f}GB (建議 4GB+)")
        
        # 磁碟空間檢查 (建議 20GB+)
        disk_gb = psutil.disk_usage('.').free / (1024**3)
        if disk_gb < 20:
            print(f"⚠️  可用磁碟空間: {disk_gb:.1f}GB (建議 20GB+)")
    
    def _install_dependencies(self):
        """安裝相依套件"""
        print("📦 安裝相依套件...")
        
        requirements_file = Path("requirements.txt")
        if requirements_file.exists():
            subprocess.run([
                "pip", "install", "-r", str(requirements_file)
            ], check=True)
        
        print("   ✓ 相依套件安裝完成")
    
    def _setup_cron_jobs(self):
        """設定定時任務 (Linux/macOS)"""
        print("⏰ 設定定時任務...")
        
        # 這裡可以設定定時 RSS 抓取等任務
        # 實際實作取決於部署環境
        print("   ⚠️  請手動設定定時任務")

# 主要執行腳本
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 8 系統管理")
    parser.add_argument("action", choices=["setup", "deploy", "env-template"], 
                       help="執行動作")
    parser.add_argument("--force", action="store_true", 
                       help="強制重新建立")
    
    args = parser.parse_args()
    
    if args.action == "setup":
        initializer = SystemInitializer()
        initializer.run_setup(force_recreate=args.force)
    elif args.action == "deploy":
        deployer = DeploymentManager()
        deployer.deploy_production()
    elif args.action == "env-template":
        env_manager = EnvironmentManager()
        env_manager.create_env_template()
```

## 使用方式

### 初始設定
```bash
# 1. 建立環境變數範本
python setup.py env-template

# 2. 編輯 .env 檔案，填入 API 金鑰等設定
nano .env

# 3. 系統初始化
python setup.py setup

# 4. 驗證設定
python -c "from config import *; print('配置載入成功')"
```

### 生產部署
```bash
# 生產環境一鍵部署
python setup.py deploy

# 或分步驟部署
pip install -r requirements.txt
python setup.py setup
```

### 配置檔案範例

**requirements.txt**
```
feedparser>=6.0.10
requests>=2.31.0
beautifulsoup4>=4.12.0
openai>=1.0.0
sqlite3  # Python 內建
pathlib  # Python 內建
```

**.env 範例**
```env
# Phase 8 智能篩選系統配置
LLM_API_KEY=sk-your-openai-api-key-here
LLM_PROVIDER=openai
LLM_MODEL=gpt-4

# 批次處理設定
STAGE1_BATCH_SIZE=50
STAGE2_BATCH_SIZE=10

# 日誌等級
LOG_LEVEL=INFO

# WebFetch 支援 (可選)
WEBFETCH_ENABLED=false
```

---
**系統初始化完成後，即可開始使用 Phase 8 智能篩選系統！**