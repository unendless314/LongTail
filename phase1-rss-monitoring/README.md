# RSS Aggregator for Web3 (or 🥩 RAW for short)

**Phase 1: Automated Web3 Project Discovery System**

Bootstrapping your personal Web3 info hub from more than 600 RSS Feeds. Now enhanced with automated project detection and Mac mini deployment optimization.

![](./img/whyRSS.png)

## What is RSS or Reader Services?

RSS is a standard for contents feeds. Any website supporting this standard can be permissionless aggregated to RSS Reader Service or Apps.

"RSS to Reader" is just like "ERC-20 to Uniswap".

![](./img/whatRSS.png)

## 🚀 Quick Start (5-Minute Setup)

### Option 1: Automated Project Discovery (Recommended)
Perfect for Mac mini 24/7 operation:

```bash
# 1. Install dependencies
pip3 install -r requirements.txt

# 2. Initialize system (one-time setup)
python3 setup.py      # Auto-imports 600+ feeds

# 3. Start monitoring
python3 main.py       # Detect new Web3 projects
python3 web.py        # Start web interface

# 4. View results
open http://localhost:5001

# 5. prune results
- 預覽將被禁用項目:python3 scripts/prune_sources.py --dry-run
- 依預設門檻實際清理: python3 scripts/prune_sources.py
- 更激進地清 404 類: python3 scripts/prune_sources.py --perm-days 1 --perm-attempts 2
- 指定 DB 路徑: python3 scripts/prune_sources.py --db /path/to/rss.db
- 調整「臨時性錯誤」的清理門檻：觀察最近 3 天，若某來源在此期間「至少 2 次嘗試且全部是臨時錯誤，期間沒有成功/未修改/無新文章」，則將其軟禁用（把 sources.disabled 設為 1）。
python3 scripts/prune_sources.py --temp-days 3 --temp-attempts 2 

```

**✅ Current Status**: MVP v3.0 completed - Modular architecture with 191+ potential projects discovered

