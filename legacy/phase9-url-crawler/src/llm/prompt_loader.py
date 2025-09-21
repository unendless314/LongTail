"""PromptLoader - Prompt 管理"""

import os
from pathlib import Path
from string import Formatter
from typing import Optional, Dict


class PromptLoader:
    """Prompt 載入器
    
    - 從指定目錄載入文字模板（UTF-8）
    - 提供安全變數替換（缺失鍵保留為原樣 {key}）
    """
    
    def __init__(self, prompts_dir: Optional[str] = None):
        """初始化 Prompt 載入器
        
        Args:
            prompts_dir: prompt 模板目錄，None 時使用環境變數 `PROMPTS_DIR`（預設 'prompts'）
        """
        self.prompts_dir = Path(prompts_dir or os.environ.get('PROMPTS_DIR', 'prompts'))
        self._cache: Dict[str, str] = {}
        
    def load_template(self, template_name: Optional[str] = None) -> str:
        """從檔案載入 prompt 模板
        
        Args:
            template_name: 模板檔名（不含 .txt）。None 時使用環境變數 `DEFAULT_PROMPT` 或預設 'v1_basic'
        
        Returns:
            模板文字內容（str）
        
        Raises:
            FileNotFoundError: 找不到模板檔
            OSError: 檔案讀取失敗
        """
        name = (template_name or os.environ.get('DEFAULT_PROMPT') or 'v1_basic').strip()
        if name in self._cache:
            return self._cache[name]
        
        path = self.prompts_dir / f"{name}.txt"
        if not path.exists():
            raise FileNotFoundError(f"Prompt template not found: {path}")
        
        content = path.read_text(encoding='utf-8')
        self._cache[name] = content
        return content
    
    def build_prompt(self, template: str, variables: dict) -> str:
        """將變數填入模板，組裝完整 prompt
        
        採用寬鬆格式化：模板中缺失的鍵保留為原樣（例如 {unknown_key}）。
        建議將長文本內容作為 LLM `content` 傳遞，而非在模板中展開，以避免 token 膨脹。
        """
        class _SafeDict(dict):
            def __missing__(self, key):
                return '{' + key + '}'
        
        # 僅允許字典作為變數容器，避免意外注入
        if not isinstance(variables, dict):
            variables = {}
        
        # 使用 Formatter 逐段處理，保留未知欄位
        formatter = Formatter()
        parts = []
        for literal_text, field_name, format_spec, conversion in formatter.parse(template):
            parts.append(literal_text)
            if field_name is not None:
                value = _SafeDict(variables).get(field_name)
                # 不處理 format_spec/conversion 的複雜情況，保持簡單
                parts.append(str(value))
        return ''.join(parts)
