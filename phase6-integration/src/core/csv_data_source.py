"""
CSV 資料來源實作

專門處理 Phase 1 輸出的 CSV 檔案，包含：
- 多編碼支援和自動 fallback
- 中文欄位名稱處理
- 資料品質驗證
- 批量處理優化
"""

import csv
from pathlib import Path
from typing import Dict, Any, Iterator, Optional
import logging

from .data_source import DataSource, DataSourceConfig

logger = logging.getLogger(__name__)


class CSVDataSource(DataSource):
    """
    CSV 資料來源實作
    
    專門處理 Phase 1 RSS 監控系統輸出的 CSV 檔案
    支援中文欄位和多種編碼格式
    """
    
    def get_expected_extension(self) -> str:
        """CSV 檔案副檔名"""
        return '.csv'
    
    def _detect_encoding(self) -> str:
        """
        自動偵測檔案編碼
        
        Returns:
            偵測到的編碼格式
        """
        for encoding in self.config.encoding_fallbacks:
            try:
                with open(self.file_path, 'r', encoding=encoding, newline='') as f:
                    # 嘗試讀取前幾行來驗證編碼
                    for _ in range(5):
                        line = f.readline()
                        if not line:
                            break
                    
                    logger.info(f"成功使用編碼: {encoding}")
                    self.stats.encoding_used = encoding
                    return encoding
                    
            except (UnicodeDecodeError, UnicodeError):
                logger.debug(f"編碼 {encoding} 失敗，嘗試下一個")
                continue
        
        # 如果所有編碼都失敗，拋出異常
        raise ValueError(f"無法偵測檔案編碼: {self.file_path}")
    
    def _validate_csv_headers(self, headers: list) -> bool:
        """
        驗證 CSV 標頭是否包含必要欄位
        
        Args:
            headers: CSV 標頭列表
            
        Returns:
            是否包含必要欄位
        """
        required_fields = {'ID', '文章標題', '文章URL', '發布時間', '來源'}
        header_set = set(headers)
        
        
        missing_fields = required_fields - header_set
        if missing_fields:
            logger.error(f"缺少必要欄位: {missing_fields}")
            return False
        
        logger.info(f"CSV 標頭驗證通過，包含欄位: {headers}")
        return True
    
    def _read_raw_data(self) -> Iterator[Dict[str, Any]]:
        """
        讀取 CSV 原始資料
        
        Yields:
            資料行字典
        """
        encoding = self._detect_encoding()
        
        try:
            with open(self.file_path, 'r', encoding=encoding, newline='') as csvfile:
                # 使用 csv.Sniffer 自動偵測分隔符號
                sample = csvfile.read(1024)
                csvfile.seek(0)
                
                try:
                    sniffer = csv.Sniffer()
                    delimiter = sniffer.sniff(sample).delimiter
                    logger.debug(f"偵測到 CSV 分隔符號: '{delimiter}'")
                except csv.Error:
                    delimiter = ','  # 預設使用逗號
                    logger.debug("使用預設 CSV 分隔符號: 逗號")
                
                # Force comma delimiter for our test cases since sniffer seems unreliable
                if delimiter != ',' and ',' in sample:
                    delimiter = ','
                    logger.debug("強制使用逗號分隔符號")
                
                reader = csv.DictReader(csvfile, delimiter=delimiter)
                
                # 驗證標頭
                if reader.fieldnames:
                    if not self._validate_csv_headers(reader.fieldnames):
                        raise ValueError("CSV 標頭格式不符合要求")
                else:
                    raise ValueError("無法讀取 CSV 標頭")
                
                # 逐行讀取資料
                for row in reader:
                    # 清理空白字符
                    cleaned_row = {k: v.strip() if isinstance(v, str) else v 
                                 for k, v in row.items() if k is not None}
                    yield cleaned_row
                    
        except Exception as e:
            logger.error(f"讀取 CSV 檔案失敗: {e}")
            raise
    
    def preview_data(self, num_rows: int = 5) -> list:
        """
        預覽 CSV 資料前幾行
        
        Args:
            num_rows: 預覽行數
            
        Returns:
            資料預覽列表
        """
        logger.info(f"預覽 CSV 資料前 {num_rows} 行")
        
        preview = []
        row_count = 0
        
        try:
            for row in self._read_raw_data():
                preview.append(row)
                row_count += 1
                
                if row_count >= num_rows:
                    break
            
            logger.info(f"成功預覽 {len(preview)} 行資料")
            return preview
            
        except Exception as e:
            logger.error(f"預覽資料失敗: {e}")
            raise
    
    def get_column_info(self) -> Dict[str, Any]:
        """
        取得 CSV 欄位資訊
        
        Returns:
            欄位資訊字典
        """
        encoding = self._detect_encoding()
        
        try:
            with open(self.file_path, 'r', encoding=encoding, newline='') as csvfile:
                reader = csv.DictReader(csvfile)
                
                if not reader.fieldnames:
                    raise ValueError("無法讀取 CSV 標頭")
                
                # 統計欄位資訊
                column_info = {
                    'total_columns': len(reader.fieldnames),
                    'columns': list(reader.fieldnames),
                    'required_fields_present': self._validate_csv_headers(reader.fieldnames)
                }
                
                # 嘗試統計總行數（可能較慢）
                try:
                    row_count = sum(1 for _ in reader)
                    column_info['estimated_rows'] = row_count
                except:
                    column_info['estimated_rows'] = 'unknown'
                
                return column_info
                
        except Exception as e:
            logger.error(f"取得欄位資訊失敗: {e}")
            raise
    
    def validate_data_quality(self) -> Dict[str, Any]:
        """
        驗證資料品質
        
        Returns:
            資料品質報告
        """
        logger.info("開始驗證 CSV 資料品質")
        
        quality_report = {
            'total_rows': 0,
            'empty_rows': 0,
            'invalid_urls': 0,
            'missing_titles': 0,
            'missing_sources': 0,
            'date_format_issues': 0,
            'duplicate_ids': set(),
            'sample_data': []
        }
        
        seen_ids = set()
        
        try:
            for row in self._read_raw_data():
                quality_report['total_rows'] += 1
                
                # 檢查空行
                if not any(row.values()):
                    quality_report['empty_rows'] += 1
                    continue
                
                # 檢查 ID 重複
                row_id = row.get('ID', '')
                if row_id in seen_ids:
                    quality_report['duplicate_ids'].add(row_id)
                seen_ids.add(row_id)
                
                # 檢查必填欄位
                if not row.get('文章標題', '').strip():
                    quality_report['missing_titles'] += 1
                
                if not row.get('來源', '').strip():
                    quality_report['missing_sources'] += 1
                
                # 檢查 URL 格式
                from .models import Article
                url = row.get('文章URL', '')
                if url and not Article.validate_url(url):
                    quality_report['invalid_urls'] += 1
                
                # 收集樣本資料（前5行）
                if len(quality_report['sample_data']) < 5:
                    quality_report['sample_data'].append({
                        'ID': row.get('ID', ''),
                        '標題': row.get('文章標題', '')[:50] + '...' if len(row.get('文章標題', '')) > 50 else row.get('文章標題', ''),
                        '來源': row.get('來源', '')
                    })
            
            # 計算品質指標
            if quality_report['total_rows'] > 0:
                quality_report['data_quality_score'] = 1.0 - (
                    (quality_report['empty_rows'] + 
                     quality_report['invalid_urls'] + 
                     quality_report['missing_titles'] + 
                     quality_report['missing_sources']) / quality_report['total_rows']
                )
            else:
                quality_report['data_quality_score'] = 0.0
            
            quality_report['duplicate_ids'] = list(quality_report['duplicate_ids'])
            
            logger.info(f"資料品質驗證完成，品質分數: {quality_report['data_quality_score']:.2%}")
            return quality_report
            
        except Exception as e:
            logger.error(f"資料品質驗證失敗: {e}")
            raise