### Option 2: Traditional RSS Reader
1. [Download](https://github.com/chainfeeds/RSSAggregatorforWeb3/releases/latest/download/RAW.opml) the latest RAW.opml file
2. Choose your RSS reader ([NetNewsWire](https://netnewswire.com) recommended - free & open source)
3. Import OPML to your app/service
4. Manual reading and discovery

## 🆕 New Features (v3.0) - Modular Architecture

### HTML Content Optimization
- **Issue**: RSS feeds contain HTML tags that interfere with keyword detection
- **Solution**: BeautifulSoup4 intelligent cleaning, pure text analysis
- **Impact**: 30%+ improvement in project name extraction accuracy

### CSV Strategy System
```bash
# List available strategies
python3 scripts/switch_strategy.py list

# Switch to conservative strategy
RSS_STRATEGY=conservative python3 main.py

# Compare strategies
python3 scripts/switch_strategy.py compare balanced aggressive
```

### Testing & Debug
```bash
# Complete modular test suite
python3 scripts/tests/test_fetcher.py            # Fetcher module tests (13 cases)
python3 scripts/tests/test_storage.py            # Storage module tests (15 cases)
python3 scripts/tests/test_analysis.py           # Analysis logic tests

# Legacy tests (if available)
python3 scripts/tests/test_etag.py               # ETag optimization tests
python3 scripts/tests/test_dedup.py              # Content deduplication tests

# Environment-based debug (no config.py editing needed)
LOG_LEVEL=DEBUG python3 main.py                  # Enable detailed logging
RSS_STRATEGY=balanced python3 main.py            # Use specific strategy
tail -f logs/rss_monitor.log                     # Monitor processing

# Statistics and monitoring
python3 scripts/cli/etag_stats.py                # ETag usage efficiency
python3 scripts/cli/dedup_stats.py               # Deduplication effectiveness
```

### External Rules System
Project detection rules are now externalized for easy maintenance:

```
strategies/
├── conservative.csv         # Low-noise keyword strategy
├── balanced.csv            # Medium coverage strategy  
├── aggressive.csv          # High-recall strategy
├── project_patterns.json   # Project name extraction patterns
├── excluded_words.txt      # Generic terms to filter out
└── negative_keywords.txt   # Content exclusion filters
```

### Modular Architecture Benefits
- **Separation of Concerns**: Fetcher, Storage, and Analysis modules with clear interfaces
- **Comprehensive Testing**: 28+ test cases covering all major components with mocking and temporary databases
- **Error Handling**: Detailed error information collection for debugging and monitoring
- **Backward Compatibility**: All existing scripts and CLI tools continue to work unchanged
- **DRY_RUN Support**: Test operations without side effects

**Content Storage**: All article content (`articles.content`) stores cleaned plain text for consistent search and deduplication analysis.

**Mac Mini Advantages:**
- 🔄 24/7 automated monitoring
- 📊 Structured project detection
- 💾 Local SQLite database
- 🚀 <200MB RAM usage
- ⚡ 30-minute deployment

## How to find/add new feeds?

Medium, Github, Substack, Mirror, Ghost are natively support RSS.

For example,

- GitHub: Appending ".atom" to most links, e.g. https://github.com/bitcoin/bitcoin/releases.atom
- Substack: Appending "/feed" to link, e.g. https://0xsoros.substack.com/feed
- Mirror: Appending "/feed/atom" to link, e.g. https://ens.mirror.xyz/feed/atom
- Ghost: Appending "/rss" to link, e.g. https://fuel-labs.ghost.io/rss/
- Medium: Adding "/feed" after medium.com, e.g. https://medium.com/feed/anomanetwork

For other sites or sources, you can find many great tutorials from [ALL About RSS](https://github.com/AboutRSS/ALL-about-RSS) or [RSSHub](https://github.com/DIYgod/RSSHub).

## How many feeds I can find in 🥩 RAW?

You can find the full list [here](Full_List). Breakdown:

- Direct source from projects: 300+ Feeds
    - Including product announcements/updates from L1/L2 Chains, Web3 DApps, Developer Tools.
- GitHub updates: 120+ Feeds
    - Including code releases or smart contract upgrades from L1/L2 Chains, Web3 DApps, Developer Tools.
- Media/Curator/Aggregator: 10+ Feeds
    - Including press or content aggregator like CoinDesk, Messari.
- Newsletters: 10+ Feeds
    - Including weekly newsletters like Week in Ethereum, Bitcoin Optech.
- Research/VCs: 30+ Feeds
    - Indluding deep dive research or analysis contents from independent researchers or VCs.
- Others: 2 Feeds
    - Including forum, communities.


## Recommendation of RSS Aggregating Service
- ~~Google Reader~~
- [Inoreader](https://www.inoreader.com)
- [Feedbin](https://feedbin.com)
- [Feedly](https://feedly.com)
- [Feeder](https://feeder.co)

## Recommendation of App/Client
- [NetNewsWire](https://netnewswire.com) (Free!)
- [Planet](https://www.planetable.xyz) (Free!)
- [Thunderbird](https://www.thunderbird.net) (Free!)
- [An Otter RSS](https://anotterrss.com) (Free!)
- [Fluent Reader](https://hyliu.me/fluent-reader/) (Free!)
- [Feedbro](https://nodetics.com/feedbro/) (Free!)
- [Raven Reader](https://ravenreader.app/) (Free!)
- [Reeder](https://reederapp.com)
- [Big News](https://bignews.app)
- [News Explorer](https://betamagic.nl/products/newsexplorer.html)

## More Tutorials
- by [@lufeieth](https://twitter.com/lufeieth/status/1526966204723699712): https://cryptotimemachine.notion.site/Chainfeeds-RAW-opml-2022-5-18-ab0889dda6ca4d73abbefe98e9f51f49
- by [@zjavax](https://twitter.com/zjavax/status/1528553122703872000): https://www.youtube.com/watch?v=dabK4vLpQ9k
- by [@zlexdl](https://twitter.com/zlexdl/status/1528585260228694019): https://mirror.xyz/zlexdl.eth/7vAc_B_I8WdJ6Eiyp4nWgGX2lMtPKCifUI3wPEM0rTM

## Based on 🥩 RAW
- All-in-one Feed by [@RoCry](https://twitter.com/RoCry/status/1528045325969424384): https://github.com/roallop/feedcooker/releases/tag/latest
- Telegram Channel by [@Tweet_TgBot](https://twitter.com/Tweet_TgBot/status/1528411501127954432): [t.me/web3_rss](t.me/web3_rss)

## 🚨 Troubleshooting

**Q: Web interface can't access?**  
A: Port changed from 5000 → 5001 (avoid macOS AirPlay conflicts)

**Q: Inaccurate detection results?**  
A: Run `python3 scripts/tests/test_analysis.py` to verify analysis logic, or run full test suite:
```bash
# Test individual modules
python3 scripts/tests/test_fetcher.py    # RSS fetching logic
python3 scripts/tests/test_storage.py    # Storage and deduplication
python3 scripts/tests/test_analysis.py   # Detection algorithms
```

**Q: Want to see HTML cleaning effects?**  
A: Set DEBUG mode, check `logs/rss_monitor.log`

## Development Documentation

For developers implementing the automated system:
- **[CLAUDE.md](CLAUDE.md)** - Complete development setup and commands
- **[Task Board](kanban/docs/BOARD.md)** - Active development tasks and progress  
- **[Archive Docs](docs/archive/)** - Future reference documents

## Other Web3 related Feeds:
- 900+ Mirror Author by [@zlexdl](https://twitter.com/zlexdl/status/1526945751573536771): https://github.com/zlexdl/mirror
- PrimitivesFeed：https://github.com/PrimitivesLane/PrimitivesFeed
