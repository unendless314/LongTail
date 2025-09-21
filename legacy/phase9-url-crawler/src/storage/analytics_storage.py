"""
AnalyticsStorage - Analysis reporting with JSON format.
Implementation follows architect requirements for Epic 7.
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Optional, List
from collections import Counter, defaultdict

from src.config import Config
from src.storage.progress_storage import ProgressStorage
from src.storage.event_storage import EventStorage


class AnalyticsStorage:
    """
    Analytics report generation with JSON format.
    
    Generates daily reports with success rates, processing times, 
    error analysis, and token cost estimation.
    """
    
    def __init__(self, analytics_dir: Optional[str] = None, config: Optional[Config] = None):
        """
        Initialize analytics storage.
        
        Args:
            analytics_dir: Analytics directory path (None to use config.ANALYTICS_DIR)
            config: Configuration instance (None to create new one)
        """
        self.config = config or Config()
        self.analytics_dir = Path(analytics_dir or self.config.ANALYTICS_DIR)
        self.logger = logging.getLogger('phase9.storage.analytics')
        
        # Ensure analytics directory exists
        self.analytics_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.debug(f"Analytics storage initialized at: {self.analytics_dir}")
    
    def generate_daily_report(self, 
                             date: Optional[str] = None,
                             progress_storage: Optional[ProgressStorage] = None,
                             event_storage: Optional[EventStorage] = None) -> str:
        """
        Generate comprehensive daily report in JSON format.
        
        Args:
            date: Report date in YYYY-MM-DD format (None for today)
            progress_storage: ProgressStorage instance for stats (None to create new)
            event_storage: EventStorage instance for error analysis (None to create new)
            
        Returns:
            Report file path
            
        Raises:
            Exception: If report generation fails
        """
        # Use today's date if not specified
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        # Initialize storage components if not provided
        if progress_storage is None:
            progress_storage = ProgressStorage(config=self.config)
        if event_storage is None:
            event_storage = EventStorage(config=self.config)
        
        try:
            # Gather all report data
            stats = progress_storage.get_stats()
            error_summary = self._analyze_errors_from_events(date, event_storage)
            performance_metrics = self._calculate_performance_metrics(stats, date)
            
            # Build complete report structure (architect-specified format)
            report = {
                "date": date,
                "generated_at": datetime.now().isoformat(),
                "stats": {
                    "total_articles": stats.get('total_articles', 0),
                    "processed_count": stats.get('processed_count', 0),
                    "success_count": stats.get('success_count', 0),
                    "failed_count": stats.get('failed_count', 0),
                    "success_rate": stats.get('success_rate', 0.0),
                    "processing_count": stats.get('processing_count', 0),
                    "pending_count": stats.get('pending_count', 0)
                },
                "error_summary": error_summary,
                "performance_metrics": performance_metrics,
                "token_usage": {
                    "total_input_tokens": stats.get('total_input_tokens', 0),
                    "total_output_tokens": stats.get('total_output_tokens', 0),
                    "total_tokens": stats.get('total_tokens', 0),
                    "avg_input_tokens": stats.get('avg_input_tokens', 0.0),
                    "avg_output_tokens": stats.get('avg_output_tokens', 0.0),
                    "estimated_cost_usd": stats.get('estimated_cost_usd', 0.0)
                },
                "system_info": {
                    "generator": "Phase9 Analytics",
                    "version": "Epic7",
                    "config_snapshot": self._get_config_snapshot()
                }
            }
            
            # Save to JSON file
            report_path = self.save_daily_report(date, report)
            
            self.logger.info(f"Generated daily report for {date}: {report_path}")
            return report_path
            
        except Exception as e:
            self.logger.error(f"Failed to generate daily report for {date}: {e}")
            raise
    
    def save_daily_report(self, 
                         date: str,
                         report_data: Dict[str, Any]) -> str:
        """
        Save report data to JSON file.
        
        Args:
            date: Report date YYYY-MM-DD
            report_data: Complete report data structure
            
        Returns:
            Saved report file path
        """
        try:
            # Generate filename
            filename = f"report_{date}.json"
            filepath = self.analytics_dir / filename
            
            # Write JSON with proper formatting
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, indent=2, ensure_ascii=False)
            
            self.logger.debug(f"Saved daily report to: {filepath}")
            return str(filepath)
            
        except OSError as e:
            self.logger.error(f"Failed to save daily report to {filepath}: {e}")
            raise
    
    def _analyze_errors_from_events(self, date: str, event_storage: EventStorage) -> Dict[str, int]:
        """
        Analyze error patterns from event logs for the specified date.
        
        Args:
            date: Date to analyze (YYYY-MM-DD)
            event_storage: EventStorage instance to read from
            
        Returns:
            Dictionary with error type counts
        """
        try:
            error_counts = Counter()
            
            # Read from all event log categories for the date
            categories = ['system', 'crawl', 'llm', 'storage']
            
            for category in categories:
                log_file = event_storage.logs_dir / category / f"events-{date}.jsonl"
                
                if not log_file.exists():
                    continue
                    
                with open(log_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            event = json.loads(line.strip())
                            
                            # Count failed events
                            if 'failed' in event.get('type', '').lower():
                                # Extract error type from context
                                ctx = event.get('ctx', {})
                                error_type = ctx.get('error_type', 'UNKNOWN_ERROR')
                                error_counts[error_type] += 1
                                
                        except json.JSONDecodeError:
                            continue  # Skip malformed lines
            
            return dict(error_counts)
            
        except Exception as e:
            self.logger.warning(f"Failed to analyze errors from events for {date}: {e}")
            return {}
    
    def _calculate_performance_metrics(self, stats: Dict[str, Any], date: str) -> Dict[str, float]:
        """
        Calculate performance metrics from statistics.
        
        Args:
            stats: Statistics from ProgressStorage
            date: Report date for reference
            
        Returns:
            Dictionary with performance metrics
        """
        return {
            "avg_processing_time": stats.get('avg_processing_seconds', 0.0),
            "total_processed": stats.get('processed_count', 0),
            "articles_per_hour": self._calculate_throughput(stats),
            "success_rate_percent": stats.get('success_rate', 0.0),
            "completion_rate_percent": stats.get('processed_rate', 0.0),
            "total_runtime_hours": self._estimate_total_runtime(stats)
        }
    
    def _calculate_throughput(self, stats: Dict[str, Any]) -> float:
        """Calculate processing throughput in articles per hour."""
        avg_seconds = stats.get('avg_processing_seconds', 0)
        if avg_seconds > 0:
            return round(3600 / avg_seconds, 2)  # Articles per hour
        return 0.0
    
    def _estimate_total_runtime(self, stats: Dict[str, Any]) -> float:
        """Estimate total processing runtime in hours."""
        total_articles = stats.get('completed_articles', 0)
        avg_seconds = stats.get('avg_processing_seconds', 0)
        
        if total_articles > 0 and avg_seconds > 0:
            total_seconds = total_articles * avg_seconds
            return round(total_seconds / 3600, 2)  # Convert to hours
        return 0.0
    
    def _get_config_snapshot(self) -> Dict[str, Any]:
        """Get masked configuration snapshot for report metadata."""
        return {
            "llm_provider": self.config.LLM_PROVIDER,
            "llm_model": self.config.LLM_MODEL,
            "crawl_timeout": self.config.CRAWL_TIMEOUT,
            "crawl_retries": self.config.CRAWL_RETRIES,
            "enable_event_logging": self.config.ENABLE_EVENT_LOGGING,
            "report_generation": self.config.REPORT_GENERATION,
            "log_level": self.config.LOG_LEVEL
        }
    
    def get_recent_reports(self, days: int = 7) -> List[Dict[str, Any]]:
        """
        Get list of recent report files.
        
        Args:
            days: Number of recent days to include
            
        Returns:
            List of report metadata dictionaries
        """
        try:
            reports = []
            
            # Look for report files in the last N days
            for i in range(days):
                date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
                filename = f"report_{date}.json"
                filepath = self.analytics_dir / filename
                
                if filepath.exists():
                    stat = filepath.stat()
                    reports.append({
                        'date': date,
                        'filepath': str(filepath),
                        'size_bytes': stat.st_size,
                        'created_at': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                        'modified_at': datetime.fromtimestamp(stat.st_mtime).isoformat()
                    })
            
            return sorted(reports, key=lambda x: x['date'], reverse=True)
            
        except Exception as e:
            self.logger.error(f"Failed to get recent reports: {e}")
            return []
    
    def load_report(self, date: str) -> Optional[Dict[str, Any]]:
        """
        Load existing report for specified date.
        
        Args:
            date: Report date YYYY-MM-DD
            
        Returns:
            Report data dictionary or None if not found
        """
        try:
            filename = f"report_{date}.json"
            filepath = self.analytics_dir / filename
            
            if not filepath.exists():
                return None
                
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
                
        except Exception as e:
            self.logger.error(f"Failed to load report for {date}: {e}")
            return None
    
    def cleanup_old_reports(self, keep_days: int = 30) -> int:
        """
        Clean up old report files beyond specified retention period.
        
        Args:
            keep_days: Number of days to retain reports
            
        Returns:
            Number of files deleted
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=keep_days)
            deleted_count = 0
            
            for filepath in self.analytics_dir.glob("report_*.json"):
                if filepath.stat().st_mtime < cutoff_date.timestamp():
                    filepath.unlink()
                    deleted_count += 1
                    
            if deleted_count > 0:
                self.logger.info(f"Cleaned up {deleted_count} old report files")
                
            return deleted_count
            
        except Exception as e:
            self.logger.error(f"Failed to cleanup old reports: {e}")
            return 0