import os
import json
import logging
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

from config_manager import ConfigManager
from content_analyzer import analyze_content, compare_stats, format_stats_summary, format_comparison_summary
from llm_client import LLMClient, CleaningResult


@dataclass
class FileProcessingStats:
    file_name: str
    start_time: datetime
    end_time: Optional[datetime] = None
    success: bool = False
    error_message: Optional[str] = None
    
    # Token usage
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    processing_time: float = 0.0
    
    # Content analysis
    before_stats: Optional[Dict] = None
    after_stats: Optional[Dict] = None
    comparison: Optional[Dict] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'file_name': self.file_name,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'success': self.success,
            'error_message': self.error_message,
            'tokens': {
                'input_tokens': self.input_tokens,
                'output_tokens': self.output_tokens,
                'total_tokens': self.total_tokens
            },
            'processing_time': self.processing_time,
            'before_stats': self.before_stats,
            'after_stats': self.after_stats,
            'comparison': self.comparison
        }


@dataclass
class ProcessingSummary:
    session_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    total_files: int = 0
    success_count: int = 0
    failure_count: int = 0
    skipped_count: int = 0
    total_tokens: int = 0
    total_time: float = 0.0
    files: List[FileProcessingStats] = None
    
    def __post_init__(self):
        if self.files is None:
            self.files = []
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'session_id': self.session_id,
            'timestamp': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'total_files': self.total_files,
            'success_count': self.success_count,
            'failure_count': self.failure_count,
            'skipped_count': self.skipped_count,
            'total_tokens': self.total_tokens,
            'total_time_seconds': self.total_time,
            'files': [f.to_dict() for f in self.files]
        }


