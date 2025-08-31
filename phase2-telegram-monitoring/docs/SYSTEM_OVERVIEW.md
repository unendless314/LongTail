# System Architecture Overview - Phase 2 Telegram Monitor

## Tech Stack (復用 Phase 1 成功架構)

- **Environment**: Mac mini (24/7 operation)
- **Language**: Python 3 + telethon, sqlite3, flask, beautifulsoup4
- **Database**: SQLite (local, zero-config)
- **Services**: launchd (Mac native scheduling)
- **Management**: brew services
- **Testing**: unittest framework (復用 Phase 1)
- **Logging**: Advanced DEBUG mode (復用 Phase 1)

## Core Components (對標 Phase 1 模組化設計)

```
Telegram Monitor Architecture (基於 Phase 1 驗證架構)
├── main.py           # Pipeline coordinator (95% 復用)
├── fetcher.py        # Telegram message fetching (重新實現)
├── storage.py        # Message persistence & deduplication (90% 復用)
├── analysis.py       # 直接復用 Phase 1 analysis.py (100% 復用)
├── html_utils.py     # 直接復用 (處理 Telegram 富文本)
├── dedup_utils.py    # 直接復用 (消息去重)
├── db.py             # 直接復用 (統一數據庫連接)
├── config.py         # 適配 Telegram 配置 (70% 復用)
├── setup.py          # 數據庫初始化 (80% 復用)
├── web.py            # 直接復用 Flask 界面 (95% 復用)
├── scripts/          # 復用工具腳本和測試框架
│   ├── tests/        # 適配測試套件
│   │   ├── test_telegram_fetcher.py   # 新建
│   │   ├── test_message_storage.py    # 適配
│   │   └── test_analysis.py           # 直接復用
│   └── cli/          # 復用統計工具
├── data/telegram.db  # SQLite 數據庫
├── strategies/       # 直接復用外部規則文件 (CSV/JSON/TXT)
├── evaluation/       # 復用評估框架
├── templates/        # 復用 HTML 模板
└── logs/             # 復用日誌系統
```

## Data Flow (復用 Phase 1 管道架構)

```
channels.csv (頻道列表) → main.py (pipeline coordinator)
                          ↓
               fetcher.py (TelegramFetcher class)
                 ├── Telethon API integration
                 ├── Rate limiting & retry (復用 retry_utils.py)
                 └── Message formatting (復用 html_utils.py)
                      ↓
               storage.py (MessageStorage class)
                 ├── Content deduplication (復用 deduplicator.py)
                 ├── Keyword detection (復用 analysis.py)
                 └── Project extraction
                      ↓
               SQLite (復用 db.py unified connections)
                      ↓
               Health logging + web.py → localhost:5001
                      ↓
               Testing validation (復用 scripts/tests/) + Statistics (復用 scripts/cli/)
```

## External Rule System (完全復用 Phase 1)

```
strategies/
├── conservative.csv         # 直接復用 Phase 1
├── balanced.csv             # 直接復用 Phase 1
├── aggressive.csv           # 直接復用 Phase 1
├── project_patterns.json    # 直接復用 Phase 1
├── excluded_words.txt       # 直接復用 Phase 1
└── negative_keywords.txt    # 直接復用 Phase 1
```

## Database Schema (適配 Phase 1 設計)

### 表結構對照

```sql
-- Phase 1: sources → Phase 2: channels
-- Phase 1: articles → Phase 2: messages
-- Phase 1: potential_projects → Phase 2: potential_projects (完全相同)
```

## Configuration Management

### 頻道配置 (替代 OPML)

```csv
# channels.csv - 替代 Phase 1 的 RAW.opml
channel_username,display_name,category
cryptonews,Crypto News Official,news
binanceannouncements,Binance Announcements,exchange
```

### 環境配置

```bash
# 復用 Phase 1 的環境變數模式
export LOG_LEVEL=DEBUG
export TELEGRAM_STRATEGY=balanced
export TELEGRAM_API_ID=your_api_id
export TELEGRAM_API_HASH=your_api_hash
```

## Development Principles (繼承 Phase 1)

1. **Mac Native** - 復用 launchd, brew, Console.app
2. **SQLite First** - 繼承 Phase 1 的輕量級策略
3. **Simple Deploy** - 30min setup vs Docker complexity  
4. **Resource Light** - <200MB RAM target (與 Phase 1 相同)
5. **Code Reuse** - 80%+ 代碼直接復用，最小化重複開發

## Telegram-Specific Adaptations

### API Integration
- **Telethon**: 替代 feedparser，處理 Telegram API
- **Session Management**: 持久化認證會話
- **Rate Limiting**: 遵守 Telegram API 限制

### Message Processing
- **Rich Content**: 處理文字、圖片、視頻、文檔
- **Metadata**: 提取發送者、時間、轉發信息
- **Incremental Fetch**: 基於 message_id 增量抓取

## Testing Framework (復用 Phase 1)

- **Location**: scripts/tests/
- **Coverage**: TelegramFetcher (新建), MessageStorage (適配), Analysis logic (直接復用)
- **Execution**: 復用 Phase 1 的測試架構和模式
- **Value**: 確保代碼復用的正確性

## Port Configuration (繼承 Phase 1)

- **Web Interface**: http://localhost:5001 (與 Phase 1 相同)
- **Database**: data/telegram.db (對應 data/rss.db)

## Migration Strategy

### Phase 2.1: 快速克隆 (3-5 天)
1. 複製 Phase 1 核心文件
2. 創建基本目錄結構
3. 適配基礎配置

### Phase 2.2: 核心適配 (5-7 天)
1. 實現 TelegramFetcher
2. 適配 MessageStorage
3. 保持其他模組不變

### Phase 2.3: 驗證完善 (2-3 天)
1. 適配測試框架
2. 驗證端到端流程
3. 性能調優

---

**設計哲學**: 此系統設計優先考慮**快速交付**和**風險控制**，通過最大化復用 Phase 1 的驗證代碼，實現 2 週內的 MVP 交付目標。核心創新在於數據源的替換，而非架構的重新設計。