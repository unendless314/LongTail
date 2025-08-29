"""
Phase 6 Luigi 基礎任務類別

提供所有 Luigi 任務的共同基礎功能：
- 檢查點恢復機制
- 成本追蹤整合
- 統一錯誤處理
- 進度監控
- 配置管理
"""

import luigi
import json
import os
import hashlib
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, Union, List
from abc import abstractmethod

from core.cost_tracker import CostTracker, create_cost_tracker
from core.models import Article

logger = logging.getLogger(__name__)


class CheckpointMixin:
    """檢查點管理 Mixin"""
    
    def get_checkpoint_path(self) -> Path:
        """獲取檢查點檔案路徑"""
        # 基於任務參數生成唯一檢查點檔案
        task_params = self.to_str_params()
        param_hash = hashlib.md5(str(task_params).encode()).hexdigest()[:8]
        
        checkpoint_dir = Path("data/checkpoints")
        checkpoint_dir.mkdir(parents=True, exist_ok=True)
        
        filename = f"{self.__class__.__name__}_{param_hash}.json"
        return checkpoint_dir / filename
    
    def save_checkpoint(self, data: Dict[str, Any]) -> None:
        """保存檢查點資料"""
        checkpoint_path = self.get_checkpoint_path()
        
        checkpoint_data = {
            'task_class': self.__class__.__name__,
            'task_params': self.to_str_params(),
            'timestamp': datetime.now().isoformat(),
            'data': data
        }
        
        try:
            with open(checkpoint_path, 'w', encoding='utf-8') as f:
                json.dump(checkpoint_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"檢查點已保存: {checkpoint_path}")
        except Exception as e:
            logger.error(f"檢查點保存失敗: {e}")
    
    def load_checkpoint(self) -> Optional[Dict[str, Any]]:
        """載入檢查點資料"""
        checkpoint_path = self.get_checkpoint_path()
        
        if not checkpoint_path.exists():
            return None
        
        try:
            with open(checkpoint_path, 'r', encoding='utf-8') as f:
                checkpoint_data = json.load(f)
            
            # 驗證檢查點有效性
            if checkpoint_data.get('task_params') != self.to_str_params():
                logger.warning(f"檢查點參數不匹配，忽略檢查點")
                return None
            
            logger.info(f"檢查點已載入: {checkpoint_path}")
            return checkpoint_data.get('data')
        
        except Exception as e:
            logger.error(f"檢查點載入失敗: {e}")
            return None
    
    def clear_checkpoint(self) -> None:
        """清除檢查點檔案"""
        checkpoint_path = self.get_checkpoint_path()
        
        if checkpoint_path.exists():
            try:
                checkpoint_path.unlink()
                logger.info(f"檢查點已清除: {checkpoint_path}")
            except Exception as e:
                logger.error(f"檢查點清除失敗: {e}")


class Phase6Task(luigi.Task, CheckpointMixin):
    """Phase 6 基礎任務類別"""
    
    # 共同參數
    input_file = luigi.Parameter()
    budget = luigi.FloatParameter(default=50.0)
    processing_mode = luigi.Parameter(default='balanced')
    dry_run = luigi.BoolParameter(default=False)
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cost_tracker = self._create_cost_tracker()
        self.start_time = None
        self.end_time = None
    
    def _create_cost_tracker(self) -> CostTracker:
        """創建成本追蹤器"""
        return create_cost_tracker(
            budget=self.budget,
            model="gpt-5-mini",
            step1_ratio=0.3,
            step3_ratio=0.6
        )
    
    def get_task_output_dir(self) -> Path:
        """獲取任務輸出目錄"""
        output_dir = Path("data/luigi_output") / self.__class__.__name__
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir
    
    def get_unique_output_path(self, suffix: str = ".json") -> Path:
        """獲取基於參數的唯一輸出路徑"""
        task_params = self.to_str_params()
        param_hash = hashlib.md5(str(task_params).encode()).hexdigest()[:8]
        
        filename = f"{self.__class__.__name__}_{param_hash}{suffix}"
        return self.get_task_output_dir() / filename
    
    def run_with_checkpoint_recovery(self):
        """支援檢查點恢復的執行包裝器"""
        logger.info(f"🚀 開始執行任務: {self.__class__.__name__}")
        self.start_time = datetime.now()
        
        try:
            # 檢查是否有檢查點可以恢復
            checkpoint_data = self.load_checkpoint()
            if checkpoint_data:
                logger.info("📁 檢測到檢查點，嘗試恢復執行")
                result = self.resume_from_checkpoint(checkpoint_data)
            else:
                logger.info("🆕 從頭開始執行任務")
                result = self.run_task()
            
            # 任務完成後清除檢查點
            self.clear_checkpoint()
            
            self.end_time = datetime.now()
            execution_time = (self.end_time - self.start_time).total_seconds()
            
            logger.info(f"✅ 任務執行完成: {self.__class__.__name__} (耗時: {execution_time:.2f}秒)")
            
            return result
            
        except Exception as e:
            logger.error(f"💥 任務執行失敗: {self.__class__.__name__} - {e}")
            raise
    
    def resume_from_checkpoint(self, checkpoint_data: Dict[str, Any]) -> Any:
        """從檢查點恢復執行（子類可覆寫）"""
        logger.info("預設檢查點恢復：重新執行完整任務")
        return self.run_task()
    
    def run(self):
        """Luigi 標準執行入口"""
        return self.run_with_checkpoint_recovery()
    
    @abstractmethod
    def run_task(self) -> Any:
        """子類實作的核心任務邏輯"""
        pass
    
    def log_cost_summary(self) -> None:
        """記錄成本摘要"""
        if self.cost_tracker:
            cost_report = self.cost_tracker.generate_cost_report()
            total_cost = cost_report['summary'].get('total_cost', 0)
            logger.info(f"💰 {self.__class__.__name__} 成本: ${total_cost:.4f}")
    
    def get_task_stats(self) -> Dict[str, Any]:
        """獲取任務執行統計"""
        execution_time = None
        if self.start_time and self.end_time:
            execution_time = (self.end_time - self.start_time).total_seconds()
        
        cost_report = self.cost_tracker.generate_cost_report() if self.cost_tracker else {}
        
        return {
            'task_name': self.__class__.__name__,
            'parameters': self.to_str_params(),
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'execution_time_seconds': execution_time,
            'cost_summary': cost_report.get('summary', {}),
            'dry_run': self.dry_run
        }