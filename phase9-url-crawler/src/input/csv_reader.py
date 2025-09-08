"""CSVReader - CSV 數據讀取"""

from typing import Iterator
from src.models import URLRecord


class CSVReader:
    """CSV 數據讀取器"""
    
    def __init__(self, csv_path: str):
        """初始化 CSV 讀取器"""
        self.csv_path = csv_path
        
    def read_urls_one_by_one(self) -> Iterator[URLRecord]:
        """逐一讀取 CSV 中的 URL 記錄"""
        raise NotImplementedError("CSVReader.read_urls_one_by_one() - To be implemented")
