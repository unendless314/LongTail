# 配置管理與部署

## 模組職責
提供統一的 .env 配置管理、System Prompts 管理、環境設定、部署腳本和系統初始化功能。

## 模組布局（Phase 8 無悔優化後）

- `config.py`: 薄殼入口（保留對外介面與 CLI）
  - 匯出：`Config`, `ConfigError`, `get_config()`, `setup_api_keys()`, `config` 全域實例
  - CLI：`--init`、`--setup`、`--check`
- `config_pkg/core.py`: 核心（.env 解析、驗證、分組 getters、原子化熱重載）
- `config_pkg/cli_tools.py`: CLI 互動工具（API key 設定、初始化、狀態檢查）
- `src/utils/config_loader.py`: 建議使用的載入器；新增 `reload_config()` 便利函數

相容性：既有 `from config import ...` 與 CLI 指令不變。

## 核心配置

### 1. .env 配置系統

完全基於環境變數的配置管理，支援 60+ 個可配置參數；核心特性：
- 原子化熱重載：`Config.reload()` 驗證通過才套用，失敗不污染現況
- 常數中心化：`ENV_KEYS`/`DEFAULTS` 統一管理鍵名與預設值
- 分組讀取：`get_llm_config/get_rss_config/...` 一致輸出
- 友善驗證：明確錯誤聚合、範圍/型別檢查

```python
# 推薦用法（避免路徑相依）：
from utils.config_loader import get_config, reload_config

cfg = get_config()
llm = cfg.get_llm_config('openai')
rss = cfg.get_rss_config()

# 修改 .env 後
reload_ok = reload_config()  # 原子化套用，失敗則維持原值
```

### 2. 配置參數分類

#### API Keys
```bash
OPENAI_API_KEY=sk-your-openai-api-key-here
CLAUDE_API_KEY=your-claude-api-key-here
```

#### LLM 設定
```bash
# OpenAI 設定（預設見 .env.sample）
OPENAI_MODEL=gpt-4o-mini
OPENAI_MAX_TOKENS=200
OPENAI_TEMPERATURE=1.0
OPENAI_RATE_LIMIT=60

# Claude 設定  
CLAUDE_MODEL=claude-3-haiku-20240307
CLAUDE_MAX_TOKENS=200
CLAUDE_TEMPERATURE=0.1
CLAUDE_RATE_LIMIT=60
```

#### RSS 抓取設定
```bash
RSS_REQUEST_TIMEOUT=30                      # RSS請求超時秒數
RSS_REQUEST_DELAY=1                         # 請求間隔秒數，避免被封鎖
RSS_MAX_RETRIES=3                           # RSS請求失敗重試次數
RSS_BACKOFF_BASE=2                          # 重試時的指數退避基數
RSS_MAX_ERRORS=10                           # 批次處理最大容許錯誤數
RSS_USER_AGENT=Phase8-RSS-Fetcher/1.0      # 請求時的User-Agent
RSS_PROGRESS_INTERVAL=10                    # 每處理N個源報告一次進度
RSS_UPDATE_HOURS=24                         # 多少小時後重新抓取源
RSS_TIME_ESTIMATE_FACTOR=3                  # 預估時間係數（每個源N秒）
RSS_TITLE_MAX_LENGTH=500                    # 標題最大長度
RSS_LEAD_MAX_LENGTH=1000                    # 摘要最大長度
```

#### 處理配置
```bash
# Stage 1 - 標題級快速篩選
STAGE1_BATCH_SIZE=50                        # 每批處理文章數
STAGE1_MAX_RETRIES=1                        # 失敗重試次數
STAGE1_TIMEOUT_SECONDS=120                  # 請求超時

# Stage 2 - 深度內容分析  
STAGE2_BATCH_SIZE=10                        # 較小批次，因為使用更多tokens
STAGE2_MAX_RETRIES=2                        # 更多重試，因為分析成本較高
STAGE2_TIMEOUT_SECONDS=300                  # 更長超時，需要抓取完整內容
```

#### System Prompts 設定
```bash
STAGE1_SYSTEM_PROMPT_FILE=prompts/stage1_system.txt
STAGE2_SYSTEM_PROMPT_FILE=prompts/stage2_system.txt
```

#### 存儲配置
```bash
DATABASE_PATH=data/index.db                 # SQLite資料庫路徑
CONTENT_BASE_PATH=data/content               # 文章內容存放目錄
RESULTS_PATH=data/results                   # 處理結果存放目錄
BACKUP_ENABLED=true                         # 是否啟用自動JSON備份
```

#### 安全設定
```bash
HIDE_API_KEYS_IN_LOGS=true                  # 在日誌中隱藏API keys
TOKEN_USAGE_ALERTS_ENABLED=true             # 啟用token使用量監控
DAILY_TOKEN_LIMIT=100000                    # 每日token使用上限
DAILY_COST_LIMIT_USD=10.0                   # 每日成本上限(美元)
```

### 3. System Prompts 管理

