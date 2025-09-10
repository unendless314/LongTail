"""
ProgressReporter - 進度展示和報告生成。
Implementation follows architect requirements for Epic 7.
"""

import logging
from datetime import datetime
from typing import Optional, Dict, Any
from pathlib import Path

from src.storage.progress_storage import ProgressStorage


class ProgressReporter:
    """
    進度展示報告器，提供即時進度監控和最終統計報告。
    
    Features:
    - 即時進度輸出（節流防止過度輸出）
    - 處理速率和 ETA 估算
    - 最終統計報告
    - Token 使用和成本估算
    """
    
    def __init__(self, progress_storage: Optional[ProgressStorage] = None):
        """
        初始化進度報告器。
        
        Args:
            progress_storage: ProgressStorage 實例 (None to create new one)
        """
        self.progress_storage = progress_storage
        self.logger = logging.getLogger('phase9.analytics.progress')
        
        # 節流控制：最小輸出間隔時間（秒）
        self.throttle_seconds = 5.0
        self._last_progress_time = 0.0
        
        # 開始時間記錄用於 ETA 計算
        self._start_time: Optional[datetime] = None
        
        self.logger.debug("ProgressReporter initialized")
    
    def print_progress(self, current: int, total: int, 
                      throttle: bool = True) -> None:
        """
        打印當前處理進度，包含進度百分比、處理速率和預估完成時間。
        
        Args:
            current: 當前已處理數量
            total: 總數量
            throttle: 是否啟用節流控制 (default True to prevent spam)
        """
        if throttle and self._should_throttle():
            return
            
        if self._start_time is None:
            self._start_time = datetime.now()
            
        try:
            # 計算進度百分比
            if total > 0:
                percentage = (current / total) * 100
                progress_bar = self._generate_progress_bar(current, total)
            else:
                percentage = 0.0
                progress_bar = "N/A"
            
            # 計算處理速率和 ETA
            elapsed_time = (datetime.now() - self._start_time).total_seconds()
            if elapsed_time > 0 and current > 0:
                rate = current / elapsed_time  # articles per second
                if rate > 0 and current < total:
                    eta_seconds = (total - current) / rate
                    eta_str = self._format_duration(eta_seconds)
                else:
                    eta_str = "N/A"
                rate_str = f"{rate:.2f}/s"
            else:
                rate_str = "N/A"
                eta_str = "N/A"
            
            # 格式化輸出
            print(f"\r進度: {current}/{total} ({percentage:.1f}%) {progress_bar} | "
                  f"速率: {rate_str} | ETA: {eta_str}", end="", flush=True)
            
            self._last_progress_time = datetime.now().timestamp()
            
        except Exception as e:
            self.logger.warning(f"Failed to print progress: {e}")
            # 簡單的回退輸出
            print(f"\r進度: {current}/{total}", end="", flush=True)
    
    def print_final_report(self, include_details: bool = True) -> None:
        """
        打印最終處理報告，包含統計數據、成功率、Token 使用等。
        
        Args:
            include_details: 是否包含詳細統計信息
        """
        print("\n" + "="*80)
        print("🎯 Phase 9 處理完成 - 最終報告")
        print("="*80)
        
        if not self.progress_storage:
            print("⚠️  無進度儲存實例，無法生成詳細報告")
            return
            
        try:
            # 獲取統計數據
            stats = self.progress_storage.get_stats()
            
            if not stats:
                print("❌ 無法取得統計數據")
                return
            
            # 基本統計
            print("\n📊 處理統計:")
            print(f"   總文章數: {stats.get('total_articles', 0):,}")
            print(f"   已處理數: {stats.get('processed_count', 0):,}")
            print(f"   成功處理: {stats.get('success_count', 0):,}")
            print(f"   處理失敗: {stats.get('failed_count', 0):,}")
            print(f"   處理中: {stats.get('processing_count', 0):,}")
            print(f"   等待處理: {stats.get('pending_count', 0):,}")
            
            # 成功率
            success_rate = stats.get('success_rate', 0.0)
            processed_rate = stats.get('processed_rate', 0.0)
            print(f"\n✅ 成功率:")
            print(f"   處理成功率: {success_rate:.1f}%")
            print(f"   總完成率: {processed_rate:.1f}%")
            
            if include_details:
                # 性能指標
                avg_time = stats.get('avg_processing_seconds', 0.0)
                completed_articles = stats.get('completed_articles', 0)
                
                print(f"\n⚡ 性能指標:")
                print(f"   平均處理時間: {avg_time:.2f} 秒/篇")
                print(f"   已完成文章: {completed_articles:,}")
                
                if avg_time > 0:
                    throughput = 3600 / avg_time  # articles per hour
                    print(f"   處理吞吐量: {throughput:.1f} 篇/小時")
                
                # Token 使用統計
                total_tokens = stats.get('total_tokens', 0)
                input_tokens = stats.get('total_input_tokens', 0)
                output_tokens = stats.get('total_output_tokens', 0)
                estimated_cost = stats.get('estimated_cost_usd', 0.0)
                
                if total_tokens > 0:
                    print(f"\n💰 Token 使用與成本:")
                    print(f"   輸入 Token: {input_tokens:,}")
                    print(f"   輸出 Token: {output_tokens:,}")  
                    print(f"   總 Token: {total_tokens:,}")
                    print(f"   預估成本: ${estimated_cost:.4f} USD")
                    
                    # 平均 Token 使用
                    avg_input = stats.get('avg_input_tokens', 0.0)
                    avg_output = stats.get('avg_output_tokens', 0.0)
                    if avg_input > 0 or avg_output > 0:
                        print(f"   平均輸入: {avg_input:.0f} token/篇")
                        print(f"   平均輸出: {avg_output:.0f} token/篇")
            
            # 總處理時間
            if self._start_time:
                total_time = (datetime.now() - self._start_time).total_seconds()
                print(f"\n🕒 總執行時間: {self._format_duration(total_time)}")
                
        except Exception as e:
            self.logger.error(f"Failed to generate final report: {e}")
            print(f"❌ 生成報告時出錯: {e}")
        
        print("\n" + "="*80)
    
    def _should_throttle(self) -> bool:
        """檢查是否應該節流輸出（防止過度輸出）"""
        current_time = datetime.now().timestamp()
        return (current_time - self._last_progress_time) < self.throttle_seconds
    
    def _generate_progress_bar(self, current: int, total: int, 
                              length: int = 20) -> str:
        """生成文字進度條"""
        if total <= 0:
            return "[" + " " * length + "]"
            
        filled_length = int(length * current // total)
        bar = "█" * filled_length + "░" * (length - filled_length)
        return f"[{bar}]"
    
    def _format_duration(self, seconds: float) -> str:
        """格式化時間長度為可讀格式"""
        if seconds < 60:
            return f"{seconds:.0f}秒"
        elif seconds < 3600:
            minutes = seconds // 60
            secs = seconds % 60
            return f"{minutes:.0f}分{secs:.0f}秒"
        else:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            return f"{hours:.0f}時{minutes:.0f}分"