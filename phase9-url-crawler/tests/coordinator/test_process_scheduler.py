"""
Tests for coordinator.process_scheduler - task coordination, state management, workflow
"""

import pytest
import sys
from unittest.mock import MagicMock, call
from pathlib import Path

# Ensure repository root is on sys.path for `import src.*`
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.coordinator.process_scheduler import ProcessScheduler
from src.models import URLRecord
from datetime import datetime


@pytest.fixture
def mock_components():
    """Create mock components for dependency injection"""
    mock_sqlite_reader = MagicMock()
    mock_web_crawler = MagicMock()
    mock_llm_client = MagicMock()
    mock_prompt_loader = MagicMock()
    mock_raw_storage = MagicMock()
    mock_processed_storage = MagicMock()
    
    # Setup mock prompt loader behavior
    mock_prompt_loader.load_template.return_value = "Extract key information from {content}"
    mock_prompt_loader.build_prompt.return_value = "Extract key information from test content"
    
    return {
        'sqlite_reader': mock_sqlite_reader,
        'web_crawler': mock_web_crawler,
        'llm_client': mock_llm_client,
        'prompt_loader': mock_prompt_loader,
        'raw_storage': mock_raw_storage,
        'processed_storage': mock_processed_storage
    }


@pytest.fixture
def sample_articles():
    """Sample URLRecord list for testing"""
    return [
        URLRecord(
            id=1,
            title="Test Article 1",
            url="https://example.com/1",
            published=datetime.now(),
            result="relevant",
            confidence="high"
        ),
        URLRecord(
            id=2,
            title="Test Article 2", 
            url="https://example.com/2",
            published=datetime.now(),
            result="relevant",
            confidence="high"
        )
    ]


