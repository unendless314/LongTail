"""
速率限制器

實作域名級別的速率限制，確保對同一域名的請求不會過於頻繁，
避免被目標網站封鎖或觸發反爬蟲機制。

功能：
- 域名級別的獨立速率限制
- 異步等待機制
- 可配置的請求頻率
- 統計和監控功能
"""

import asyncio
import time
from typing import Dict, Optional
from urllib.parse import urlparse
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class RateLimitStats:
    """速率限制統計"""
    domain: str
    total_requests: int = 0
    total_wait_time: float = 0.0
    last_request_time: Optional[float] = None
    
    @property
    def average_wait_time(self) -> float:
        return self.total_wait_time / self.total_requests if self.total_requests > 0 else 0.0


class RateLimiter:
    """
    速率限制器
    
    為每個域名維護獨立的請求頻率控制
    """
    
    def __init__(self, requests_per_second: float = 1.0):
        """
        初始化速率限制器
        
        Args:
            requests_per_second: 每秒允許的請求數量
        """
        self.requests_per_second = requests_per_second
        self.min_interval = 1.0 / requests_per_second if requests_per_second > 0 else 0
        
        # 每個域名的最後請求時間
        self._domain_timestamps: Dict[str, float] = {}
        
        # 統計資訊
        self._stats: Dict[str, RateLimitStats] = {}
        
        # 鎖定機制防止並發問題
        self._locks: Dict[str, asyncio.Lock] = {}
        
        logger.info(f"RateLimiter 初始化: {requests_per_second} req/sec, 最小間隔: {self.min_interval:.2f}s")
    
    def _get_domain(self, url: str) -> str:
        """從 URL 中提取域名"""
        try:
            parsed = urlparse(url)
            return parsed.netloc.lower()
        except Exception:
            return "unknown"
    
    async def wait_if_needed(self, url: Optional[str] = None) -> float:
        """
        如果需要，等待直到可以發送下一個請求
        
        Args:
            url: 目標 URL（如果提供，會根據域名進行獨立限制）
            
        Returns:
            實際等待的時間（秒）
        """
        if self.min_interval <= 0:
            return 0.0
        
        domain = self._get_domain(url) if url else "global"
        
        # 確保每個域名有獨立的鎖
        if domain not in self._locks:
            self._locks[domain] = asyncio.Lock()
        
        async with self._locks[domain]:
            current_time = time.time()
            last_request_time = self._domain_timestamps.get(domain, 0)
            
            # 計算需要等待的時間
            time_since_last = current_time - last_request_time
            wait_time = max(0, self.min_interval - time_since_last)
            
            if wait_time > 0:
                logger.debug(f"速率限制等待 {domain}: {wait_time:.2f}s")
                await asyncio.sleep(wait_time)
                current_time = time.time()
            
            # 更新時間戳
            self._domain_timestamps[domain] = current_time
            
            # 更新統計
            if domain not in self._stats:
                self._stats[domain] = RateLimitStats(domain=domain)
            
            stats = self._stats[domain]
            stats.total_requests += 1
            stats.total_wait_time += wait_time
            stats.last_request_time = current_time
            
            return wait_time
    
    def get_stats(self, domain: Optional[str] = None) -> Dict[str, RateLimitStats]:
        """
        獲取統計資訊
        
        Args:
            domain: 特定域名（None 表示所有域名）
            
        Returns:
            統計資訊字典
        """
        if domain:
            return {domain: self._stats.get(domain)} if domain in self._stats else {}
        return self._stats.copy()
    
    def get_next_available_time(self, url: Optional[str] = None) -> float:
        """
        獲取下一次可以請求的時間戳
        
        Args:
            url: 目標 URL
            
        Returns:
            下一次可用的時間戳
        """
        if self.min_interval <= 0:
            return time.time()
        
        domain = self._get_domain(url) if url else "global"
        last_request_time = self._domain_timestamps.get(domain, 0)
        
        return last_request_time + self.min_interval
    
    def reset_domain(self, domain: str):
        """重置特定域名的限制狀態"""
        self._domain_timestamps.pop(domain, None)
        self._stats.pop(domain, None)
        logger.info(f"已重置域名限制狀態: {domain}")
    
    def update_rate(self, requests_per_second: float):
        """
        更新請求頻率
        
        Args:
            requests_per_second: 新的每秒請求數量
        """
        old_rate = self.requests_per_second
        self.requests_per_second = requests_per_second
        self.min_interval = 1.0 / requests_per_second if requests_per_second > 0 else 0
        
        logger.info(f"速率限制更新: {old_rate} -> {requests_per_second} req/sec")


class AdaptiveRateLimiter(RateLimiter):
    """
    自適應速率限制器
    
    根據請求成功率自動調整請求頻率
    """
    
    def __init__(self, initial_requests_per_second: float = 1.0, 
                 adaptation_factor: float = 0.1):
        super().__init__(initial_requests_per_second)
        self.adaptation_factor = adaptation_factor
        self._success_history: Dict[str, list] = {}  # domain -> [bool, bool, ...]
        self.max_history_length = 20
    
    def record_request_result(self, url: str, success: bool):
        """
        記錄請求結果用於自適應調整
        
        Args:
            url: 請求的 URL
            success: 是否成功
        """
        domain = self._get_domain(url)
        
        if domain not in self._success_history:
            self._success_history[domain] = []
        
        history = self._success_history[domain]
        history.append(success)
        
        # 保持歷史記錄在合理長度內
        if len(history) > self.max_history_length:
            history.pop(0)
        
        # 自適應調整
        self._adapt_rate(domain)
    
    def _adapt_rate(self, domain: str):
        """根據成功率調整特定域名的請求頻率"""
        history = self._success_history.get(domain, [])
        if len(history) < 5:  # 需要足夠的樣本
            return
        
        recent_success_rate = sum(history[-10:]) / min(10, len(history))
        
        if recent_success_rate > 0.9:
            # 成功率高，可以適度增加頻率
            new_rate = self.requests_per_second * (1 + self.adaptation_factor)
        elif recent_success_rate < 0.7:
            # 成功率低，需要降低頻率
            new_rate = self.requests_per_second * (1 - self.adaptation_factor)
        else:
            return  # 成功率正常，不調整
        
        # 設置合理的邊界
        new_rate = max(0.1, min(5.0, new_rate))
        
        if abs(new_rate - self.requests_per_second) > 0.05:
            logger.info(f"自適應調整 {domain} 請求頻率: {self.requests_per_second:.2f} -> {new_rate:.2f} (成功率: {recent_success_rate:.1%})")
            self.update_rate(new_rate)


# 全域實例
_default_rate_limiter = RateLimiter()

def get_default_rate_limiter() -> RateLimiter:
    """獲取預設的速率限制器實例"""
    return _default_rate_limiter

async def wait_for_rate_limit(url: Optional[str] = None) -> float:
    """使用預設速率限制器等待的便利函數"""
    return await _default_rate_limiter.wait_if_needed(url)