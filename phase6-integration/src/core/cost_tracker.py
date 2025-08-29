"""
Phase 6 成本追蹤系統

提供透明的 AI API 成本監控和預算控制：
- 即時成本計算和累積追蹤
- 預算限制和自動停止機制
- 詳細的成本分解和統計報告
- 批量處理成本優化分析
- 歷史成本趨勢追蹤

設計原則：
- 零 surprise 成本控制，透明度優先
- 智能預算分配，避免中途耗盡
- 詳細成本分解，支援成本優化決策
- 與 BatchProcessor 深度整合
"""

import json
import time
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import logging
import csv

logger = logging.getLogger(__name__)


class ModelTier(Enum):
    """AI 模型等級和定價"""
    GPT_5_MINI = "gpt-5-mini"          # 最經濟選擇 (項目標準)
    GPT_4O = "gpt-4o"                  # 平衡選擇  
    GPT_4_TURBO = "gpt-4-turbo"        # 高性能選擇
    
    @property
    def input_price_per_1k(self) -> float:
        """輸入 token 每千價格 (USD)"""
        pricing = {
            ModelTier.GPT_5_MINI: 0.0003,        # $0.30/1M tokens (項目標準)
            ModelTier.GPT_4O: 0.0025,            # $2.50/1M tokens  
            ModelTier.GPT_4_TURBO: 0.01,         # $10/1M tokens
        }
        return pricing[self]
    
    @property
    def output_price_per_1k(self) -> float:
        """輸出 token 每千價格 (USD)"""
        pricing = {
            ModelTier.GPT_5_MINI: 0.0003,        # $0.30/1M tokens (項目標準)
            ModelTier.GPT_4O: 0.01,              # $10/1M tokens
            ModelTier.GPT_4_TURBO: 0.03,         # $30/1M tokens  
        }
        return pricing[self]


