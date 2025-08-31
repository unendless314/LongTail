# Phase 2: Telegram 監控系統 - 技術規格文檔

## 概述

獨立的 Telegram 頻道監控系統，專注於優化 Telegram 數據抓取和處理。核心策略是**復用 Phase 1 代碼模板**，但採用最適合 Telegram 的數據結構和處理邏輯。整合工作由 Phase 6 負責。

## 系統架構

### 代碼模板復用策略

| 組件 | Phase 1 模板 | Phase 2 適配 | 復用方式 |
|------|-------------|-------------|----------|
| `main.py` | 管道協調器架構 | 適配 Telegram 抓取流程 | 複製結構，修改邏輯 |
| `fetcher.py` | 抓取器模式 | TelegramFetcher 類 | 重新實現，保持接口 |
| `storage.py` | 存儲器模式 | MessageStorage 類 | 複製模式，適配 schema |
| `analysis.py` | 分析邏輯 | 適配 Telegram 文字格式 | 直接復用 |
| `html_utils.py` | 文字清理 | Telegram 富文本清理 | 直接復用 |
| `dedup_utils.py` | 去重邏輯 | Telegram 消息去重 | 直接復用 |
| `db.py` | 數據庫連接 | SQLite 連接管理 | 直接復用 |
| `config.py` | 配置架構 | Telegram API 配置 | 複製模式，新增設定 |
| `web.py` | Web 界面架構 | Telegram 消息展示 | 複製結構，適配數據 |
| `setup.py` | 初始化流程 | Telegram 數據表初始化 | 複製流程，新設計 schema |

## 數據庫設計

### 獨立 Telegram 數據庫設計

#### **設計原則：Telegram-First，不削足適履**

```sql
-- Telegram 頻道監控表
CREATE TABLE telegram_channels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,          -- @channelname  
    title TEXT,                             -- 頻道顯示名稱
    channel_id BIGINT UNIQUE,               -- Telegram 內部 ID
    last_checked TIMESTAMP,
    last_message_id BIGINT DEFAULT 0,       -- 增量抓取用
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- 監控狀態
    is_active BOOLEAN DEFAULT 1,
    fetch_status TEXT DEFAULT 'unknown',
    error_count INTEGER DEFAULT 0
);

-- Telegram 消息表（結構與 RSS articles 完全不同）
CREATE TABLE telegram_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_id INTEGER NOT NULL,
    telegram_message_id BIGINT NOT NULL,    -- Telegram 原始消息 ID
    
    -- 消息內容（可能為 NULL）
    text_content TEXT,                      -- message.message
    
    -- 媒體信息
    has_media BOOLEAN DEFAULT 0,
    media_type TEXT,                        -- photo, video, document, sticker, etc.
    
    -- 元數據
    date_posted TIMESTAMP,                  -- message.date
    views INTEGER DEFAULT 0,                -- message.views（如果可用）
    
    -- 發送者信息（可能匿名）
    sender_id BIGINT,                       -- message.from_id
    sender_type TEXT,                       -- user/channel/anonymous
    
    -- 轉發和回覆信息
    is_forwarded BOOLEAN DEFAULT 0,
    forwarded_from_channel TEXT,
    is_reply BOOLEAN DEFAULT 0,
    reply_to_message_id BIGINT,
    
    -- 系統字段
    found_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    content_hash TEXT,                      -- 用於去重
    
    FOREIGN KEY (channel_id) REFERENCES telegram_channels(id),
    UNIQUE(channel_id, telegram_message_id)
);

-- 潛在項目表（適配 Telegram 消息）
CREATE TABLE telegram_potential_projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id INTEGER NOT NULL,            -- 指向 telegram_messages
    project_name TEXT,
    keywords_matched TEXT NOT NULL,
    confidence TEXT CHECK(confidence IN ('high', 'medium', 'low')) NOT NULL,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Telegram 特有字段
    extracted_urls TEXT,                    -- JSON array of URLs found
    contract_addresses TEXT,                -- JSON array of contract addresses
    mentions TEXT,                          -- JSON array of @mentions
    hashtags TEXT,                          -- JSON array of #hashtags
    
    FOREIGN KEY (message_id) REFERENCES telegram_messages(id)
);
```

