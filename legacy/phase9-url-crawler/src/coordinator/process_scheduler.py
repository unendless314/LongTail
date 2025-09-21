"""ProcessScheduler - 處理協調"""

import logging
import time
from contextlib import contextmanager
from typing import Optional, Dict, List, Any
from src.input.sqlite_reader import SQLiteReader
from src.crawl.web_crawler import WebCrawler
from src.llm.api_client import LLMClient
from src.llm.prompt_loader import PromptLoader
from src.storage.raw_storage import RawStorage
from src.storage.processed_storage import ProcessedStorage
from src.storage.event_storage import EventStorage
from src.storage.progress_storage import ProgressStorage
from src.analytics.events import RunContext, EventType, EventLevel
from src.models import URLRecord


class ProcessScheduler:
    """處理流程協調器 - 統一協調各組件，控制處理流程"""
    
    def __init__(self, 
                 sqlite_reader: SQLiteReader,
                 web_crawler: WebCrawler,
                 llm_client: LLMClient,
                 prompt_loader: PromptLoader,
                 raw_storage: RawStorage,
                 processed_storage: ProcessedStorage,
                 event_storage: Optional[EventStorage] = None,
                 progress_storage: Optional[ProgressStorage] = None,
                 project: Optional[str] = 'general'):
        """
        初始化處理協調器
        
        Args:
            sqlite_reader: 數據庫讀取器
            web_crawler: 網頁爬取器
            llm_client: LLM API 客戶端
            prompt_loader: Prompt 模板載入器
            raw_storage: 原始內容存儲
            processed_storage: 處理結果存儲
            event_storage: 事件日誌存儲 (Epic 7)
            progress_storage: 進度追蹤存儲 (Epic 7)
            project: 項目名稱，用於檔案命名（預設 'general'）
        """
        self.sqlite_reader = sqlite_reader
        self.web_crawler = web_crawler
        self.llm_client = llm_client
        self.prompt_loader = prompt_loader
        self.raw_storage = raw_storage
        self.processed_storage = processed_storage
        self.project = project
        
        # Epic 7 observability components (optional for backward compatibility)
        self.event_storage = event_storage
        self.progress_storage = progress_storage
        self.run_context = RunContext() if event_storage or progress_storage else None
        
        # 內部狀態管理
        self._articles_queue: List[URLRecord] = []
        self._current_index = 0
        self.stats = {'success': 0, 'failed': 0, 'total': 0}
        
        # 日誌器
        self.logger = logging.getLogger('phase9.coordinator.process_scheduler')
    
    def process_batch(self, 
                     confidence_filter: Optional[List[str]] = None,
                     result_filter: Optional[List[str]] = None,
                     limit: Optional[int] = None) -> Dict[str, Any]:
        """
        批量處理主流程
        
        Args:
            confidence_filter: 信心度篩選條件
            result_filter: 結果篩選條件  
            limit: 限制處理數量
            
        Returns:
            處理統計結果字典
        """
        self.logger.info("Starting batch processing")
        self.logger.info(f"Filters - confidence: {confidence_filter}, result: {result_filter}, limit: {limit}")
        
        # Generate batch ID and log batch started event
        batch_id = None
        if self.run_context:
            batch_id = self.run_context.new_batch()
            
        try:
            # 1. 預載入文章清單
            self._load_articles(confidence_filter, result_filter, limit)
            
            if not self._articles_queue:
                self.logger.warning("No articles found matching the criteria")
                return self.get_stats()
            
            self.logger.info(f"Loaded {len(self._articles_queue)} articles for processing")
            
            # Log batch started event
            self._log_batch_started(len(self._articles_queue), confidence_filter, result_filter, limit)
            
            # 2. 逐一處理每篇文章
            while self._current_index < len(self._articles_queue):
                article = self._articles_queue[self._current_index]
                
                try:
                    self.logger.info(f"Processing article {self._current_index + 1}/{len(self._articles_queue)}: {article.id}")
                    success = self._process_single_article(article)
                    
                    if success:
                        self.mark_completed(article.id, True)
                    else:
                        self.mark_failed(article.id, "Processing failed")
                        
                except Exception as e:
                    self.logger.error(f"Error processing article {article.id}: {e}")
                    self.mark_failed(article.id, str(e))
                
                self._current_index += 1
            
            # Log batch completed event
            stats = self.get_stats()
            self._log_batch_completed(stats)
            
            self.logger.info("Batch processing completed")
            return stats
            
        except Exception as e:
            self.logger.error(f"Batch processing failed: {e}")
            raise
    
    def get_next_article(self) -> Optional[URLRecord]:
        """
        獲取下一個待處理的文章
        
        Returns:
            下一個 URLRecord 或 None（無更多文章）
        """
        if self._current_index >= len(self._articles_queue):
            return None
            
        return self._articles_queue[self._current_index]
    
    def mark_completed(self, article_id: int, success: bool) -> None:
        """
        標記文章處理完成
        
        Args:
            article_id: 文章 ID
            success: 處理是否成功
            
        Note:
            目前主要在成功時調用此方法 (success=True)，失敗情況使用 mark_failed()。
            success 參數保留供未來擴展使用（如部分成功的情況）。
        """
        if success:
            self.stats['success'] += 1
            self.logger.debug(f"Article {article_id} marked as completed successfully")
        else:
            self.stats['failed'] += 1
            self.logger.debug(f"Article {article_id} marked as completed with failure")
        
        self.stats['total'] = self.stats['success'] + self.stats['failed']
        
    def mark_failed(self, article_id: int, error: str) -> None:
        """
        標記文章處理失敗
        
        Args:
            article_id: 文章 ID
            error: 錯誤訊息
        """
        self.stats['failed'] += 1
        self.stats['total'] = self.stats['success'] + self.stats['failed']
        self.logger.error(f"Article {article_id} failed: {error}")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        獲取處理統計
        
        Returns:
            包含統計數據的字典
        """
        return {
            'total_articles': len(self._articles_queue),
            'processed_count': self.stats['total'],
            'success_count': self.stats['success'],
            'failed_count': self.stats['failed'],
            'remaining_count': len(self._articles_queue) - self._current_index
        }
    
    def _load_articles(self, 
                      confidence_filter: Optional[List[str]] = None,
                      result_filter: Optional[List[str]] = None, 
                      limit: Optional[int] = None) -> None:
        """
        預載入文章清單
        
        Args:
            confidence_filter: 信心度篩選
            result_filter: 結果篩選
            limit: 數量限制
        """
        self.logger.debug("Loading articles from database")
        
        # 查詢數據庫 - 使用上下文管理器確保連線正確管理
        with self.sqlite_reader as reader:
            articles = reader.query(
                result=result_filter,
                confidence=confidence_filter,
                limit=limit
            )
            
        self._articles_queue = articles
        self._current_index = 0
        
        self.logger.debug(f"Loaded {len(articles)} articles into processing queue")
    
    def _process_single_article(self, article: URLRecord) -> bool:
        """
        單個 URL 處理流程：SQLiteReader → WebCrawler → LLMClient → Storage
        使用觀察性上下文管理器記錄事件和進度
        
        Args:
            article: 要處理的文章記錄
            
        Returns:
            處理是否成功
        """
        with self._article_processing_context(article) as ctx:
            try:
                self.logger.debug(f"Starting processing for article {article.id}: {article.url}")
                
                # 1. 爬取網頁內容
                crawl_result = self.web_crawler.crawl(article.url)
                if crawl_result.status != 'success':
                    ctx.log_crawl_failed(error_type=crawl_result.error or "UNKNOWN_ERROR", 
                                       error_message=f"Crawl failed: {crawl_result.error}")
                    self.logger.error(f"Crawl failed for article {article.id}: {crawl_result.error}")
                    return False
                    
                ctx.log_crawl_success()
                self.logger.debug(f"Crawl successful for article {article.id}")
                
                # 2. LLM 處理（使用 PromptLoader 載入模板）
                prompt_template = self.prompt_loader.load_template()  # 使用預設模板
                prompt = self.prompt_loader.build_prompt(prompt_template, {
                    'content': crawl_result.markdown,
                    'project': self.project,
                    'title': article.title
                })
                
                # Get token usage for tracking
                token_usage = self.llm_client.get_token_usage(prompt, "")  # Estimate input tokens
                
                llm_result = self.llm_client.call_API(
                    content=crawl_result.markdown,
                    prompt=prompt
                )
                
                if llm_result.status != 'success':
                    ctx.log_llm_failed(error_type=llm_result.error or "UNKNOWN_ERROR",
                                     error_message=f"LLM processing failed: {llm_result.error}")
                    self.logger.error(f"LLM processing failed for article {article.id}: {llm_result.error}")
                    return False
                    
                # Calculate actual token usage (rough estimation)
                output_tokens = self.llm_client.get_token_usage("", llm_result.processed_content)
                ctx.log_llm_success(
                    input_tokens=token_usage.get('prompt_tokens', 0),
                    output_tokens=output_tokens.get('completion_tokens', 0)
                )
                self.logger.debug(f"LLM processing successful for article {article.id}")
                
                # 3. 存儲原始內容
                raw_path = self.raw_storage.save_markdown_file(
                    article_id=article.id,
                    content=crawl_result.markdown,
                    title=article.title,
                    project=self.project
                )
                ctx.log_raw_storage_success(file_path=raw_path)
                self.logger.debug(f"Raw content saved: {raw_path}")
                
                # 4. 存儲處理結果
                processed_path = self.processed_storage.save_processed_file(
                    article_id=article.id,
                    content=llm_result.processed_content,
                    title=article.title,
                    project=self.project
                )
                ctx.log_processed_storage_success(file_path=processed_path)
                self.logger.debug(f"Processed content saved: {processed_path}")
                
                return True
                
            except Exception as e:
                ctx.log_process_failed(error_message=str(e))
                self.logger.error(f"Single article processing failed for {article.id}: {e}")
                return False
    
    @contextmanager
    def _article_processing_context(self, article: URLRecord):
        """
        Context manager for single article processing with observability.
        Architect requirement: Use context manager for unified event sending.
        """
        start_time = time.time()
        
        # Create processing context helper
        ctx = _ProcessingContext(
            article=article,
            run_context=self.run_context,
            event_storage=self.event_storage,
            progress_storage=self.progress_storage,
            logger=self.logger
        )
        
        try:
            # Log process started and update progress to processing
            ctx.log_process_started()
            yield ctx
            
            # If we reach here, processing was successful
            processing_time = time.time() - start_time
            ctx.log_process_completed(processing_time, success=True)
            
        except Exception:
            # Processing failed
            processing_time = time.time() - start_time  
            ctx.log_process_completed(processing_time, success=False)
            raise
    
    def _log_batch_started(self, total_articles: int, confidence_filter: Optional[List[str]], 
                          result_filter: Optional[List[str]], limit: Optional[int]) -> None:
        """Log batch started event with filter conditions."""
        if not self.event_storage or not self.run_context:
            return
            
        try:
            context = {
                'total_articles': total_articles,
                'confidence_filter': confidence_filter,
                'result_filter': result_filter,
                'limit': limit
            }
            
            self.event_storage.log_batch_event(
                event_type=EventType.BATCH_STARTED,
                run_id=self.run_context.run_id,
                batch_id=self.run_context.get_current_batch_id() or "unknown",
                context=context
            )
        except Exception as e:
            # Architect requirement: Event logging failure should not interrupt main flow
            self.logger.warning(f"Failed to log batch started event: {e}")
    
    def _log_batch_completed(self, stats: Dict[str, Any]) -> None:
        """Log batch completed event with final statistics."""
        if not self.event_storage or not self.run_context:
            return
            
        try:
            self.event_storage.log_batch_event(
                event_type=EventType.BATCH_COMPLETED,
                run_id=self.run_context.run_id,
                batch_id=self.run_context.get_current_batch_id() or "unknown",
                context=stats
            )
        except Exception as e:
            # Architect requirement: Event logging failure should not interrupt main flow
            self.logger.warning(f"Failed to log batch completed event: {e}")


class _ProcessingContext:
    """
    Helper class for managing article processing context and observability.
    Encapsulates event logging and progress tracking for a single article.
    """
    
    def __init__(self, article: URLRecord, run_context: Optional[RunContext], 
                 event_storage: Optional[EventStorage], progress_storage: Optional[ProgressStorage],
                 logger: logging.Logger):
        self.article = article
        self.run_context = run_context
        self.event_storage = event_storage
        self.progress_storage = progress_storage
        self.logger = logger
        self.input_tokens = 0
        self.output_tokens = 0
    
    def log_process_started(self) -> None:
        """Log process started event and update progress status."""
        try:
            if self.event_storage and self.run_context:
                self.event_storage.log_process_started(
                    article_id=self.article.id,
                    url=self.article.url,
                    title=self.article.title,
                    run_id=self.run_context.run_id,
                    batch_id=self.run_context.get_current_batch_id() or "unknown"
                )
            
            if self.progress_storage and self.run_context:
                self.progress_storage.save_status(
                    article_id=self.article.id,
                    status="processing",
                    run_id=self.run_context.run_id
                )
        except Exception as e:
            self.logger.warning(f"Failed to log process started for article {self.article.id}: {e}")
    
    def log_process_completed(self, processing_time: float, success: bool) -> None:
        """Log process completed event and update final progress status."""
        try:
            if self.event_storage and self.run_context:
                self.event_storage.log_process_completed(
                    article_id=self.article.id,
                    unit_processing_time=processing_time,
                    success=success,
                    run_id=self.run_context.run_id,
                    batch_id=self.run_context.get_current_batch_id() or "unknown"
                )
            
            if self.progress_storage and self.run_context:
                self.progress_storage.save_status(
                    article_id=self.article.id,
                    status="success" if success else "failed",
                    input_tokens=self.input_tokens,
                    output_tokens=self.output_tokens,
                    run_id=self.run_context.run_id
                )
        except Exception as e:
            self.logger.warning(f"Failed to log process completed for article {self.article.id}: {e}")
    
    def log_process_failed(self, error_message: str) -> None:
        """Log process failed event with error details."""
        try:
            if self.progress_storage and self.run_context:
                self.progress_storage.save_status(
                    article_id=self.article.id,
                    status="failed",
                    error_message=error_message,
                    input_tokens=self.input_tokens,
                    output_tokens=self.output_tokens,
                    run_id=self.run_context.run_id
                )
        except Exception as e:
            self.logger.warning(f"Failed to log process failed for article {self.article.id}: {e}")
    
    def log_crawl_success(self) -> None:
        """Log crawl success event."""
        try:
            if self.event_storage and self.run_context:
                self.event_storage.log_crawl_event(
                    event_type=EventType.CRAWL_SUCCESS,
                    article_id=self.article.id,
                    run_id=self.run_context.run_id,
                    batch_id=self.run_context.get_current_batch_id() or "unknown",
                    context={'url': self.article.url}
                )
        except Exception as e:
            self.logger.warning(f"Failed to log crawl success for article {self.article.id}: {e}")
    
    def log_crawl_failed(self, error_type: str, error_message: str) -> None:
        """Log crawl failed event with error details."""
        try:
            if self.event_storage and self.run_context:
                self.event_storage.log_crawl_event(
                    event_type=EventType.CRAWL_FAILED,
                    article_id=self.article.id,
                    run_id=self.run_context.run_id,
                    batch_id=self.run_context.get_current_batch_id() or "unknown",
                    context={'url': self.article.url, 'error_type': error_type, 'error_message': error_message}
                )
        except Exception as e:
            self.logger.warning(f"Failed to log crawl failed for article {self.article.id}: {e}")
    
    def log_llm_success(self, input_tokens: int, output_tokens: int) -> None:
        """Log LLM success event with token usage."""
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        
        try:
            if self.event_storage and self.run_context:
                self.event_storage.log_llm_event(
                    event_type=EventType.LLM_SUCCESS,
                    article_id=self.article.id,
                    run_id=self.run_context.run_id,
                    batch_id=self.run_context.get_current_batch_id() or "unknown",
                    context={'input_tokens': input_tokens, 'output_tokens': output_tokens}
                )
        except Exception as e:
            self.logger.warning(f"Failed to log LLM success for article {self.article.id}: {e}")
    
    def log_llm_failed(self, error_type: str, error_message: str) -> None:
        """Log LLM failed event with error details."""
        try:
            if self.event_storage and self.run_context:
                self.event_storage.log_llm_event(
                    event_type=EventType.LLM_FAILED,
                    article_id=self.article.id,
                    run_id=self.run_context.run_id,
                    batch_id=self.run_context.get_current_batch_id() or "unknown",
                    context={'error_type': error_type, 'error_message': error_message}
                )
        except Exception as e:
            self.logger.warning(f"Failed to log LLM failed for article {self.article.id}: {e}")
    
    def log_raw_storage_success(self, file_path: str) -> None:
        """Log raw storage success event."""
        try:
            if self.event_storage and self.run_context:
                self.event_storage.log_storage_event(
                    event_type=EventType.RAW_STORAGE_SUCCESS,
                    article_id=self.article.id,
                    run_id=self.run_context.run_id,
                    batch_id=self.run_context.get_current_batch_id() or "unknown",
                    context={'file_path': file_path}
                )
        except Exception as e:
            self.logger.warning(f"Failed to log raw storage success for article {self.article.id}: {e}")
    
    def log_processed_storage_success(self, file_path: str) -> None:
        """Log processed storage success event."""
        try:
            if self.event_storage and self.run_context:
                self.event_storage.log_storage_event(
                    event_type=EventType.PROCESSED_STORAGE_SUCCESS,
                    article_id=self.article.id,
                    run_id=self.run_context.run_id,
                    batch_id=self.run_context.get_current_batch_id() or "unknown",
                    context={'file_path': file_path}
                )
        except Exception as e:
            self.logger.warning(f"Failed to log processed storage success for article {self.article.id}: {e}")
