#!/usr/bin/env python3
"""
RSS 監控系統 - 配置文件
根據 MVP_SPEC.md 提供簡單配置選項
支援 CSV 策略配置系統 v2.0
"""

import os
import csv
import logging
from pathlib import Path

# 設置配置專用的日誌器
config_logger = logging.getLogger('config')

# 數據庫設置
DB_PATH = "data/rss.db"

# RSS 抓取設置
RSS_TIMEOUT = 15  # 每個 RSS 源的超時時間（秒）
MAX_ARTICLES_PER_SOURCE = 10  # 每次抓取每個源的最大文章數
SLEEP_BETWEEN_SOURCES = 1  # 源之間的休眠時間（秒）

# 重試機制設置
RETRY_ENABLED = True  # 是否啟用重試機制
RETRY_MAX_ATTEMPTS = int(os.environ.get('RETRY_MAX_ATTEMPTS', '3'))  # 最大重試次數
RETRY_INITIAL_DELAY = float(os.environ.get('RETRY_INITIAL_DELAY', '1.0'))  # 初始延遲（秒）
RETRY_BACKOFF_FACTOR = float(os.environ.get('RETRY_BACKOFF_FACTOR', '2.0'))  # 退避係數
RETRY_MAX_DELAY = float(os.environ.get('RETRY_MAX_DELAY', '30.0'))  # 最大延遲（秒）
RETRY_JITTER = os.environ.get('RETRY_JITTER', 'True').lower() == 'true'  # 是否添加隨機抖動

# ETag條件抓取設置
ETAG_ENABLED = os.environ.get('ETAG_ENABLED', 'True').lower() == 'true'  # 是否啟用ETag優化
ETAG_STATS_INTERVAL = int(os.environ.get('ETAG_STATS_INTERVAL', '100'))  # 每處理多少個源輸出一次ETag統計

# 內容去重設置
DEDUP_ENABLED = os.environ.get('DEDUP_ENABLED', 'True').lower() == 'true'  # 是否啟用內容去重
DEDUP_LOG_INTERVAL = int(os.environ.get('DEDUP_LOG_INTERVAL', '50'))  # 每處理多少篇文章輸出一次去重統計

# User-Agent 設置（避免被網站阻擋）
USER_AGENT = "RSS Monitor Bot 1.0 (Web3 Project Discovery)"

# 策略配置設置 v2.0
STRATEGY_NAME = os.environ.get('RSS_STRATEGY', 'strict')  # 可通過環境變數切換
STRATEGIES_DIR = "strategies"

# 關鍵字檢測設置 - 來自 MVP_SPEC.md
HIGH_KEYWORDS = [
    'mainnet launch', 'token launch', 'airdrop', 
    'new project', 'introducing', 'announcing',
    'initial dex offering', 'ido', 'ico', 'initial coin offering',
    'genesis', 'launch', 'debut', 'unveil'
]

MEDIUM_KEYWORDS = [
    'testnet', 'beta', 'alpha', 'coming soon',
    'partnership', 'integration', 'collaboration',
    'roadmap', 'development', 'building', 'protocol',
    'defi', 'nft', 'dao', 'gamefi', 'metaverse'
]

LOW_KEYWORDS = [
    'update', 'upgrade', 'improvement', 'enhancement',
    'feature', 'release', 'version', 'announcement'
]

def load_strategy_from_csv(strategy_name):
    """
    從 CSV 文件載入策略配置
    返回 (high_keywords, medium_keywords, low_keywords) 元組
    """
    csv_path = Path(STRATEGIES_DIR) / f"{strategy_name}.csv"
    
    if not csv_path.exists():
        config_logger.warning(f"CSV 策略檔案不存在: {csv_path}, 使用預設硬編碼配置")
        return HIGH_KEYWORDS, MEDIUM_KEYWORDS, LOW_KEYWORDS
    
    try:
        high_keywords = []
        medium_keywords = []
        low_keywords = []
        
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                keyword = row['keyword'].strip()
                confidence = row['confidence'].strip().lower()
                
                if confidence == 'high':
                    high_keywords.append(keyword)
                elif confidence == 'medium':
                    medium_keywords.append(keyword)
                elif confidence == 'low':
                    low_keywords.append(keyword)
        
        config_logger.info(f"成功載入 CSV 策略: {strategy_name}")
        config_logger.info(f"高信心: {len(high_keywords)}, 中信心: {len(medium_keywords)}, 低信心: {len(low_keywords)}")
        
        return high_keywords, medium_keywords, low_keywords
        
    except Exception as e:
        config_logger.error(f"載入 CSV 策略失敗: {e}")
        config_logger.info("使用預設硬編碼配置")
        return HIGH_KEYWORDS, MEDIUM_KEYWORDS, LOW_KEYWORDS

