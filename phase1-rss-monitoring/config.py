#!/usr/bin/env python3
"""
RSS 監控系統 - 配置文件
根據 MVP_SPEC.md 提供簡單配置選項
支援 CSV 策略配置系統 v2.0
"""

import os
import csv
from pathlib import Path

# 數據庫設置
DB_PATH = "data/rss.db"

# RSS 抓取設置
RSS_TIMEOUT = 15  # 每個 RSS 源的超時時間（秒）
MAX_ARTICLES_PER_SOURCE = 10  # 每次抓取每個源的最大文章數
SLEEP_BETWEEN_SOURCES = 1  # 源之間的休眠時間（秒）

# User-Agent 設置（避免被網站阻擋）
USER_AGENT = "RSS Monitor Bot 1.0 (Web3 Project Discovery)"

# 策略配置設置 v2.0
STRATEGY_NAME = os.environ.get('RSS_STRATEGY', 'balanced')  # 可通過環境變數切換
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
        print(f"⚠️ CSV 策略檔案不存在: {csv_path}, 使用預設硬編碼配置")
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
        
        print(f"✅ 成功載入 CSV 策略: {strategy_name}")
        print(f"   高信心: {len(high_keywords)}, 中信心: {len(medium_keywords)}, 低信心: {len(low_keywords)}")
        
        return high_keywords, medium_keywords, low_keywords
        
    except Exception as e:
        print(f"❌ 載入 CSV 策略失敗: {e}")
        print(f"   使用預設硬編碼配置")
        return HIGH_KEYWORDS, MEDIUM_KEYWORDS, LOW_KEYWORDS

# 載入當前策略配置
CURRENT_HIGH_KEYWORDS, CURRENT_MEDIUM_KEYWORDS, CURRENT_LOW_KEYWORDS = load_strategy_from_csv(STRATEGY_NAME)

# 項目名提取的正規表達式模式
PROJECT_NAME_PATTERNS = [
    r'"([A-Z][a-zA-Z\s]{2,20})"',  # "Project Name"
    r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b(?=\s+(?:Protocol|Network|Token|Coin|DAO|DeFi))',  # ProjectName Protocol
    r'\$([A-Z]{2,10})\b',  # $TOKEN
    r'\b([A-Z]{2,10})\s+token\b',  # TOKEN token
]

# 排除的通用詞（避免誤判）
EXCLUDED_WORDS = {
    'THE', 'AND', 'FOR', 'YOU', 'ARE', 'NOT', 'CAN', 'WITH', 'FROM', 'THEY',
    'HAVE', 'THIS', 'WILL', 'BUT', 'ALL', 'ANY', 'NEW', 'GET', 'USE', 'WAY',
    'MANY', 'FIRST', 'ALSO', 'AFTER', 'BACK', 'OTHER', 'WORK', 'LIFE', 'ONLY',
    'BLOG', 'MEDIUM', 'TWITTER', 'DISCORD', 'TELEGRAM', 'UPDATE', 'NEWS'
}

# 日誌設置
ENABLE_LOGGING = True
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR

# 運行模式
DRY_RUN = False  # 如果為 True，只打印不寫入數據庫