# src/api_processor.py - Phase 13 API 處理器

import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from openai import OpenAI
from openai.types.chat import ChatCompletion

from .data_types import APIResult, APIResponse, TokenStats, OverviewData, SystemConfig
from .config import get_api_credentials


class APIProcessor:
    """
    API 處理器 - 負責 LLM API 調用的技術實現和結果處理

    主要功能：
    1. 載入 system prompt 模板
    2. 調用 OpenAI API
    3. 重試機制和錯誤處理
    4. Token 統計和成本追蹤
    5. 保存 Markdown 報告
    """

    def __init__(self, config: SystemConfig):
        """
        初始化 API 處理器

        Args:
            config: 系統配置對象
        """
        self.config = config
        self.system_prompt: Optional[str] = None

        # 初始化 OpenAI 客戶端
        api_key, base_url, org_id = get_api_credentials()

        client_kwargs = {"api_key": api_key}
        if base_url:
            client_kwargs["base_url"] = base_url
        if org_id:
            client_kwargs["organization"] = org_id

        self.client = OpenAI(**client_kwargs)

        # 載入 system prompt
        self._load_system_prompt()

    def _load_system_prompt(self):
        """從配置指定的路徑載入 system prompt"""
        template_path = Path(self.config.prompt_template)

        if not template_path.exists():
            raise FileNotFoundError(f"Prompt 模板文件不存在: {template_path}")

        try:
            self.system_prompt = template_path.read_text(encoding='utf-8')
            print(f"成功載入 prompt 模板: {template_path}")
        except Exception as e:
            raise RuntimeError(f"載入 prompt 模板失敗: {e}")

    def process(self, overview: OverviewData) -> APIResult:
        """
        執行完整的 API 處理流程

        Args:
            overview: 總覽數據對象

        Returns:
            APIResult: API 處理結果
        """
        if not self.system_prompt:
            raise RuntimeError("System prompt 未載入")

        try:
            # 構建用戶消息
            user_message = self.build_user_message(overview.articles)

            # 調用 API
            api_response = self.call_api(self.system_prompt, user_message)

            if api_response.success:
                return APIResult(
                    content=api_response.content,
                    token_stats=api_response.token_usage,
                    success=True,
                    api_calls=1,
                    total_retry_count=api_response.retry_count
                )
            else:
                return APIResult(
                    content="",
                    token_stats=TokenStats(),
                    success=False,
                    api_calls=1,
                    total_retry_count=api_response.retry_count,
                    error_message=api_response.error_message
                )

        except Exception as e:
            return APIResult(
                content="",
                token_stats=TokenStats(),
                success=False,
                api_calls=0,
                error_message=f"處理失敗: {str(e)}"
            )

    def build_user_message(self, articles: List[Dict[str, Any]]) -> str:
        """
        將文章數據格式化為 JSON 字符串

        Args:
            articles: 文章列表

        Returns:
            str: 格式化的 JSON 字符串
        """
        return json.dumps({"articles": articles}, ensure_ascii=False, indent=2)

    def call_api(self, system_message: str, user_message: str, max_retries: int = 3) -> APIResponse:
        """
        調用 LLM API，包含重試機制

        Args:
            system_message: 系統提示詞
            user_message: 用戶消息
            max_retries: 最大重試次數

        Returns:
            APIResponse: API 回應結果
        """
        retry_count = 0
        last_error = None

        while retry_count <= max_retries:
            try:
                print(f"正在調用 {self.config.llm_model} API...")
                if retry_count > 0:
                    print(f"第 {retry_count} 次重試...")

                # 調用 OpenAI API
                response: ChatCompletion = self.client.chat.completions.create(
                    model=self.config.llm_model,
                    messages=[
                        {"role": "system", "content": system_message},
                        {"role": "user", "content": user_message}
                    ],
                    temperature=self.config.llm_temperature,
                    max_completion_tokens=self.config.llm_max_tokens,
                    timeout=self.config.llm_timeout
                )

                # 提取回應內容
                content = response.choices[0].message.content or ""

                # 提取 token 統計
                usage = response.usage
                token_stats = TokenStats(
                    prompt_tokens=usage.prompt_tokens if usage else 0,
                    completion_tokens=usage.completion_tokens if usage else 0
                )

                print(f"API 調用成功！Token 使用: {token_stats.prompt_tokens} + {token_stats.completion_tokens} = {token_stats.total_tokens}")

                return APIResponse(
                    content=content,
                    token_usage=token_stats,
                    success=True,
                    retry_count=retry_count
                )

            except Exception as e:
                last_error = e
                retry_count += 1

                # 判斷是否應該重試
                if self._should_retry(e) and retry_count <= max_retries:
                    wait_time = 2 ** retry_count  # 指數退避
                    print(f"API 調用失敗: {str(e)}, {wait_time} 秒後重試...")
                    time.sleep(wait_time)
                    continue
                else:
                    break

        # 所有重試都失敗了
        error_message = f"API 調用失敗 (重試 {retry_count} 次): {str(last_error)}"
        print(error_message)

        return APIResponse(
            content="",
            token_usage=TokenStats(),
            success=False,
            error_message=error_message,
            retry_count=retry_count
        )

    def _should_retry(self, error: Exception) -> bool:
        """
        判斷錯誤是否應該重試

        Args:
            error: 錯誤對象

        Returns:
            bool: 是否應該重試
        """
        error_str = str(error).lower()

        # 網路相關錯誤 - 可以重試
        network_errors = ["timeout", "connection", "network", "rate limit"]
        if any(keyword in error_str for keyword in network_errors):
            return True

        # API 限流錯誤 - 可以重試
        if "rate_limit" in error_str or "429" in error_str:
            return True

        # 其他錯誤（如認證錯誤、格式錯誤）- 不重試
        return False

    def save_report(self, content: str, output_dir: Optional[str] = None) -> Path:
        """
        保存 Markdown 報告

        Args:
            content: 報告內容
            output_dir: 輸出目錄，如果為 None 則使用配置中的預設路徑

        Returns:
            Path: 保存的文件路徑
        """
        dir_path = Path(output_dir or self.config.output_dir)

        # 確保輸出目錄存在
        dir_path.mkdir(parents=True, exist_ok=True)

        # 生成帶時間戳的檔名
        timestamp = datetime.now().strftime("%Y%m%d")
        filename = f"{timestamp}_{self.config.report_filename}"
        output_path = dir_path / filename

        try:
            # 保存報告
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(content)

            print(f"報告已保存到: {output_path}")
            return output_path

        except Exception as e:
            error_msg = f"保存報告失敗: {e}"
            print(error_msg)
            raise RuntimeError(error_msg)

    def process_and_save(self, overview: OverviewData, output_dir: Optional[str] = None) -> Dict[str, Any]:
        """
        處理 API 調用並保存報告的完整流程

        Args:
            overview: 總覽數據
            output_dir: 輸出目錄

        Returns:
            Dict[str, Any]: 處理結果摘要
        """
        print("\n=== 開始 API 處理 ===")

        # 處理 API 調用
        api_result = self.process(overview)

        result_summary = {
            "success": api_result.success,
            "token_stats": api_result.token_stats,
            "api_calls": api_result.api_calls,
            "retry_count": api_result.total_retry_count,
            "report_path": None,
            "error_message": api_result.error_message
        }

        if api_result.success:
            # 保存報告
            report_path = self.save_report(api_result.content, output_dir)
            result_summary["report_path"] = report_path

            print(f"✅ API 處理成功")
            self._print_token_stats(api_result.token_stats)
        else:
            print(f"❌ API 處理失敗: {api_result.error_message}")

        return result_summary

    def _print_token_stats(self, token_stats: TokenStats):
        """打印 token 統計信息"""
        print(f"Token 使用統計:")
        print(f"  - Prompt tokens: {token_stats.prompt_tokens:,}")
        print(f"  - Completion tokens: {token_stats.completion_tokens:,}")
        print(f"  - 總計: {token_stats.total_tokens:,}")

    def validate_api_connection(self) -> bool:
        """
        驗證 API 連接

        Returns:
            bool: 是否連接成功
        """
        try:
            # 發送一個簡單的測試請求
            response = self.client.chat.completions.create(
                model=self.config.llm_model,
                messages=[{"role": "user", "content": "Hello"}],
                max_completion_tokens=10,
                timeout=10
            )
            print("✅ API 連接驗證成功")
            return True

        except Exception as e:
            print(f"❌ API 連接驗證失敗: {e}")
            return False