class LLMCleaningProcessor:
    def __init__(self, config_manager: ConfigManager):
        self.config = config_manager
        self.logger = self._setup_logging()
        
        # Initialize LLM client
        llm_params = self.config.get_llm_params()
        api_key = self.config.get_openai_api_key()
        
        self.llm_client = LLMClient(
            api_key=api_key,
            model=llm_params['model'],
            temperature=llm_params['temperature'],
            max_completion_tokens=llm_params['max_completion_tokens'],
            base_url=llm_params['base_url'],
            timeout=llm_params['timeout']
        )
        
        # Load system prompt
        self.system_prompt = self.config.get_prompt_template()
    
    def _setup_logging(self) -> logging.Logger:
        logger = logging.getLogger(__name__)
        logger.setLevel(getattr(logging, self.config.config.logging.level))
        
        if not logger.handlers:
            # Console handler
            console_handler = logging.StreamHandler()
            console_formatter = logging.Formatter(
                '%(asctime)s [%(levelname)s] %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            console_handler.setFormatter(console_formatter)
            logger.addHandler(console_handler)
            
            # File handler
            log_dir = self.config.get_absolute_path(self.config.config.paths.log_dir)
            log_dir.mkdir(exist_ok=True)
            
            log_file = log_dir / f"processing_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setFormatter(console_formatter)
            logger.addHandler(file_handler)
        
        return logger
    
    def _get_file_list(self) -> List[Path]:
        """Scan input directory for markdown files"""
        input_dir = self.config.get_absolute_path(self.config.config.paths.input_dir)
        
        if not input_dir.exists():
            raise FileNotFoundError(f"Input directory not found: {input_dir}")
        
        md_files = list(input_dir.glob("*.md"))
        self.logger.info(f"Found {len(md_files)} markdown files in {input_dir}")
        return md_files
    
    def _is_already_processed(self, input_file: Path) -> bool:
        """Check if output file already exists (resume capability)"""
        output_dir = self.config.get_absolute_path(self.config.config.paths.output_dir)
        output_file = output_dir / input_file.name
        return output_file.exists()
    
    def _process_single_file(self, input_file: Path) -> FileProcessingStats:
        """Process a single markdown file"""
        stats = FileProcessingStats(
            file_name=input_file.name,
            start_time=datetime.now()
        )
        
        try:
            self.logger.info(f"Processing: {input_file.name}")
            
            # Read input file
            with open(input_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Analyze content before cleaning
            before_stats = analyze_content(content)
            stats.before_stats = before_stats.to_dict()
            self.logger.debug(f"Before cleaning - {format_stats_summary(before_stats)}")
            
            # Clean content with LLM
            result: CleaningResult = self.llm_client.clean_content(content, self.system_prompt)
            
            if not result.success:
                stats.success = False
                stats.error_message = result.error_message
                self.logger.error(f"Failed to clean {input_file.name}: {result.error_message}")
                return stats
            
            # Analyze content after cleaning
            after_stats = analyze_content(result.cleaned_content)
            stats.after_stats = after_stats.to_dict()
            
            # Generate comparison
            comparison = compare_stats(before_stats, after_stats)
            stats.comparison = comparison.to_dict()
            
            self.logger.debug(f"After cleaning - {format_stats_summary(after_stats)}")
            self.logger.debug(format_comparison_summary(comparison))
            
            # Update token usage
            if result.token_usage:
                stats.input_tokens = result.token_usage.prompt_tokens
                stats.output_tokens = result.token_usage.completion_tokens
                stats.total_tokens = result.token_usage.total_tokens
            
            stats.processing_time = result.processing_time
            
            # Save cleaned content
            output_dir = self.config.get_absolute_path(self.config.config.paths.output_dir)
            output_dir.mkdir(exist_ok=True)
            
            output_file = output_dir / input_file.name
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(result.cleaned_content)
            
            stats.success = True
            self.logger.info(f"Successfully processed: {input_file.name} "
                           f"({stats.total_tokens} tokens, {stats.processing_time:.2f}s)")
            
        except FileNotFoundError as e:
            stats.error_message = f"File not found: {e}"
            self.logger.error(stats.error_message)
        except Exception as e:
            stats.error_message = f"Unexpected error: {str(e)}"
            self.logger.error(f"Error processing {input_file.name}: {stats.error_message}")
        
        finally:
            stats.end_time = datetime.now()
        
        return stats
    
    def _save_session_log(self, summary: ProcessingSummary):
        """Save processing summary to JSON log"""
        if not self.config.config.logging.enable_stats:
            return
        
        log_dir = self.config.get_absolute_path(self.config.config.paths.log_dir)
        log_file = log_dir / f"session_{summary.session_id}.json"
        
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(summary.to_dict(), f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Session log saved: {log_file}")
    
    def process_all_files(self) -> ProcessingSummary:
        """Main processing function"""
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        summary = ProcessingSummary(
            session_id=session_id,
            start_time=datetime.now()
        )
        
        try:
            # Get file list
            file_list = self._get_file_list()
            summary.total_files = len(file_list)
            
            if not file_list:
                self.logger.warning("No markdown files found to process")
                return summary
            
            # Process each file
            for input_file in file_list:
                if self._is_already_processed(input_file):
                    self.logger.info(f"Skipping already processed: {input_file.name}")
                    summary.skipped_count += 1
                    continue
                
                file_stats = self._process_single_file(input_file)
                summary.files.append(file_stats)
                
                if file_stats.success:
                    summary.success_count += 1
                    summary.total_tokens += file_stats.total_tokens
                    summary.total_time += file_stats.processing_time
                else:
                    summary.failure_count += 1
            
            # Final summary
            self.logger.info(f"Processing completed: {summary.success_count} success, "
                           f"{summary.failure_count} failed, {summary.skipped_count} skipped")
            self.logger.info(f"Total tokens used: {summary.total_tokens}")
            self.logger.info(f"Total processing time: {summary.total_time:.2f}s")
            
            # Print LLM client statistics
            client_stats = self.llm_client.get_usage_stats()
            self.logger.info(f"LLM Client stats: {client_stats}")
            
        finally:
            summary.end_time = datetime.now()
            self._save_session_log(summary)
        
        return summary


def main(input_dir: str = None, output_dir: str = None, config_path: str = None) -> ProcessingSummary:
    """Main entry point"""
    try:
        # Initialize configuration
        config_manager = ConfigManager(config_path or "config/settings.yaml")
        
        # Override paths if provided
        if input_dir:
            config_manager.config.paths.input_dir = input_dir
        if output_dir:
            config_manager.config.paths.output_dir = output_dir
        
        # Initialize processor and run
        processor = LLMCleaningProcessor(config_manager)
        return processor.process_all_files()
        
    except Exception as e:
        print(f"Fatal error: {e}")
        raise


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="LLM Content Cleaning System")
    parser.add_argument("--input", help="Input directory path")
    parser.add_argument("--output", help="Output directory path")
    parser.add_argument("--config", help="Configuration file path")
    
    args = parser.parse_args()
    
    summary = main(args.input, args.output, args.config)
    print(f"\nProcessing completed! Session ID: {summary.session_id}")
    print(f"Results: {summary.success_count} success, {summary.failure_count} failed, {summary.skipped_count} skipped")