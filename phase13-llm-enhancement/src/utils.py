# src/utils.py - Phase 13 共用工具函數

import re
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional


def validate_filename_format(filename: str) -> bool:
    """
    驗證檔名格式是否符合要求：{數字ID}_{title}.md

    Args:
        filename: 檔名

    Returns:
        bool: 是否符合格式要求
    """
    pattern = r'^\d+_.*\.md$'
    return bool(re.match(pattern, filename))


def sanitize_filename(text: str, max_length: int = 100) -> str:
    """
    將文本轉換為安全的檔名格式

    Args:
        text: 原始文本
        max_length: 最大長度

    Returns:
        str: 安全的檔名
    """
    # 移除不安全的字符
    safe_text = re.sub(r'[<>:"/\\|?*]', '', text)

    # 替換空格和特殊字符為底線
    safe_text = re.sub(r'[\s\-]+', '_', safe_text)

    # 移除開頭和結尾的底線
    safe_text = safe_text.strip('_')

    # 限制長度
    if len(safe_text) > max_length:
        safe_text = safe_text[:max_length].rstrip('_')

    return safe_text or "untitled"


def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小為人類可讀格式

    Args:
        size_bytes: 文件大小（字節）

    Returns:
        str: 格式化的大小字符串
    """
    if size_bytes == 0:
        return "0 B"

    size_names = ["B", "KB", "MB", "GB"]
    i = 0

    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1

    return f"{size_bytes:.1f} {size_names[i]}"


def calculate_estimated_cost(total_tokens: int, model_name: str = "gpt-4o-mini") -> float:
    """
    估算 API 調用成本（美元）

    Args:
        total_tokens: 總 token 數
        model_name: 模型名稱

    Returns:
        float: 估算成本（美元）
    """
    # 價格表（每 1K tokens，截至 2024）
    pricing = {
        "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
        "gpt-4": {"input": 0.03, "output": 0.06},
        "gpt-3.5-turbo": {"input": 0.0015, "output": 0.002}
    }

    model_key = model_name.lower()
    if model_key not in pricing:
        # 使用 GPT-4o-mini 作為預設
        model_key = "gpt-4o-mini"

    # 簡化計算：假設輸入輸出各占 50%
    avg_price = (pricing[model_key]["input"] + pricing[model_key]["output"]) / 2
    cost = (total_tokens / 1000) * avg_price

    return round(cost, 4)


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    截斷文本到指定長度

    Args:
        text: 原始文本
        max_length: 最大長度
        suffix: 截斷後綴

    Returns:
        str: 截斷後的文本
    """
    if len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)] + suffix


def clean_markdown_text(text: str) -> str:
    """
    清理 markdown 文本，移除格式標記

    Args:
        text: markdown 文本

    Returns:
        str: 清理後的純文本
    """
    # 移除 markdown 標記
    text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)  # 標題
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)  # 粗體
    text = re.sub(r'\*(.*?)\*', r'\1', text)  # 斜體
    text = re.sub(r'`(.*?)`', r'\1', text)  # 行內代碼
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)  # 鏈接
    text = re.sub(r'!\[([^\]]*)\]\([^\)]+\)', r'\1', text)  # 圖片

    # 移除多餘空白
    text = re.sub(r'\n\s*\n', '\n\n', text)
    text = text.strip()

    return text


def extract_keywords_from_text(text: str, max_keywords: int = 10) -> List[str]:
    """
    從文本中提取關鍵詞（簡單實現）

    Args:
        text: 輸入文本
        max_keywords: 最大關鍵詞數量

    Returns:
        List[str]: 關鍵詞列表
    """
    # 清理文本
    clean_text = clean_markdown_text(text.lower())

    # 提取單詞（英文）和中文詞組
    words = re.findall(r'\b[a-zA-Z]{3,}\b|\b[\u4e00-\u9fff]{2,}\b', clean_text)

    # 移除常見停用詞（簡化版）
    stop_words = {
        'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'who', 'boy', 'did', 'she', 'use', 'way', 'why',
        '的', '是', '在', '了', '和', '有', '也', '與', '為', '這', '但', '個', '不', '會', '要', '還', '就', '都', '能', '很', '可', '所', '如', '沒', '把', '讓', '已', '又', '只', '從', '而', '被', '因'
    }

    # 過濾停用詞並計數
    word_count = {}
    for word in words:
        if word not in stop_words and len(word) > 2:
            word_count[word] = word_count.get(word, 0) + 1

    # 按頻率排序並返回前 N 個
    sorted_words = sorted(word_count.items(), key=lambda x: x[1], reverse=True)
    return [word for word, count in sorted_words[:max_keywords]]


def format_duration(seconds: float) -> str:
    """
    格式化時間長度

    Args:
        seconds: 秒數

    Returns:
        str: 格式化的時間字符串
    """
    if seconds < 1:
        return f"{seconds*1000:.0f}ms"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"


def create_progress_bar(current: int, total: int, width: int = 40) -> str:
    """
    創建進度條

    Args:
        current: 當前進度
        total: 總數
        width: 進度條寬度

    Returns:
        str: 進度條字符串
    """
    if total == 0:
        return "[" + "=" * width + "]"

    percentage = current / total
    filled_width = int(width * percentage)

    bar = "=" * filled_width + "-" * (width - filled_width)
    return f"[{bar}] {current}/{total} ({percentage*100:.1f}%)"


class Timer:
    """簡單計時器工具類"""

    def __init__(self):
        self.start_time = None
        self.end_time = None

    def start(self):
        """開始計時"""
        self.start_time = time.time()
        self.end_time = None

    def stop(self) -> float:
        """停止計時並返回經過時間"""
        if self.start_time is None:
            raise ValueError("計時器尚未開始")

        self.end_time = time.time()
        return self.elapsed_time

    @property
    def elapsed_time(self) -> float:
        """獲取經過時間（秒）"""
        if self.start_time is None:
            return 0.0

        end = self.end_time or time.time()
        return end - self.start_time

    @property
    def formatted_elapsed_time(self) -> str:
        """獲取格式化的經過時間"""
        return format_duration(self.elapsed_time)


def ensure_directory_exists(path: Path) -> bool:
    """
    確保目錄存在

    Args:
        path: 目錄路徑

    Returns:
        bool: 是否成功創建或已存在
    """
    try:
        path.mkdir(parents=True, exist_ok=True)
        return True
    except Exception:
        return False


def get_file_info(file_path: Path) -> Dict[str, Any]:
    """
    獲取文件信息

    Args:
        file_path: 文件路徑

    Returns:
        Dict[str, Any]: 文件信息字典
    """
    if not file_path.exists():
        return {"exists": False}

    stat = file_path.stat()

    return {
        "exists": True,
        "size": stat.st_size,
        "size_formatted": format_file_size(stat.st_size),
        "modified": datetime.fromtimestamp(stat.st_mtime),
        "created": datetime.fromtimestamp(stat.st_ctime),
        "is_file": file_path.is_file(),
        "is_dir": file_path.is_dir()
    }