# 載入當前策略配置
CURRENT_HIGH_KEYWORDS, CURRENT_MEDIUM_KEYWORDS, CURRENT_LOW_KEYWORDS = load_strategy_from_csv(STRATEGY_NAME)

# 項目名提取的正規表達式模式（優化版本）
PROJECT_NAME_PATTERNS = [
    # 高置信度模式（明確項目指標）
    {
        'pattern': r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:Protocol|Network|Token|Coin|DAO|DeFi|Chain|Finance|Labs|Foundation)\b',
        'score': 10,
        'type': 'branded'
    },
    {
        # 單詞 CamelCase + 品牌上下文（例如 LiquidityPool Protocol）
        'pattern': r'\b([A-Z][a-z]+(?:[A-Z][a-z]+)+)\b\s+(?:Protocol|Network|Token|Coin|DAO|DeFi|Chain|Finance|Labs|Foundation)\b',
        'score': 9,
        'type': 'camel_branded'
    },
    {
        'pattern': r'\$([A-Z][A-Z0-9]{1,8})\b',  # $TOKEN (更嚴格)
        'score': 9,
        'type': 'ticker'
    },
    {
        # 擴充動詞變體（introduce/ing/ed, announce/ing/ed, launch/ing/ed）
        'pattern': r'(?:introduc(?:e|ing|ed)|announc(?:e|ing|ed)|launch(?:ing|ed)?)\s+"([A-Z][a-zA-Z\s]{2,25})"',  # Introducing "Project"
        'score': 8,
        'type': 'quoted_launch'
    },
    {
        # 無引號 CamelCase，位於啟動動詞之後（Introducing FooBar）
        'pattern': r'(?:introduc(?:e|ing|ed)|announc(?:e|ing|ed)|launch(?:ing|ed)?)\s+([A-Z][a-z]+(?:[A-Z][a-z]+)+)\b',
        'score': 7,
        'type': 'camel_launch'
    },
    {
        'pattern': r'"([A-Z][a-zA-Z\s]{2,25})"\s+(?:Protocol|Network|Token|Coin|DAO|DeFi|Chain|Finance|Labs|Foundation)\b',  # "Project Name" Protocol
        'score': 9,
        'type': 'quoted_branded'
    },
    
    # 中置信度模式
    {
        'pattern': r'\b([A-Z][A-Z]{1,7})\s+(?:token|coin)\b',  # ALGO token
        'score': 7,
        'type': 'token_ref'
    },
    {
        'pattern': r'\b([A-Z][a-z]{2,15})\s+(?:mainnet|testnet|beta)\b',  # Ethereum mainnet
        'score': 6,
        'type': 'network_ref'
    },
    {
        'pattern': r'(?:project|platform|protocol)\s+"([A-Z][a-zA-Z\s]{2,20})"',  # project "Name"
        'score': 6,
        'type': 'project_quote'
    },
    
    # 低置信度模式（需要額外驗證）
    {
        'pattern': r'\b([A-Z][a-zA-Z]{2,15})\s+(?:airdrop|launch|debut)\b',
        'score': 4,
        'type': 'action_context'
    },
    {
        'pattern': r'"([A-Z][a-zA-Z\s]{2,20})"',  # 一般引用
        'score': 3,
        'type': 'generic_quote'
    }
]