#### 目錄結構
```
prompts/
├── stage1_system.txt        # Stage1 實際提示詞
├── stage2_system.txt        # Stage2 實際提示詞
├── stage1_example.txt       # Stage1 撰寫範例和指導
└── stage2_example.txt       # Stage2 撰寫範例和指導
```

#### Prompt 載入邏輯
```python
def _load_system_prompt(self, custom_prompt: str = "") -> str:
    """
    載入系統提示詞，支援配置檔案和 fallback
    
    優先順序：
    1. 直接傳入的自訂提示詞（最高優先級）
    2. 從 .env 指定的檔案讀取
    3. 硬編碼的預設值（fallback 保底）
    """
    if custom_prompt:
        return custom_prompt
    
    try:
        config = get_config()
        prompt_config = config.get_prompt_config()
        prompt_file = prompt_config['stage1_prompt_file']
        
        # 使用配置系統載入提示詞
        loaded_prompt = config.load_system_prompt(prompt_file, default_prompt)
        return loaded_prompt
        
    except ConfigError:
        # 配置載入失敗時的 fallback
        return self._get_hardcoded_default_prompt()
```

### 4. 配置管理工具

#### 命令列介面
```bash
python3 config.py --init     # 從 .env.sample 建立 .env
python3 config.py --setup    # 互動式設定 API keys
python3 config.py --check    # 檢查與驗證配置
```

#### 使用方式
```bash
# 初始化配置檔案
python3 config.py --init

# 互動式 API key 設定
python3 config.py --setup

# 檢查配置狀態
python3 config.py --check
```

### 5. 系統初始化

#### 自動化設定流程
```python
class SystemInitializer:
    """系統初始化管理器"""
    
    def run_setup(self):
        """執行完整系統設定"""
        print("🚀 Phase 8 智能篩選系統初始化...")
        
        # 1. 配置檢查和初始化
        self._initialize_config()
        
        # 2. 建立目錄結構
        self._create_directories()
        
        # 3. 初始化資料庫
        self._initialize_database()
        
        # 4. 匯入 RSS 源
        self._import_rss_sources()
        
        # 5. 驗證 System Prompts
        self._validate_prompts()
        
        print("✅ 系統初始化完成!")
    
    def _initialize_config(self):
        """初始化配置"""
        if not Path(".env").exists():
            if Path(".env.sample").exists():
                shutil.copy(".env.sample", ".env")
                print("📋 已從 .env.sample 創建 .env")
            else:
                raise SetupError("找不到 .env.sample 檔案")
        
        # 驗證配置
        try:
            config = get_config()
            print("✓ 配置驗證通過")
        except ConfigError as e:
            print(f"❌ 配置錯誤: {e}")
            raise
    
    def _validate_prompts(self):
        """驗證 System Prompts"""
        config = get_config()
        prompt_config = config.get_prompt_config()
        
        for stage, file_path in prompt_config.items():
            if Path(file_path).exists():
                print(f"✓ {stage}: {file_path}")
            else:
                print(f"⚠️  {stage}: {file_path} (將使用預設值)")
```

### 6. 部署配置

#### 生產環境檢查清單
```python
def validate_production_config():
    """生產環境配置驗證"""
    checks = [
        ("API Keys", lambda: check_api_keys()),
        ("資料庫權限", lambda: check_database_permissions()),
        ("磁碟空間", lambda: check_disk_space()),
        ("記憶體", lambda: check_memory()),
        ("System Prompts", lambda: check_prompts()),
        ("網路連線", lambda: check_network())
    ]
    
    for name, check_func in checks:
        try:
            check_func()
            print(f"✓ {name}")
        except Exception as e:
            print(f"❌ {name}: {e}")
```

#### Docker 部署支援
```dockerfile
# Dockerfile 範例
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# 配置檔案處理
RUN cp .env.sample .env.docker
ENV CONFIG_FILE=/app/.env.docker

# 初始化
RUN python3 config.py --init
RUN python3 scripts/init_database.py

CMD ["python3", "cli.py"]
```

## 配置最佳實踐

### 1. 安全性
- ✅ 所有敏感資訊使用 .env，不進版本控制
- ✅ API keys 在日誌中自動隱藏
- ✅ 檔案權限控制：`chmod 600 .env`
- ✅ 成本限制和用量監控

### 2. 可維護性  
- ✅ 單一配置來源（.env）
- ✅ 常數中心化（`ENV_KEYS/DEFAULTS`）避免預設值漂移
- ✅ 原子化熱重載（`reload_config()`）安全套用變更
- ✅ 配置驗證與清楚錯誤訊息
- ✅ 向後兼容的 CLI 與介面

### 3. 用戶體驗
- ✅ 自動初始化和範本複製
- ✅ 互動式配置設定
- ✅ 清楚的錯誤訊息和修復建議
- ✅ 配置狀態檢查工具

### 4. 開發友好
- ✅ 本地開發配置與生產分離
- ✅ 測試環境配置支援
- ✅ 配置變更的版本追蹤
- ✅ 完整的文檔和範例

---

**新的配置系統提供了完全的靈活性，同時保持了用戶友好性和系統穩定性！**