@dataclass
class APICall:
    """單次 API 調用記錄"""
    
    # 基本資訊
    timestamp: datetime
    model: str
    call_type: str  # "title_analysis", "content_analysis", etc.
    
    # Token 使用
    input_tokens: int
    output_tokens: int
    total_tokens: int
    
    # 成本
    input_cost: float
    output_cost: float
    total_cost: float
    
    # 效能
    response_time: float  # 秒
    success: bool
    error_message: Optional[str] = None
    
    # 批次資訊
    batch_id: Optional[str] = None
    batch_size: Optional[int] = None
    articles_processed: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為字典格式"""
        return {
            'timestamp': self.timestamp.isoformat(),
            'model': self.model,
            'call_type': self.call_type,
            'input_tokens': self.input_tokens,
            'output_tokens': self.output_tokens,
            'total_tokens': self.total_tokens,
            'input_cost': self.input_cost,
            'output_cost': self.output_cost,
            'total_cost': self.total_cost,
            'response_time': self.response_time,
            'success': self.success,
            'error_message': self.error_message,
            'batch_id': self.batch_id,
            'batch_size': self.batch_size,
            'articles_processed': self.articles_processed
        }


@dataclass
class CostStatistics:
    """成本統計分析"""
    
    # 總計成本
    total_cost: float = 0.0
    input_cost: float = 0.0
    output_cost: float = 0.0
    
    # Token 使用
    total_tokens: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    
    # 調用統計
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    
    # 效能統計
    total_response_time: float = 0.0
    min_response_time: float = float('inf')
    max_response_time: float = 0.0
    
    # 批量統計
    total_batches: int = 0
    total_articles_processed: int = 0
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        if self.total_calls == 0:
            return 0.0
        return self.successful_calls / self.total_calls
    
    @property
    def average_response_time(self) -> float:
        """平均回應時間"""
        if self.total_calls == 0:
            return 0.0
        return self.total_response_time / self.total_calls
    
    @property
    def cost_per_call(self) -> float:
        """每次調用平均成本"""
        if self.successful_calls == 0:
            return 0.0
        return self.total_cost / self.successful_calls
    
    @property
    def cost_per_article(self) -> float:
        """每篇文章平均成本"""
        if self.total_articles_processed == 0:
            return 0.0
        return self.total_cost / self.total_articles_processed
    
    @property
    def tokens_per_dollar(self) -> float:
        """每美元 token 數量"""
        if self.total_cost == 0:
            return 0.0
        return self.total_tokens / self.total_cost


@dataclass
class BudgetConfig:
    """預算配置"""
    
    # 預算限制
    total_budget: float = 50.0           # 總預算上限
    warning_threshold: float = 0.8       # 警告閾值 (80%)
    hard_stop_threshold: float = 0.95    # 強制停止閾值 (95%)
    
    # 分階段預算分配
    step1_budget_ratio: float = 0.3      # Step 1 標題分析 30%
    step3_budget_ratio: float = 0.6      # Step 3 深度分析 60%
    reserve_budget_ratio: float = 0.1    # 預留緩衝 10%
    
    # 單次調用限制
    max_cost_per_call: float = 5.0       # 單次調用最大成本
    max_cost_per_article: float = 0.5    # 單篇文章最大成本
    
    def __post_init__(self):
        """驗證預算配置"""
        if self.total_budget <= 0:
            raise ValueError("總預算必須大於 0")
        
        if self.warning_threshold >= self.hard_stop_threshold:
            raise ValueError("警告閾值必須小於強制停止閾值")
        
        # 檢查階段預算分配是否合理
        total_ratio = (self.step1_budget_ratio + 
                      self.step3_budget_ratio + 
                      self.reserve_budget_ratio)
        
        if abs(total_ratio - 1.0) > 0.01:
            logger.warning(f"階段預算分配不等於 100%: {total_ratio:.2%}")


class CostTracker:
    """成本追蹤器主類"""
    
    def __init__(self, 
                 budget_config: Optional[BudgetConfig] = None,
                 model_tier: ModelTier = ModelTier.GPT_5_MINI,
                 log_file: Optional[Path] = None):
        """
        初始化成本追蹤器
        
        Args:
            budget_config: 預算配置
            model_tier: 使用的模型等級
            log_file: 成本日誌檔案路徑
        """
        self.budget_config = budget_config or BudgetConfig()
        self.model_tier = model_tier
        self.log_file = log_file or Path("data/logs/cost_tracking.jsonl")
        
        # 統計資料
        self.statistics = CostStatistics()
        self.call_history: List[APICall] = []
        
        # 階段成本追蹤
        self.step_costs: Dict[str, float] = {
            'step1_title_analysis': 0.0,
            'step3_content_analysis': 0.0,
            'other': 0.0
        }
        
        # 狀態控制
        self.is_budget_exceeded = False
        self.is_hard_stopped = False
        self.start_time = datetime.now()
        
        # 確保日誌目錄存在
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"成本追蹤器啟動 - 預算: ${self.budget_config.total_budget}, 模型: {self.model_tier.value}")
    
    def calculate_call_cost(self, input_tokens: int, output_tokens: int) -> Tuple[float, float, float]:
        """
        計算 API 調用成本
        
        Args:
            input_tokens: 輸入 token 數量
            output_tokens: 輸出 token 數量
            
        Returns:
            (input_cost, output_cost, total_cost)
        """
        input_cost = (input_tokens / 1000) * self.model_tier.input_price_per_1k
        output_cost = (output_tokens / 1000) * self.model_tier.output_price_per_1k
        total_cost = input_cost + output_cost
        
        return input_cost, output_cost, total_cost
    
    def record_api_call(self,
                       call_type: str,
                       input_tokens: int,
                       output_tokens: int,
                       response_time: float,
                       success: bool = True,
                       error_message: Optional[str] = None,
                       batch_id: Optional[str] = None,
                       batch_size: Optional[int] = None,
                       articles_processed: Optional[int] = None) -> APICall:
        """
        記錄 API 調用
        
        Args:
            call_type: 調用類型
            input_tokens: 輸入 token 數量
            output_tokens: 輸出 token 數量  
            response_time: 回應時間
            success: 是否成功
            error_message: 錯誤訊息
            batch_id: 批次 ID
            batch_size: 批次大小
            articles_processed: 處理的文章數
            
        Returns:
            APICall 記錄
        """
        # 計算成本
        input_cost, output_cost, total_cost = self.calculate_call_cost(input_tokens, output_tokens)
        
        # 檢查單次調用成本限制
        if total_cost > self.budget_config.max_cost_per_call:
            logger.error(f"單次調用成本超限: ${total_cost:.4f} > ${self.budget_config.max_cost_per_call}")
            raise ValueError(f"單次調用成本超過限制: ${total_cost:.4f}")
        
        # 創建 API 調用記錄
        api_call = APICall(
            timestamp=datetime.now(),
            model=self.model_tier.value,
            call_type=call_type,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            input_cost=input_cost,
            output_cost=output_cost,
            total_cost=total_cost,
            response_time=response_time,
            success=success,
            error_message=error_message,
            batch_id=batch_id,
            batch_size=batch_size,
            articles_processed=articles_processed
        )
        
        # 更新統計
        self._update_statistics(api_call)
        
        # 更新階段成本
        self._update_step_costs(call_type, total_cost)
        
        # 檢查預算狀態
        self._check_budget_status()
        
        # 保存到歷史記錄
        self.call_history.append(api_call)
        
        # 寫入日誌檔案
        self._log_to_file(api_call)
        
        logger.debug(f"記錄 API 調用: {call_type}, 成本: ${total_cost:.4f}, 累計: ${self.statistics.total_cost:.4f}")
        
        return api_call
    
    def _update_statistics(self, api_call: APICall) -> None:
        """更新統計資料"""
        stats = self.statistics
        
        # 成本
        stats.total_cost += api_call.total_cost
        stats.input_cost += api_call.input_cost
        stats.output_cost += api_call.output_cost
        
        # Token
        stats.total_tokens += api_call.total_tokens
        stats.input_tokens += api_call.input_tokens
        stats.output_tokens += api_call.output_tokens
        
        # 調用
        stats.total_calls += 1
        if api_call.success:
            stats.successful_calls += 1
        else:
            stats.failed_calls += 1
        
        # 效能
        stats.total_response_time += api_call.response_time
        stats.min_response_time = min(stats.min_response_time, api_call.response_time)
        stats.max_response_time = max(stats.max_response_time, api_call.response_time)
        
        # 批量
        if api_call.batch_id:
            # 簡單計算，可能有重複計算問題，但對於統計概況足夠
            if api_call.articles_processed:
                stats.total_articles_processed += api_call.articles_processed
    
    def _update_step_costs(self, call_type: str, cost: float) -> None:
        """更新階段成本"""
        if 'title' in call_type.lower() or 'step1' in call_type.lower():
            self.step_costs['step1_title_analysis'] += cost
        elif 'content' in call_type.lower() or 'step3' in call_type.lower():
            self.step_costs['step3_content_analysis'] += cost
        else:
            self.step_costs['other'] += cost
    
    def _check_budget_status(self) -> None:
        """檢查預算狀態"""
        budget_used_ratio = self.statistics.total_cost / self.budget_config.total_budget
        
        if budget_used_ratio >= self.budget_config.hard_stop_threshold:
            self.is_hard_stopped = True
            logger.error(f"💸 預算硬停止！使用 {budget_used_ratio:.1%} (${self.statistics.total_cost:.2f})")
            raise BudgetExceededException(
                f"預算超過硬停止閾值: ${self.statistics.total_cost:.2f} / ${self.budget_config.total_budget}"
            )
        
        elif budget_used_ratio >= self.budget_config.warning_threshold:
            if not self.is_budget_exceeded:
                self.is_budget_exceeded = True
                logger.warning(f"⚠️  預算警告！已使用 {budget_used_ratio:.1%} (${self.statistics.total_cost:.2f})")
    
    def _log_to_file(self, api_call: APICall) -> None:
        """寫入日誌檔案"""
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(api_call.to_dict(), ensure_ascii=False) + '\n')
        except Exception as e:
            logger.error(f"寫入成本日誌失敗: {e}")
    
    def check_budget_before_call(self, estimated_cost: float) -> bool:
        """
        調用前檢查預算
        
        Args:
            estimated_cost: 預估成本
            
        Returns:
            是否可以繼續調用
        """
        if self.is_hard_stopped:
            return False
        
        projected_total = self.statistics.total_cost + estimated_cost
        if projected_total > self.budget_config.total_budget * self.budget_config.hard_stop_threshold:
            logger.warning(f"預估調用將超過預算，取消執行: ${projected_total:.4f}")
            return False
        
        return True
    
    def get_remaining_budget(self) -> float:
        """取得剩餘預算"""
        return max(0, self.budget_config.total_budget - self.statistics.total_cost)
    
    def get_budget_usage_ratio(self) -> float:
        """取得預算使用比例"""
        return self.statistics.total_cost / self.budget_config.total_budget
    
    def get_step_budget_analysis(self) -> Dict[str, Dict[str, float]]:
        """取得階段預算分析"""
        analysis = {}
        total_budget = self.budget_config.total_budget
        
        # Step 1 分析
        step1_allocated = total_budget * self.budget_config.step1_budget_ratio
        step1_used = self.step_costs['step1_title_analysis']
        analysis['step1_title_analysis'] = {
            'allocated': step1_allocated,
            'used': step1_used,
            'remaining': step1_allocated - step1_used,
            'usage_ratio': step1_used / step1_allocated if step1_allocated > 0 else 0
        }
        
        # Step 3 分析
        step3_allocated = total_budget * self.budget_config.step3_budget_ratio
        step3_used = self.step_costs['step3_content_analysis']
        analysis['step3_content_analysis'] = {
            'allocated': step3_allocated,
            'used': step3_used,
            'remaining': step3_allocated - step3_used,
            'usage_ratio': step3_used / step3_allocated if step3_allocated > 0 else 0
        }
        
        return analysis
    
    def generate_cost_report(self) -> Dict[str, Any]:
        """生成成本報告"""
        runtime = datetime.now() - self.start_time
        
        report = {
            'summary': {
                'total_cost': self.statistics.total_cost,
                'budget_remaining': self.get_remaining_budget(),
                'budget_usage_ratio': self.get_budget_usage_ratio(),
                'runtime_seconds': runtime.total_seconds(),
                'is_budget_exceeded': self.is_budget_exceeded,
                'is_hard_stopped': self.is_hard_stopped
            },
            'token_usage': {
                'total_tokens': self.statistics.total_tokens,
                'input_tokens': self.statistics.input_tokens,
                'output_tokens': self.statistics.output_tokens,
                'tokens_per_dollar': self.statistics.tokens_per_dollar
            },
            'performance': {
                'total_calls': self.statistics.total_calls,
                'success_rate': self.statistics.success_rate,
                'average_response_time': self.statistics.average_response_time,
                'cost_per_call': self.statistics.cost_per_call,
                'cost_per_article': self.statistics.cost_per_article
            },
            'step_breakdown': self.step_costs,
            'step_budget_analysis': self.get_step_budget_analysis(),
            'model_config': {
                'model_tier': self.model_tier.value,
                'input_price_per_1k': self.model_tier.input_price_per_1k,
                'output_price_per_1k': self.model_tier.output_price_per_1k
            }
        }
        
        return report
    
    def save_cost_report(self, output_path: Optional[Path] = None) -> Path:
        """保存成本報告"""
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = Path(f"data/output/cost_report_{timestamp}.json")
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        report = self.generate_cost_report()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        logger.info(f"成本報告已保存: {output_path}")
        return output_path
    
    def export_call_history_csv(self, output_path: Optional[Path] = None) -> Path:
        """匯出調用歷史為 CSV"""
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = Path(f"data/output/api_calls_{timestamp}.csv")
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        if not self.call_history:
            logger.warning("沒有 API 調用歷史可匯出")
            return output_path
        
        # 寫入 CSV
        with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            
            # 標頭
            headers = [
                '時間戳', '模型', '調用類型', '輸入Token', '輸出Token', '總Token',
                '輸入成本', '輸出成本', '總成本', '回應時間', '成功', '錯誤訊息',
                '批次ID', '批次大小', '處理文章數'
            ]
            writer.writerow(headers)
            
            # 資料行
            for call in self.call_history:
                row = [
                    call.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                    call.model,
                    call.call_type,
                    call.input_tokens,
                    call.output_tokens,
                    call.total_tokens,
                    f"{call.input_cost:.6f}",
                    f"{call.output_cost:.6f}",
                    f"{call.total_cost:.6f}",
                    f"{call.response_time:.2f}",
                    '是' if call.success else '否',
                    call.error_message or '',
                    call.batch_id or '',
                    call.batch_size or '',
                    call.articles_processed or ''
                ]
                writer.writerow(row)
        
        logger.info(f"API 調用歷史已匯出: {output_path}")
        return output_path
    
    def log_summary(self) -> None:
        """記錄成本摘要"""
        logger.info("=" * 50)
        logger.info("💰 成本追蹤摘要")
        logger.info("=" * 50)
        logger.info(f"總成本: ${self.statistics.total_cost:.4f}")
        logger.info(f"剩餘預算: ${self.get_remaining_budget():.4f}")
        logger.info(f"預算使用率: {self.get_budget_usage_ratio():.1%}")
        logger.info(f"總調用次數: {self.statistics.total_calls}")
        logger.info(f"成功率: {self.statistics.success_rate:.1%}")
        logger.info(f"平均每次調用成本: ${self.statistics.cost_per_call:.4f}")
        if self.statistics.total_articles_processed > 0:
            logger.info(f"平均每篇文章成本: ${self.statistics.cost_per_article:.4f}")
        logger.info("=" * 50)


class BudgetExceededException(Exception):
    """預算超過例外"""
    pass


# 便利函數
def create_cost_tracker(budget: float = 50.0,
                       model: str = "gpt-5-mini",
                       step1_ratio: float = 0.3,
                       step3_ratio: float = 0.6) -> CostTracker:
    """
    建立成本追蹤器（便利函數）
    
    Args:
        budget: 總預算
        model: 模型名稱
        step1_ratio: Step 1 預算比例
        step3_ratio: Step 3 預算比例
        
    Returns:
        CostTracker 實例
    """
    # 模型映射
    model_mapping = {
        "gpt-5-mini": ModelTier.GPT_5_MINI,
        "gpt-4o": ModelTier.GPT_4O,
        "gpt-4-turbo": ModelTier.GPT_4_TURBO
    }
    
    model_tier = model_mapping.get(model, ModelTier.GPT_5_MINI)
    
    budget_config = BudgetConfig(
        total_budget=budget,
        step1_budget_ratio=step1_ratio,
        step3_budget_ratio=step3_ratio,
        reserve_budget_ratio=1.0 - step1_ratio - step3_ratio
    )
    
    return CostTracker(budget_config=budget_config, model_tier=model_tier)