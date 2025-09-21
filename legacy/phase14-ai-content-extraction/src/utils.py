"""
Phase 14 Utilities
檔案命名、路徑處理和字元清理工具函數
"""

import re
import os
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def sanitize_filename(title: str, max_length: int = 150) -> str:
    """
    清理檔案名稱，替換不允許的字元

    Args:
        title: 原始標題
        max_length: 最大檔案名長度（預設 150 字元）

    Returns:
        清理後的安全檔案名
    """
    if not title or not title.strip():
        return "untitled"

    # 移除前後空白
    title = title.strip()

    # 檔案系統不允許的字元替換為底線
    # Windows: \ / : * ? " < > |
    # macOS/Linux: / 和 null 字元
    forbidden_chars = r'[\\/:*?"<>|\x00-\x1f\x7f]'
    sanitized = re.sub(forbidden_chars, '_', title)

    # 移除多餘的空白和特殊字元
    sanitized = re.sub(r'\s+', '_', sanitized)  # 空白轉底線
    sanitized = re.sub(r'_+', '_', sanitized)   # 多個底線合併
    sanitized = sanitized.strip('_.-')          # 移除開頭結尾的特殊字元

    # 確保不是保留檔名（Windows）
    reserved_names = {
        'CON', 'PRN', 'AUX', 'NUL',
        'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
        'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
    }
    if sanitized.upper() in reserved_names:
        sanitized = f"_{sanitized}"

    # 限制長度
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length].rstrip('_.-')

    # 確保不是空字串
    if not sanitized:
        sanitized = "untitled"

    logger.debug(f"Sanitized filename: '{title}' -> '{sanitized}'")
    return sanitized


def create_filename(url_id: int, title: str, template: str = "{url_id}_{title}", extension: str = "md") -> str:
    """
    根據模板生成完整檔案名稱

    Args:
        url_id: URL 記錄 ID
        title: 文章標題
        template: 檔案名模板，支援 {url_id} 和 {title} 占位符
        extension: 檔案副檔名（預設 md）

    Returns:
        格式化的檔案名: 根據模板生成.{extension}
    """
    # 清理標題
    sanitized_title = sanitize_filename(title)

    # 格式化 URL ID（保持 3 位數，兼容舊格式）
    formatted_url_id = f"{url_id:03d}"

    try:
        # 使用模板替換占位符
        filename_base = template.format(
            url_id=formatted_url_id,
            title=sanitized_title
        )

        # 清理模板結果（以防模板包含不安全字元）
        filename_base = sanitize_filename(filename_base)

        # 添加副檔名
        filename = f"{filename_base}.{extension}"

    except (KeyError, ValueError) as e:
        # 模板格式錯誤，回退到預設格式
        logger.warning(f"Invalid filename template '{template}': {e}, using default format")
        filename = f"{formatted_url_id}_{sanitized_title}.{extension}"

    logger.debug(f"Created filename: ID={url_id}, title='{title}', template='{template}' -> '{filename}'")
    return filename


def ensure_directory(dir_path: Path) -> Path:
    """
    確保目錄存在，如不存在則創建

    Args:
        dir_path: 目錄路徑

    Returns:
        確認存在的目錄路徑
    """
    dir_path = Path(dir_path)
    if not dir_path.exists():
        dir_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Created directory: {dir_path}")
    elif not dir_path.is_dir():
        raise ValueError(f"Path exists but is not a directory: {dir_path}")

    return dir_path


def safe_write_file(file_path: Path, content: str, encoding: str = 'utf-8') -> bool:
    """
    安全寫入檔案，包含錯誤處理

    Args:
        file_path: 檔案路徑
        content: 檔案內容
        encoding: 字元編碼

    Returns:
        寫入是否成功
    """
    try:
        file_path = Path(file_path)

        # 確保父目錄存在
        ensure_directory(file_path.parent)

        # 寫入檔案
        with open(file_path, 'w', encoding=encoding) as f:
            f.write(content)

        logger.debug(f"Successfully wrote file: {file_path}")
        return True

    except Exception as e:
        logger.error(f"Failed to write file {file_path}: {e}")
        return False


def get_safe_output_path(base_dir: str, url_id: int, title: str, template: str = "{url_id}_{title}") -> Path:
    """
    生成安全的輸出檔案路徑

    Args:
        base_dir: 基礎輸出目錄
        url_id: URL 記錄 ID
        title: 文章標題
        template: 檔案名模板

    Returns:
        完整的檔案路徑
    """
    base_path = Path(base_dir)
    filename = create_filename(url_id, title, template)
    full_path = base_path / filename

    # 檢查路徑是否過長（某些檔案系統限制）
    if len(str(full_path)) > 260:  # Windows 路徑長度限制
        # 縮短標題重新生成
        short_title = title[:50] if len(title) > 50 else title
        filename = create_filename(url_id, short_title, template)
        full_path = base_path / filename
        logger.warning(f"Path too long, shortened title: {full_path}")

    return full_path


def validate_markdown_content(content: str, min_length: int = 100) -> tuple[bool, str]:
    """
    驗證 Markdown 內容格式

    Args:
        content: Markdown 內容字串
        min_length: 最小內容長度要求

    Returns:
        (是否有效, 錯誤訊息)
    """
    if not content or not content.strip():
        return False, "Content is empty"

    try:
        # 檢查是否有 YAML frontmatter
        if not content.startswith('---'):
            return False, "Missing YAML frontmatter"

        # 使用 frontmatter 解析檢查格式
        import frontmatter
        post = frontmatter.loads(content)

        if not post.metadata:
            return False, "Empty YAML frontmatter"

        if not post.content.strip():
            return False, "Empty markdown content"

        # 可配置的內容長度檢查
        content_length = len(post.content.strip())
        if content_length < min_length:
            return False, f"Content too short: {content_length} < {min_length} characters"

        return True, "Valid markdown content"

    except Exception as e:
        return False, f"Frontmatter parsing error: {str(e)}"


def extract_file_info(file_path: Path) -> dict:
    """
    提取檔案資訊用於統計

    Args:
        file_path: 檔案路徑

    Returns:
        檔案資訊字典
    """
    try:
        stat = file_path.stat()
        return {
            'path': str(file_path),
            'size_bytes': stat.st_size,
            'created_time': stat.st_ctime,
            'modified_time': stat.st_mtime,
            'exists': True
        }
    except Exception as e:
        logger.error(f"Failed to get file info for {file_path}: {e}")
        return {
            'path': str(file_path),
            'exists': False,
            'error': str(e)
        }