#### **獨立系統設計**

Phase 2 作為獨立系統運行，專注於：
- 最佳化 Telegram 數據結構
- 原生 Telegram 功能支持（媒體、轉發、回覆）
- 高效 Telegram API 使用模式

**整合工作留給 Phase 6 處理**

### 索引設計

```sql
-- 基礎性能索引
CREATE INDEX idx_telegram_messages_date ON telegram_messages(date_posted DESC);
CREATE INDEX idx_telegram_messages_channel_id ON telegram_messages(channel_id);
CREATE INDEX idx_telegram_messages_content_hash ON telegram_messages(content_hash);
CREATE INDEX idx_telegram_channels_username ON telegram_channels(username);
CREATE INDEX idx_telegram_channels_active ON telegram_channels(is_active);

-- 增量抓取索引
CREATE INDEX idx_telegram_channels_last_message ON telegram_channels(last_message_id);
CREATE INDEX idx_telegram_messages_channel_message ON telegram_messages(channel_id, telegram_message_id);

-- Telegram 特有索引
CREATE INDEX idx_telegram_messages_has_media ON telegram_messages(has_media);
CREATE INDEX idx_telegram_messages_forwarded ON telegram_messages(is_forwarded);
```

## API 整合

### Telegram API 選擇：Telethon

**選擇原因**：
- 成熟穩定，文檔完整
- 支援 User Account 和 Bot API
- 異步支援，性能優秀
- 豐富的錯誤處理機制

### 認證配置

```python
# config.py 新增配置
# Telegram API 配置
TELEGRAM_API_ID = os.environ.get('TELEGRAM_API_ID')
TELEGRAM_API_HASH = os.environ.get('TELEGRAM_API_HASH')  
TELEGRAM_PHONE = os.environ.get('TELEGRAM_PHONE')
TELEGRAM_SESSION_FILE = "data/telegram_session.session"

# 抓取設置
TELEGRAM_BATCH_SIZE = int(os.environ.get('TELEGRAM_BATCH_SIZE', '100'))
TELEGRAM_SLEEP_BETWEEN_CHANNELS = float(os.environ.get('TELEGRAM_SLEEP_BETWEEN_CHANNELS', '2'))
MAX_MESSAGES_PER_CHANNEL = int(os.environ.get('MAX_MESSAGES_PER_CHANNEL', '50'))
```

## 核心模組實現

### 1. TelegramFetcher (模板來源：RSSFetcher)

```python
class TelegramFetcher:
    """Telegram 消息抓取器，對應 Phase 1 的 RSSFetcher"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.client = None
        
    async def initialize_client(self):
        """初始化 Telethon 客戶端"""
        
    async def fetch_channel_messages(self, channel_username: str, limit: int = 50):
        """抓取頻道消息，對應 fetch_feed()"""
        
    async def get_channel_info(self, channel_username: str):
        """獲取頻道基本信息"""
        
    def is_channel_accessible(self, channel_username: str) -> bool:
        """檢查頻道是否可訪問，對應 is_feed_not_modified()"""
```

### 2. MessageStorage (模板來源：ArticleStorage)

```python
class MessageStorage:
    """消息存儲管理器，適配自 Phase 1 的 ArticleStorage"""
    
    def save_message(self, conn, channel_id: int, message_data: dict) -> bool:
        """保存消息到數據庫，適配 save_article()"""
        
    def get_channels(self, conn) -> List[Dict]:
        """獲取頻道列表，對應 get_sources()"""
        
    def update_channel_last_message(self, conn, channel_id: int, message_id: int):
        """更新頻道最後消息ID，對應 update_source_check_time()"""
```

### 3. 直接復用的模組

- **analysis.py**: 直接複製，適配輸入格式（message.text 而非 article.title + summary）
- **html_utils.py**: 直接複製，處理 Telegram 富文本格式
- **dedup_utils.py**: 直接複製，基於消息內容哈希去重
- **db.py**: 直接複製，統一數據庫連接管理

## 配置管理

### 頻道列表文件 (替代 OPML)