# 大幅擴展的排除詞清單（避免誤判）
EXCLUDED_WORDS = {
    # 基本詞彙
    'THE', 'AND', 'FOR', 'YOU', 'ARE', 'NOT', 'CAN', 'WITH', 'FROM', 'THEY',
    'HAVE', 'THIS', 'WILL', 'BUT', 'ALL', 'ANY', 'NEW', 'GET', 'USE', 'WAY',
    'MANY', 'FIRST', 'ALSO', 'AFTER', 'BACK', 'OTHER', 'WORK', 'LIFE', 'ONLY',
    
    # 社交媒體和平台
    'BLOG', 'MEDIUM', 'TWITTER', 'DISCORD', 'TELEGRAM', 'UPDATE', 'NEWS',
    'YOUTUBE', 'REDDIT', 'GITHUB', 'LINKEDIN', 'FACEBOOK', 'INSTAGRAM',
    
    # HTML 屬性和技術詞彙
    'NOFOLLOW', 'NOOPENER', 'NOREFERRER', 'TARGET', 'HREF', 'CLASS', 'DIV',
    'SPAN', 'HTML', 'CSS', 'JAVASCRIPT', 'JSON', 'XML', 'API', 'HTTP', 'HTTPS',
    
    # 常見形容詞和副詞
    'GREAT', 'GOOD', 'BEST', 'BETTER', 'LATEST', 'RECENT', 'CURRENT', 'NEXT',
    'PREVIOUS', 'LAST', 'FINAL', 'INITIAL', 'ORIGINAL', 'SPECIAL', 'UNIQUE',
    
    # 時間詞彙
    'TODAY', 'YESTERDAY', 'TOMORROW', 'WEEK', 'MONTH', 'YEAR', 'TIME', 'DATE',
    'MORNING', 'AFTERNOON', 'EVENING', 'NIGHT', 'DAILY', 'WEEKLY', 'MONTHLY',
    
    # 通用動詞
    'MAKE', 'TAKE', 'GIVE', 'FIND', 'KNOW', 'THINK', 'SEE', 'COME', 'WANT',
    'LOOK', 'RIGHT', 'MOVE', 'TURN', 'PLAY', 'SHOW', 'TELL', 'ASK', 'NEED',
    
    # 區塊鏈常見但非項目名的詞
    'BLOCKCHAIN', 'CRYPTO', 'BITCOIN', 'ETHEREUM', 'WALLET', 'EXCHANGE',
    'TRADING', 'MARKET', 'PRICE', 'VALUE', 'SMART', 'CONTRACT', 'BRIDGE'
}

# 日誌設置
ENABLE_LOGGING = True
# 支援環境變數（大小寫不敏感），例如：export LOG_LEVEL=DEBUG
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO').upper()  # DEBUG, INFO, WARNING, ERROR

# 運行模式
DRY_RUN = False  # 如果為 True，只打印不寫入數據庫

# 簡單負面關鍵字過濾（黑名單）設置 - 最小實作版
NEGATIVE_FILTER_ENABLED = os.environ.get('NEGATIVE_FILTER_ENABLED', 'True').lower() == 'true'
NEGATIVE_LIST_PATH = os.environ.get('NEGATIVE_LIST_PATH', str(Path(STRATEGIES_DIR) / 'negative_keywords.txt'))

def load_negative_keywords(path: str):
    """從檔案載入負面關鍵字（每行一個，# 開頭視為註解）。
    若文件不存在則回退到一個保守的預設清單。
    """
    p = Path(path)
    if p.exists():
        try:
            keywords = []
            with open(p, 'r', encoding='utf-8') as f:
                for line in f:
                    s = line.strip()
                    if not s or s.startswith('#'):
                        continue
                    keywords.append(s)
            # 去重並保持順序
            seen = set()
            deduped = []
            for kw in keywords:
                if kw.lower() not in seen:
                    deduped.append(kw)
                    seen.add(kw.lower())
            config_logger.info(f"載入負面關鍵字 {len(deduped)} 條，來自 {p}")
            return deduped
        except Exception as e:
            config_logger.warning(f"讀取負面關鍵字檔案失敗（使用預設）: {e}")

    # 預設的保守負面詞（盡量避免誤殺）
    default_negative = [
        'sponsored', 'sponsorship', '贊助', '赞助',
        'advertisement', 'advertising', '廣告', '广告',
        'promo code', 'coupon', 'discount', '限時優惠', '折扣',
        'newsletter', 'weekly roundup', 'roundup', 'digest', '週報', '周报', '匯總', '汇总', '回顧', '回顾',
        'press release', '新聞稿', '新闻稿',
        'hiring', 'recruiting', 'job opening', '徵才', '招聘'
    ]
    config_logger.info(f"使用預設負面關鍵字 {len(default_negative)} 條（可通過 {NEGATIVE_LIST_PATH} 覆蓋）")
    return default_negative

# 當前負面關鍵字（列表）
NEGATIVE_KEYWORDS = load_negative_keywords(NEGATIVE_LIST_PATH)
