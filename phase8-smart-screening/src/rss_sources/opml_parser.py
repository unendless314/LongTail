"""
OPML 解析器模組

負責解析 RAW.opml 檔案，提取 RSS 源資訊
"""

import xml.etree.ElementTree as ET
from typing import List, Dict, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class OPMLParser:
    """OPML 檔案解析器"""
    
    def __init__(self, opml_path: str = "raw-base/RAW.opml"):
        self.opml_path = Path(opml_path)
        
        if not self.opml_path.exists():
            raise FileNotFoundError(f"OPML 檔案不存在: {self.opml_path}")
    
    def parse_opml(self) -> List[Dict]:
        """
        解析 RAW.opml，返回 RSS 源清單
        
        Returns:
            List[Dict]: RSS 源資訊清單
        """
        logger.info(f"開始解析 OPML 檔案: {self.opml_path}")
        
        try:
            tree = ET.parse(self.opml_path)
            root = tree.getroot()
            
            sources = []
            categories = self._extract_categories(root)
            
            for category_info in categories:
                category_sources = self._extract_sources_from_category(category_info)
                sources.extend(category_sources)
            
            logger.info(f"解析完成，共發現 {len(sources)} 個 RSS 源")
            return sources
            
        except ET.ParseError as e:
            logger.error(f"OPML 解析錯誤: {e}")
            raise
        except Exception as e:
            logger.error(f"解析過程發生錯誤: {e}")
            raise
    
    def _extract_categories(self, root: ET.Element) -> List[Dict]:
        """提取所有分類資訊"""
        categories = []
        
        # 找到 body 元素
        body = root.find('body')
        if body is None:
            raise ValueError("OPML 檔案中沒有找到 body 元素")
        
        # 找到所有頂層分類 (有 title 但沒有 xmlUrl 的 outline)
        for outline in body.findall('outline'):
            if outline.get('title') and not outline.get('xmlUrl'):
                category_info = {
                    'title': outline.get('title'),
                    'text': outline.get('text'),
                    'element': outline
                }
                categories.append(category_info)
        
        logger.info(f"發現 {len(categories)} 個分類")
        return categories
    
    def _extract_sources_from_category(self, category_info: Dict) -> List[Dict]:
        """從分類中提取 RSS 源"""
        sources = []
        category_element = category_info['element']
        category_name = category_info['title']
        
        # 找到分類下的所有 RSS 源 (有 xmlUrl 的 outline)
        rss_outlines = category_element.findall('outline[@xmlUrl]')
        
        for outline in rss_outlines:
            source = self._extract_source_info(outline, category_name)
            if source:
                sources.append(source)
        
        logger.debug(f"從分類 '{category_name}' 提取到 {len(sources)} 個 RSS 源")
        return sources
    
    def _extract_source_info(self, outline: ET.Element, category: str) -> Optional[Dict]:
        """提取單個 RSS 源資訊"""
        xml_url = outline.get('xmlUrl')
        if not xml_url:
            return None
        
        # 驗證 URL 格式
        if not self._is_valid_rss_url(xml_url):
            logger.warning(f"無效的 RSS URL: {xml_url}")
            return None
        
        source = {
            'title': outline.get('title', '').strip(),
            'text': outline.get('text', '').strip(),
            'xml_url': xml_url.strip(),
            'html_url': outline.get('htmlUrl', '').strip() or None,
            'description': outline.get('description', '').strip() or None,
            'category': category.strip(),
            'type': outline.get('type', 'rss'),
            'version': outline.get('version', 'RSS')
        }
        
        # 確保 title 不為空
        if not source['title']:
            source['title'] = source['text'] or self._extract_domain_name(xml_url)
        
        # 清理空字串
        for key, value in source.items():
            if isinstance(value, str) and not value:
                source[key] = None
        
        return source
    
    def _is_valid_rss_url(self, url: str) -> bool:
        """驗證 RSS URL 格式"""
        if not url:
            return False
        
        # 基本 URL 格式檢查
        url_lower = url.lower()
        if not (url_lower.startswith('http://') or url_lower.startswith('https://')):
            return False
        
        # 檢查是否包含常見的 RSS 路徑
        rss_indicators = [
            'rss', 'feed', 'atom', '.xml', '/rss/', '/feed/', '/atom/',
            'feeds', 'syndication'
        ]
        
        return any(indicator in url_lower for indicator in rss_indicators)
    
    def _extract_domain_name(self, url: str) -> str:
        """從 URL 中提取域名作為預設標題"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            domain = parsed.netloc
            
            # 移除 www. 前綴
            if domain.startswith('www.'):
                domain = domain[4:]
            
            return domain.title()
        except Exception:
            return "Unknown Source"
    
    def get_categories_summary(self) -> Dict[str, int]:
        """獲取分類摘要統計"""
        sources = self.parse_opml()
        
        category_counts = {}
        for source in sources:
            category = source['category']
            category_counts[category] = category_counts.get(category, 0) + 1
        
        return dict(sorted(category_counts.items(), key=lambda x: x[1], reverse=True))
    
    def validate_sources(self, sources: List[Dict]) -> Dict[str, List[Dict]]:
        """驗證 RSS 源清單，分類有效和無效的源"""
        valid_sources = []
        invalid_sources = []
        
        for source in sources:
            # 檢查必要欄位
            if not source.get('xml_url') or not source.get('title'):
                invalid_sources.append({
                    'source': source,
                    'reason': '缺少必要欄位 (xml_url 或 title)'
                })
                continue
            
            # 檢查 URL 格式
            if not self._is_valid_rss_url(source['xml_url']):
                invalid_sources.append({
                    'source': source,
                    'reason': '無效的 RSS URL 格式'
                })
                continue
            
            valid_sources.append(source)
        
        return {
            'valid': valid_sources,
            'invalid': invalid_sources
        }
    
    def export_sources_json(self, output_path: str = "temp/rss_sources.json"):
        """匯出 RSS 源到 JSON 檔案"""
        import json
        
        sources = self.parse_opml()
        validation_result = self.validate_sources(sources)
        
        from datetime import datetime
        
        export_data = {
            'metadata': {
                'opml_file': str(self.opml_path),
                'parsed_at': datetime.now().isoformat(),
                'total_sources': len(sources),
                'valid_sources': len(validation_result['valid']),
                'invalid_sources': len(validation_result['invalid'])
            },
            'categories_summary': self.get_categories_summary(),
            'valid_sources': validation_result['valid'],
            'invalid_sources': validation_result['invalid']
        }
        
        # 確保輸出目錄存在
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"RSS 源資料已匯出到: {output_file}")
        return str(output_file)


def main():
    """測試 OPML 解析器"""
    import logging
    logging.basicConfig(level=logging.INFO)
    
    try:
        parser = OPMLParser()
        
        # 解析 OPML
        sources = parser.parse_opml()
        print(f"✅ 成功解析 {len(sources)} 個 RSS 源")
        
        # 顯示分類摘要
        categories = parser.get_categories_summary()
        print(f"\n📊 分類摘要:")
        for category, count in list(categories.items())[:10]:  # 顯示前 10 個分類
            print(f"   {category}: {count} 個源")
        
        # 驗證源
        validation = parser.validate_sources(sources)
        print(f"\n✅ 有效源: {len(validation['valid'])}")
        print(f"❌ 無效源: {len(validation['invalid'])}")
        
        if validation['invalid']:
            print("\n❌ 無效源詳情:")
            for invalid in validation['invalid'][:5]:  # 顯示前 5 個無效源
                print(f"   • {invalid['source'].get('title', 'Unknown')}: {invalid['reason']}")
        
        # 匯出 JSON
        json_file = parser.export_sources_json()
        print(f"\n💾 已匯出到: {json_file}")
        
    except Exception as e:
        print(f"❌ 錯誤: {e}")

if __name__ == "__main__":
    main()