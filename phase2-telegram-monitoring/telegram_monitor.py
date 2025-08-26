#!/usr/bin/env python3
"""
Telegram 頻道監控腳本
監控三個中文 Web3 新聞頻道，提取項目相關資訊
"""

import asyncio
import json
import os
import re
from datetime import datetime
from typing import List, Dict, Optional

from telethon import TelegramClient, events
from telethon.tl.types import Channel
import logging
from dotenv import load_dotenv

# 載入環境變數
load_dotenv()

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('telegram_monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class TelegramChannelMonitor:
    """Telegram 頻道監控器"""
    
    def __init__(self):
        self.api_id = os.getenv('TELEGRAM_API_ID')
        self.api_hash = os.getenv('TELEGRAM_API_HASH')
        self.channels = [
            os.getenv('FOLLOWIN_CHANNEL', '@followin_official'),
            os.getenv('PANEWS_CHANNEL', '@pablockchain'), 
            os.getenv('CHAINNEWS_CHANNEL', '@chainnnews')
        ]
        self.output_path = os.getenv('OUTPUT_PATH', './data/')
        self.client = None
        
        # 確保輸出目錄存在
        os.makedirs(self.output_path, exist_ok=True)
        
    async def initialize(self):
        """初始化 Telegram 客戶端"""
        if not self.api_id or not self.api_hash:
            raise ValueError("請在 .env 檔案中設定 TELEGRAM_API_ID 和 TELEGRAM_API_HASH")
            
        self.client = TelegramClient('session', self.api_id, self.api_hash)
        await self.client.start()
        logger.info("Telegram 客戶端已初始化")
        
    async def get_channel_messages(self, channel_name: str, limit: int = 100) -> List[Dict]:
        """獲取頻道最新訊息"""
        try:
            entity = await self.client.get_entity(channel_name)
            messages = []
            
            async for message in self.client.iter_messages(entity, limit=limit):
                if message.text:
                    msg_data = {
                        'id': message.id,
                        'date': message.date.isoformat(),
                        'text': message.text,
                        'channel': channel_name,
                        'views': getattr(message, 'views', 0),
                        'forwards': getattr(message, 'forwards', 0),
                        'replies': getattr(message.replies, 'replies', 0) if message.replies else 0
                    }
                    messages.append(msg_data)
                    
            logger.info(f"從 {channel_name} 獲取 {len(messages)} 條訊息")
            return messages
            
        except Exception as e:
            logger.error(f"獲取頻道 {channel_name} 訊息時出錯: {e}")
            return []
    
    def extract_project_info(self, text: str) -> Optional[Dict]:
        """從訊息中提取項目資訊"""
        # 項目名稱模式 (大寫字母組合、駝峰命名、帶符號)
        project_patterns = [
            r'\b[A-Z]{2,8}\b',  # 如 BTC, ETH, ATOM
            r'\b[A-Z][a-z]+(?:[A-Z][a-z]*)*\b',  # 如 Ethereum, UniSwap
            r'\$[A-Z]{2,8}',  # 如 $BTC, $ETH
        ]
        
        # 合約地址模式
        contract_pattern = r'0x[a-fA-F0-9]{40}'
        
        # 網址模式
        url_pattern = r'https?://[^\s]+(?:\.com|\.io|\.org|\.xyz|\.fi)'
        
        projects = []
        contracts = []
        urls = []
        
        # 提取項目名稱
        for pattern in project_patterns:
            matches = re.findall(pattern, text)
            projects.extend([m for m in matches if len(m) > 1])  # 排除單字母
            
        # 提取合約地址
        contracts = re.findall(contract_pattern, text)
        
        # 提取網址
        urls = re.findall(url_pattern, text)
        
        if projects or contracts or urls:
            return {
                'projects': list(set(projects)),
                'contracts': list(set(contracts)),
                'urls': list(set(urls))
            }
        return None
    
    async def monitor_channels(self, limit: int = 50):
        """監控所有頻道並儲存結果"""
        all_messages = []
        
        for channel in self.channels:
            messages = await self.get_channel_messages(channel, limit)
            
            # 處理每條訊息
            for msg in messages:
                project_info = self.extract_project_info(msg['text'])
                if project_info:
                    msg['extracted_info'] = project_info
                    all_messages.append(msg)
        
        # 儲存結果
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = os.path.join(self.output_path, f'telegram_messages_{timestamp}.json')
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_messages, f, ensure_ascii=False, indent=2)
            
        logger.info(f"已儲存 {len(all_messages)} 條相關訊息到 {output_file}")
        return output_file
    
    async def close(self):
        """關閉客戶端"""
        if self.client:
            await self.client.disconnect()

async def main():
    """主程序"""
    monitor = TelegramChannelMonitor()
    
    try:
        await monitor.initialize()
        output_file = await monitor.monitor_channels()
        print(f"✅ 監控完成，結果已儲存至: {output_file}")
        
    except Exception as e:
        logger.error(f"監控過程出錯: {e}")
    finally:
        await monitor.close()

if __name__ == '__main__':
    asyncio.run(main())