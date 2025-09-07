"""ResponseParsers - AI 回應解析"""

from abc import ABC, abstractmethod
from typing import Any


class ResponseParser(ABC):
    """響應解析器基類"""
    
    @abstractmethod
    def parse(self, response: str) -> Any:
        """解析統一接口"""
        pass


class ProjectInfoParser(ResponseParser):
    """項目資訊解析器"""
    
    def parse(self, response: str) -> dict:
        """解析項目資訊"""
        raise NotImplementedError("ProjectInfoParser.parse() - To be implemented")


class ContentSummaryParser(ResponseParser):
    """內容摘要解析器"""
    
    def parse(self, response: str) -> dict:
        """解析內容摘要"""
        raise NotImplementedError("ContentSummaryParser.parse() - To be implemented")


class StructuredDataParser(ResponseParser):
    """結構化數據解析器"""
    
    def parse(self, response: str) -> dict:
        """解析結構化數據"""
        raise NotImplementedError("StructuredDataParser.parse() - To be implemented")