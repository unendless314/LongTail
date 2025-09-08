"""
ProcessedStorage - 處理結果存儲模組

提供處理後內容的安全存儲，支援原子寫入、碰撞處理和可選的輕量驗證。
"""

import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Literal, Optional

from ..errors import ErrorType, FileSystemError, FileNameUtils

# 模組特定日誌器
logger = logging.getLogger('phase9.storage.processed')


class ProcessedStorage:
    """處理結果存儲器
    
    提供處理後內容的安全檔案寫入，支援原子操作、碰撞處理和可選的輕量驗證。
    """
    
    def __init__(self, 
                 output_dir: str,
                 collision_strategy: Literal['overwrite', 'skip', 'increment'] = 'overwrite',
                 enable_validation: bool = False):
        """
        初始化處理結果存儲器
        
        Args:
            output_dir: 輸出目錄路徑
            collision_strategy: 檔名碰撞處理策略
                - 'overwrite': 覆蓋現有檔案（預設）
                - 'skip': 跳過已存在的檔案
                - 'increment': 添加數字後綴
            enable_validation: 是否啟用輕量內容驗證（預設關閉）
        
        Raises:
            FileSystemError: 當輸出目錄無效或無法訪問時
        """
        self.output_dir = Path(output_dir)
        self.collision_strategy = collision_strategy
        self.enable_validation = enable_validation
        
        # 驗證輸出目錄
        self._validate_output_directory()
        
        logger.debug(f"ProcessedStorage initialized with output_dir={output_dir}, "
                    f"collision_strategy={collision_strategy}, "
                    f"enable_validation={enable_validation}")
    
    def _validate_output_directory(self) -> None:
        """驗證並創建輸出目錄"""
        try:
            # 創建目錄（包括父目錄）
            self.output_dir.mkdir(parents=True, exist_ok=True)
            
            # 檢查目錄是否可寫
            if not os.access(self.output_dir, os.W_OK):
                raise FileSystemError(
                    str(self.output_dir),
                    "validate_directory",
                    ErrorType.FILE_PERMISSION_ERROR,
                    "Directory is not writable"
                )
        except OSError as e:
            error_type = FileNameUtils.map_os_error_to_error_type(e)
            raise FileSystemError(
                str(self.output_dir),
                "create_directory",
                error_type,
                f"Failed to create or access directory: {e}"
            ) from e
    
    def _validate_inputs(self, article_id: int, content: str, title: str, project: str) -> None:
        """
        驗證輸入參數（與 RawStorage 一致）
        
        Args:
            article_id: 文章 ID，必須為正整數
            content: 文章內容，必須為非空字串
            title: 文章標題
            project: 項目名稱
        
        Raises:
            FileSystemError: 當參數無效時
        """
        if not isinstance(article_id, int) or article_id <= 0:
            raise FileSystemError(
                "<input>",
                "validate_input",
                ErrorType.VALIDATION_ERROR,
                f"article_id must be positive integer, got {article_id}"
            )
        
        if not isinstance(content, str) or not content.strip():
            raise FileSystemError(
                "<input>",
                "validate_input",
                ErrorType.VALIDATION_ERROR,
                "content must be non-empty string"
            )
        
        # title 和 project 允許為空，會被清理為 "untitled"
        if not isinstance(title, str):
            raise FileSystemError(
                "<input>",
                "validate_input",
                ErrorType.VALIDATION_ERROR,
                f"title must be string, got {type(title)}"
            )
        
        if not isinstance(project, str):
            raise FileSystemError(
                "<input>",
                "validate_input",
                ErrorType.VALIDATION_ERROR,
                f"project must be string, got {type(project)}"
            )
    
    def _validate_content_format(self, content: str) -> None:
        """
        輕量內容格式驗證（只發出警告，不中斷儲存）
        
        Args:
            content: 要驗證的內容
        """
        if not self.enable_validation:
            return
        
        format_detected = False
        
        # 嘗試 JSON 解析（為結構化資料）
        try:
            json.loads(content)
            logger.debug("Content appears to be valid JSON")
            format_detected = True
        except json.JSONDecodeError:
            # 檢查是否是 Markdown 格式
            if content.strip().startswith('#') or '##' in content:
                logger.debug("Content appears to be Markdown format")
                format_detected = True
            else:
                logger.warning(f"Content format validation: "
                             f"Not JSON and no clear Markdown headers found")
        
        # 檢查內容長度，但如果已經識別出格式就不太嚴格
        if len(content) < 50 and not format_detected:
            logger.warning(f"Content validation: Content seems short ({len(content)} chars)")
    
    def save_processed_file(self, 
                           article_id: int,
                           content: str,
                           title: str,
                           project: str) -> str:
        """
        保存處理後的結構化資料，使用原子寫入
        
        Args:
            article_id: 文章 ID
            content: 處理後的內容
            title: 文章標題（用於檔名）
            project: 項目名稱（用於檔名）
        
        Returns:
            實際寫入的檔案路徑
            
        Raises:
            FileSystemError: 當檔案操作失敗時
        """
        # 輸入驗證
        self._validate_inputs(article_id, content, title, project)
        
        # 可選的輕量內容驗證
        self._validate_content_format(content)
        
        # 生成檔名（帶 _processed 後綴）
        filename = FileNameUtils.generate_processed_filename(article_id, project, title)
        target_path = self.output_dir / filename
        
        logger.debug(f"Preparing to save processed article {article_id}: {filename}")
        
        # 處理檔名碰撞
        final_path = Path(FileNameUtils.handle_filename_collision(
            str(target_path), 
            self.collision_strategy
        ))
        
        # skip 策略：檢查檔案是否已存在
        if self.collision_strategy == 'skip' and final_path.exists():
            logger.info(f"Skipping existing processed file: {final_path}")
            return str(final_path)
        
        logger.debug(f"Using collision strategy '{self.collision_strategy}', "
                    f"final path: {final_path}")
        
        # 原子寫入：先寫入臨時檔案，再移動到目標位置
        try:
            with tempfile.NamedTemporaryFile(
                mode='w', 
                encoding='utf-8', 
                dir=final_path.parent,
                prefix=f"{final_path.stem}_",
                suffix=".tmp",
                delete=False
            ) as temp_file:
                temp_path = Path(temp_file.name)
                temp_file.write(content)
            
            # 原子移動到最終位置
            temp_path.replace(final_path)
            
            logger.info(f"Successfully saved processed file: {final_path}")
            return str(final_path)
            
        except OSError as e:
            # 清理臨時檔案
            if 'temp_path' in locals():
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass  # 忽略清理失敗
            
            error_type = FileNameUtils.map_os_error_to_error_type(e)
            error_msg = f"Failed to write processed file: {e}"
            
            logger.error(f"Write failed for {final_path}: {error_msg}")
            
            raise FileSystemError(
                str(final_path),
                "write_processed_file",
                error_type,
                error_msg
            ) from e