```csv
# channels.csv - Telegram 頻道列表
channel_username,display_name,category
cryptonews,Crypto News Official,news
binanceannouncements,Binance Announcements,exchange  
coindesk,CoinDesk,media
ethereumorg,Ethereum Foundation,project
```

### 策略文件複用

```
strategies/
├── conservative.csv     # 直接復用 Phase 1
├── balanced.csv         # 直接復用 Phase 1  
├── aggressive.csv       # 直接復用 Phase 1
├── project_patterns.json   # 直接復用 Phase 1
├── excluded_words.txt   # 直接復用 Phase 1
└── negative_keywords.txt   # 直接復用 Phase 1
```

## Web 界面適配

### 路由映射

| Phase 1 路由 | Phase 2 路由 | 修改內容 |
|-------------|-------------|----------|
| `/` | `/` | 標題改為 "Telegram Monitor" |
| `/articles` | `/messages` | 文章列表 → 消息列表 |
| `/projects` | `/projects` | 完全相同 |
| `/sources` | `/channels` | RSS源 → Telegram頻道 |

### 模板適配

```html
<!-- messages.html - 適配自 articles.html -->
<h2>Telegram 消息列表</h2>
<table>
    <tr>
        <th>頻道</th>          <!-- 原：RSS源 -->
        <th>消息內容</th>        <!-- 原：文章標題 -->
        <th>發送者</th>          <!-- 新增 -->
        <th>發布時間</th>
        <th>項目匹配</th>
    </tr>
</table>
```

## 部署和運行

### 環境準備

```bash
# 1. 安裝依賴
pip install -r requirements.txt

# 2. Telegram API 認證
export TELEGRAM_API_ID="your_api_id"
export TELEGRAM_API_HASH="your_api_hash"  
export TELEGRAM_PHONE="your_phone_number"

# 3. 初始化數據庫
python3 setup.py

# 4. 運行監控
python3 main.py

# 5. Web 界面
python3 web.py  # localhost:5002
```

### 監控和日誌

- 複用 Phase 1 的日誌架構和格式
- 獨立的 `data/telegram.db` 數據庫
- 相同的錯誤處理和重試機制

## 測試策略

### 測試文件對照

```
scripts/tests/
├── test_telegram_fetcher.py  # 新建，對應 test_fetcher.py
├── test_message_storage.py   # 適配 test_storage.py
├── test_analysis.py          # 直接復用
└── test_dedup.py            # 直接復用
```

### 測試覆蓋範圍

1. **Telegram 連接測試**：API 認證、頻道訪問
2. **消息抓取測試**：批次抓取、增量更新
3. **存儲測試**：消息保存、去重驗證
4. **分析測試**：關鍵詞檢測、項目識別

## 性能考慮

### API 限制管理

- **Telegram API 限制**：每秒 30 請求
- **批次處理**：每次抓取 100 條消息
- **錯誤重試**：複用 Phase 1 的重試機制

### 資源使用

- **內存目標**：< 200MB (與 Phase 1 相同)
- **存儲估算**：每月約 100MB 數據
- **CPU 使用**：低負載，適合 24/7 運行

## 風險緩解

### 技術風險

1. **API 封號**：使用合理的請求頻率，實現錯誤處理
2. **數據質量**：複用 Phase 1 驗證過的過濾邏輯
3. **連接穩定**：實現自動重連和會話恢復

### 開發風險

1. **模板適配困難**：逐模組測試，確保 Telegram 數據正確處理
2. **API 變化**：關注 Telethon 更新，做好版本控制

## 交付標準

### 最小可行產品 (MVP)

- ✅ 成功連接 Telegram API
- ✅ 監控至少 5 個頻道  
- ✅ 實現消息抓取和存儲
- ✅ 基礎項目識別功能
- ✅ 簡單 Web 界面展示

### 完整功能

- ✅ 監控 15-20 個頻道
- ✅ 完整的 Telegram 消息管理界面
- ✅ CSV/JSON 導出功能
- ✅ 獨立運行，等待 Phase 6 整合

---

**設計原則**：此系統專注於 Telegram 數據的最佳捕獲和處理，不考慮與其他系統的兼容性。整合工作完全交由 Phase 6 處理，確保每個系統都能發揮最佳性能。