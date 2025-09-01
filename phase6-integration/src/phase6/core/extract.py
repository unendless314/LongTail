"""
Text extraction from HTML content with content cleaning and compression.
"""
import os
import re
import gzip
import hashlib
import logging
from pathlib import Path
from typing import Optional, Dict, Any

from .contracts import ExtractResult, EMPTY_SHA256

logger = logging.getLogger(__name__)


def clean_html_stdlib(html_content: str) -> str:
    """Extract text from HTML using stdlib regex (fallback method)."""
    if not html_content:
        return ""
    
    # Remove script and style elements
    html_content = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', html_content, flags=re.IGNORECASE | re.DOTALL)
    
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', html_content)
    
    # Decode HTML entities (basic ones)
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&amp;', '&')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&quot;', '"')
    text = text.replace('&#39;', "'")
    
    # Clean up whitespace
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    
    return text


def clean_html_bs4(html_content: str) -> str:
    """Extract text from HTML using BeautifulSoup (preferred method)."""
    try:
        from bs4 import BeautifulSoup
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(['script', 'style', 'meta', 'link']):
            script.decompose()
        
        # Get text and clean up
        text = soup.get_text()
        
        # Clean up whitespace
        lines = [line.strip() for line in text.splitlines()]
        text = '\n'.join(line for line in lines if line)
        
        return text
        
    except ImportError:
        logger.debug("BeautifulSoup not available, falling back to regex extraction")
        return clean_html_stdlib(html_content)
    except Exception as e:
        logger.warning(f"BeautifulSoup extraction failed: {e}, falling back to regex")
        return clean_html_stdlib(html_content)


def normalize_text(text: str) -> str:
    """Normalize text for consistent checksum calculation."""
    if not text:
        return ""
    
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    
    # Remove excessive newlines
    text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)
    
    return text


def compute_text_checksum(text: str) -> str:
    """Compute SHA256 checksum of normalized text."""
    if not text:
        return EMPTY_SHA256
    
    normalized = normalize_text(text)
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


def get_content_path(checksum: str) -> str:
    """Get storage path for content based on checksum."""
    if not checksum or checksum == EMPTY_SHA256:
        return get_empty_content_path()
    
    content_root = os.getenv("CONTENT_ROOT", "data/content")
    # Use first 2 characters for directory sharding
    prefix = checksum[:2]
    filename = f"{checksum}.txt.gz"
    return str(Path(content_root) / prefix / filename)


def get_empty_content_path() -> str:
    """Get path for empty content placeholder."""
    # Use consistent hashed path for empty content
    content_root = os.getenv("CONTENT_ROOT", "data/content")
    prefix = EMPTY_SHA256[:2]
    filename = f"{EMPTY_SHA256}.txt.gz"
    return str(Path(content_root) / prefix / filename)


def save_content_compressed(content: str, file_path: str) -> bool:
    """Save content as compressed file."""
    try:
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with gzip.open(path, 'wt', encoding='utf-8') as f:
            f.write(content)
        
        return True
    except Exception as e:
        logger.error(f"Failed to save content to {file_path}: {e}")
        return False


def ensure_empty_placeholder():
    """Ensure empty content placeholder exists."""
    empty_path = get_empty_content_path()
    path = Path(empty_path)
    
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(path, 'wt', encoding='utf-8') as f:
            f.write("")  # Write empty content


class TextExtractor:
    """Text extractor with multiple strategies."""
    
    def __init__(self):
        self.max_content_length = int(os.getenv("MAX_CONTENT_LENGTH", "50000"))
    
    def extract(self, html_bytes: bytes, url: str) -> ExtractResult:
        """Extract and process text from HTML bytes."""
        try:
            # Decode HTML content
            try:
                html_content = html_bytes.decode('utf-8')
            except UnicodeDecodeError:
                try:
                    html_content = html_bytes.decode('utf-8', errors='replace')
                except Exception as e:
                    return ExtractResult(
                        success=False,
                        raw_text="",
                        clean_text="",
                        text_length=0,
                        checksum_sha256=EMPTY_SHA256,
                        content_path=get_empty_content_path(),
                        error_message=f"Failed to decode content: {e}"
                    )
            
            # Extract text - try BeautifulSoup first, fall back to regex
            raw_text = clean_html_bs4(html_content)
            
            # Apply content length limit
            if len(raw_text) > self.max_content_length:
                raw_text = raw_text[:self.max_content_length]
            
            # Normalize text
            clean_text = normalize_text(raw_text)
            text_length = len(clean_text)
            
            # Compute checksum
            checksum = compute_text_checksum(clean_text)
            
            # Determine content path
            content_path = get_content_path(checksum)
            
            # Save content (only if non-empty)
            save_success = True
            if clean_text and checksum != EMPTY_SHA256:
                save_success = save_content_compressed(clean_text, content_path)
            elif checksum == EMPTY_SHA256:
                # Ensure empty placeholder exists
                ensure_empty_placeholder()
            
            if not save_success:
                return ExtractResult(
                    success=False,
                    raw_text=raw_text,
                    clean_text=clean_text,
                    text_length=text_length,
                    checksum_sha256=checksum,
                    content_path=content_path,
                    error_message="Failed to save content to disk"
                )
            
            # Create extraction metadata
            try:
                from bs4 import BeautifulSoup
                extraction_method = "bs4"
            except ImportError:
                extraction_method = "stdlib"
            
            extraction_metadata = {
                "final_url": url,
                "extraction_method": extraction_method,
                "original_length": len(html_content),
                "truncated": len(raw_text) >= self.max_content_length,
                "content_saved": clean_text != ""
            }
            
            return ExtractResult(
                success=True,
                raw_text=raw_text,
                clean_text=clean_text,
                text_length=text_length,
                checksum_sha256=checksum,
                content_path=content_path,
                extraction_metadata=extraction_metadata
            )
            
        except Exception as e:
            logger.error(f"Text extraction failed for {url}: {e}")
            return ExtractResult(
                success=False,
                raw_text="",
                clean_text="",
                text_length=0,
                checksum_sha256=EMPTY_SHA256,
                content_path=get_empty_content_path(),
                error_message=str(e)
            )


def create_extractor() -> TextExtractor:
    """Factory function to create text extractor."""
    return TextExtractor()