class TestProcessScheduler:
    """Test cases for ProcessScheduler"""
    
    @pytest.mark.unit
    def test_dependency_injection(self, mock_components):
        """Test ProcessScheduler accepts all required components"""
        scheduler = ProcessScheduler(**mock_components, project='test_project')
        
        assert scheduler.sqlite_reader == mock_components['sqlite_reader']
        assert scheduler.web_crawler == mock_components['web_crawler'] 
        assert scheduler.llm_client == mock_components['llm_client']
        assert scheduler.prompt_loader == mock_components['prompt_loader']
        assert scheduler.raw_storage == mock_components['raw_storage']
        assert scheduler.processed_storage == mock_components['processed_storage']
        assert scheduler.project == 'test_project'
    
    @pytest.mark.unit
    def test_get_next_article_success(self, mock_components, sample_articles):
        """Test get_next_article returns next pending article"""
        scheduler = ProcessScheduler(**mock_components)
        scheduler._articles_queue = sample_articles
        scheduler._current_index = 0
        
        next_article = scheduler.get_next_article()
        
        assert next_article == sample_articles[0]
        assert next_article.id == 1
    
    @pytest.mark.unit
    def test_get_next_article_no_pending(self, mock_components, sample_articles):
        """Test get_next_article returns None when no pending articles"""
        scheduler = ProcessScheduler(**mock_components)
        scheduler._articles_queue = sample_articles
        scheduler._current_index = len(sample_articles)  # Past the end
        
        next_article = scheduler.get_next_article()
        
        assert next_article is None
    
    @pytest.mark.unit 
    def test_mark_completed_success(self, mock_components):
        """Test mark_completed successfully marks article as completed"""
        scheduler = ProcessScheduler(**mock_components)
        
        scheduler.mark_completed(article_id=1, success=True)
        
        assert scheduler.stats['success'] == 1
        assert scheduler.stats['failed'] == 0
        assert scheduler.stats['total'] == 1
    
    @pytest.mark.unit
    def test_mark_failed_with_error_message(self, mock_components):
        """Test mark_failed records error message and sets failed status"""
        scheduler = ProcessScheduler(**mock_components)
        
        scheduler.mark_failed(article_id=1, error="Network timeout")
        
        assert scheduler.stats['failed'] == 1
        assert scheduler.stats['success'] == 0
        assert scheduler.stats['total'] == 1
    
    @pytest.mark.unit
    def test_get_stats(self, mock_components, sample_articles):
        """Test get_stats returns correct statistics"""
        scheduler = ProcessScheduler(**mock_components)
        scheduler._articles_queue = sample_articles
        scheduler._current_index = 1
        scheduler.stats = {'success': 1, 'failed': 0, 'total': 1}
        
        stats = scheduler.get_stats()
        
        expected_stats = {
            'total_articles': 2,
            'processed_count': 1,
            'success_count': 1,
            'failed_count': 0,
            'remaining_count': 1
        }
        
        assert stats == expected_stats
    
    @pytest.mark.unit
    def test_component_interaction_sequence(self, mock_components, sample_articles):
        """Test correct interaction sequence: SQLiteReader -> WebCrawler -> LLMClient -> Storage"""
        # Setup mocks - context manager returns the reader itself
        mock_components['sqlite_reader'].__enter__ = MagicMock(return_value=mock_components['sqlite_reader'])
        mock_components['sqlite_reader'].__exit__ = MagicMock(return_value=None)
        mock_components['sqlite_reader'].query.return_value = sample_articles[:1]
        
        # Mock successful crawl
        mock_crawl_result = MagicMock()
        mock_crawl_result.status = 'success'
        mock_crawl_result.markdown = 'Test markdown content'
        mock_components['web_crawler'].crawl.return_value = mock_crawl_result
        
        # Mock successful LLM processing
        mock_llm_result = MagicMock()
        mock_llm_result.status = 'success'
        mock_llm_result.processed_content = 'Processed content'
        mock_components['llm_client'].call_API.return_value = mock_llm_result
        
        # Mock storage
        mock_components['raw_storage'].save_markdown_file.return_value = '/path/to/raw.md'
        mock_components['processed_storage'].save_processed_file.return_value = '/path/to/processed.md'
        
        scheduler = ProcessScheduler(**mock_components, project='test')
        
        # Execute batch processing
        stats = scheduler.process_batch(confidence_filter=['high'], limit=1)
        
        # Verify call sequence
        mock_components['sqlite_reader'].query.assert_called_once()
        mock_components['web_crawler'].crawl.assert_called_once_with('https://example.com/1')
        mock_components['prompt_loader'].load_template.assert_called_once()
        mock_components['prompt_loader'].build_prompt.assert_called_once()
        mock_components['llm_client'].call_API.assert_called_once()
        mock_components['raw_storage'].save_markdown_file.assert_called_once()
        mock_components['processed_storage'].save_processed_file.assert_called_once()
        
        # Verify stats
        assert stats['success_count'] == 1
        assert stats['failed_count'] == 0
    
    @pytest.mark.unit 
    def test_error_isolation(self, mock_components, sample_articles):
        """Test single article failure doesn't affect processing of next articles"""
        # Setup: first article will fail, second should succeed
        mock_components['sqlite_reader'].__enter__ = MagicMock(return_value=mock_components['sqlite_reader'])
        mock_components['sqlite_reader'].__exit__ = MagicMock(return_value=None)
        mock_components['sqlite_reader'].query.return_value = sample_articles
        
        def side_effect_crawl(url):
            if url == "https://example.com/1":
                # First article fails
                mock_result = MagicMock()
                mock_result.status = 'failed'
                mock_result.error = 'Network error'
                return mock_result
            else:
                # Second article succeeds
                mock_result = MagicMock()
                mock_result.status = 'success'
                mock_result.markdown = 'Success content'
                return mock_result
                
        mock_components['web_crawler'].crawl.side_effect = side_effect_crawl
        
        # Mock successful LLM for second article
        mock_llm_result = MagicMock()
        mock_llm_result.status = 'success' 
        mock_llm_result.processed_content = 'Processed'
        mock_components['llm_client'].call_API.return_value = mock_llm_result
        
        mock_components['raw_storage'].save_markdown_file.return_value = '/path/raw.md'
        mock_components['processed_storage'].save_processed_file.return_value = '/path/processed.md'
        
        scheduler = ProcessScheduler(**mock_components)
        
        # Execute processing
        stats = scheduler.process_batch(confidence_filter=['high'])
        
        # Verify: First failed, second succeeded
        assert stats['success_count'] == 1
        assert stats['failed_count'] == 1
        assert stats['processed_count'] == 2
        
        # Verify both articles were attempted
        assert mock_components['web_crawler'].crawl.call_count == 2