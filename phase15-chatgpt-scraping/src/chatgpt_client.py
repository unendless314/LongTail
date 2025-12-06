"""
Phase 15 ChatGPT API Client
使用 OpenAI Responses API + Web Search Tool 替代 Gemini 實現內容抓取
"""

import asyncio
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, Optional

import openai
from openai import OpenAI

from url_loader import URLRecord

logger = logging.getLogger(__name__)


@dataclass
class ContentResult:
    """
    內容抓取結果
    與 Phase 14 Gemini ContentResult 保持相同接口
    """
    url_id: int                    # URL 記錄 ID
    success: bool                  # 是否成功
    content: str                   # 抓取的內容
    error_message: Optional[str]   # 錯誤訊息（成功時為 None）


class ChatGPTClient:
    """
    ChatGPT API 客戶端
    使用 OpenAI Responses API + Web Search Tool 進行網頁內容抓取與清洗
    """

    def __init__(self, config: Dict[str, Any]):
        """
        初始化 ChatGPT 客戶端

        Args:
            config: ChatGPT 配置字典，包含 api_key, model, timeout 等
        """
        self.config = config
        self.model = config.get('model', 'gpt-5-mini')
        self.timeout = config.get('timeout', 120)
        self.max_retries = config.get('max_retries', 3)

        # 初始化 OpenAI 客戶端
        api_key = config.get('api_key') or os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable or provide in config.")

        self.client = OpenAI(api_key=api_key)

        # 載入 system prompt 模板
        self.system_prompt = self._load_prompt_template(config.get('prompt_file'))

        logger.info(f"ChatGPTClient initialized: model={self.model}, timeout={self.timeout}s")

    def _load_prompt_template(self, prompt_file: Optional[str]) -> str:
        """
        載入 system prompt 模板

        Args:
            prompt_file: prompt 檔案路徑

        Returns:
            system prompt 字串
        """
        if not prompt_file:
            # 使用預設 prompt
            return "Extract and clean the content from the provided URL using web search. Return clean markdown with YAML frontmatter."

        try:
            prompt_path = Path(prompt_file)
            if not prompt_path.is_absolute():
                # 相對路徑，從專案根目錄開始
                prompt_path = Path(__file__).parent.parent / prompt_file

            if prompt_path.exists():
                with open(prompt_path, 'r', encoding='utf-8') as f:
                    prompt_content = f.read().strip()
                logger.info(f"Loaded system prompt from: {prompt_path}")
                return prompt_content
            else:
                logger.warning(f"Prompt file not found: {prompt_path}, using default prompt")
                return "Extract and clean the content from the provided URL using web search. Return clean markdown with YAML frontmatter."

        except Exception as e:
            logger.error(f"Failed to load prompt template: {e}")
            return "Extract and clean the content from the provided URL using web search. Return clean markdown with YAML frontmatter."

    async def extract_content(self, url_record: URLRecord) -> ContentResult:
        """
        使用 ChatGPT API + Web Search Tool 抓取並清洗網頁內容

        Args:
            url_record: URL 記錄物件

        Returns:
            ContentResult: 處理結果
        """
        start_time = time.time()

        try:
            logger.info(f"Starting content extraction for URL {url_record.id}: {url_record.url}")

            # 使用 Responses API + Web Search Tool
            response = await self._call_openai_api(url_record.url)

            processing_time = time.time() - start_time

            if response:
                content = self._extract_content_from_response(response)

                # 提取 debug 信息（如果在 DEBUG 模式下）
                import logging
                root_logger = logging.getLogger()
                debug_info = self._extract_debug_info(response, url_record.url) if root_logger.level <= logging.DEBUG else None

                # 檢查是否為 ChatGPT 返回的錯誤訊息
                if content and content.strip().startswith('ERROR:'):
                    error_msg = content.strip()
                    logger.warning(f"ChatGPT returned extraction error for URL {url_record.id}: {error_msg[:200]}")
                    return ContentResult(
                        url_id=url_record.id,
                        success=False,
                        content="",
                        error_message=error_msg
                    )

                # 如果有 debug 信息，添加到內容末尾
                if debug_info and content:
                    content += f"\n\n---\n## Debug Information\n{debug_info}"

                if content and len(content.strip()) > 100:  # 基本內容長度檢查
                    if debug_info:
                        logger.info(f"Successfully extracted content for URL {url_record.id} ({processing_time:.2f}s) with debug info")
                    else:
                        logger.info(f"Successfully extracted content for URL {url_record.id} ({processing_time:.2f}s)")
                    return ContentResult(
                        url_id=url_record.id,
                        success=True,
                        content=content,
                        error_message=None
                    )
                else:
                    error_msg = "Extracted content is too short or empty"
                    logger.warning(f"Content quality issue for URL {url_record.id}: {error_msg}")
                    return ContentResult(
                        url_id=url_record.id,
                        success=False,
                        content=content or "",
                        error_message=error_msg
                    )
            else:
                error_msg = "Failed to get valid response from OpenAI API"
                logger.error(f"API response error for URL {url_record.id}: {error_msg}")
                return ContentResult(
                    url_id=url_record.id,
                    success=False,
                    content="",
                    error_message=error_msg
                )

        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"Content extraction failed: {str(e)}"
            logger.error(f"Exception during extraction for URL {url_record.id}: {error_msg}", exc_info=True)

            return ContentResult(
                url_id=url_record.id,
                success=False,
                content="",
                error_message=error_msg
            )

    async def _call_openai_api(self, url: str) -> Optional[Any]:
        """
        調用 OpenAI Responses API with retry logic

        Args:
            url: 目標 URL

        Returns:
            API 回應物件或 None
        """
        for attempt in range(self.max_retries + 1):
            try:
                logger.debug(f"API call attempt {attempt + 1} for URL: {url}")

                # 使用 Responses API + Web Search Tool with optimization
                api_config = {
                    "model": self.model,
                    "tools": [{"type": "web_search"}],
                    "input": [
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": f"Extract and clean the content from the provided URL using web search. Return clean markdown with YAML frontmatter: {url}"}
                    ],
                    "timeout": self.timeout,
                    "reasoning": {"effort": "low"},  # 降低推理深度以減少 token 使用
                }

                # Debug 模式下包含詳細搜索信息
                import logging
                root_logger = logging.getLogger()
                if root_logger.level <= logging.DEBUG:
                    api_config["include"] = [
                        "web_search_call.results"
                    ]

                response = self.client.responses.create(**api_config)

                logger.debug(f"API call successful for URL: {url}")
                return response

            except openai.RateLimitError as e:
                if attempt < self.max_retries:
                    wait_time = (2 ** attempt) * 5  # Exponential backoff: 5, 10, 20 seconds
                    logger.warning(f"Rate limit hit, retrying in {wait_time}s (attempt {attempt + 1})")
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    logger.error(f"Rate limit exceeded after {self.max_retries} retries")
                    raise e

            except openai.APITimeoutError as e:
                if attempt < self.max_retries:
                    wait_time = (2 ** attempt) * 3  # Exponential backoff: 3, 6, 12 seconds
                    logger.warning(f"API timeout, retrying in {wait_time}s (attempt {attempt + 1})")
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    logger.error(f"API timeout after {self.max_retries} retries")
                    raise e

            except (openai.APIConnectionError, openai.InternalServerError) as e:
                if attempt < self.max_retries:
                    wait_time = (2 ** attempt) * 2  # Exponential backoff: 2, 4, 8 seconds
                    logger.warning(f"API connection/server error, retrying in {wait_time}s (attempt {attempt + 1})")
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    logger.error(f"API connection/server error after {self.max_retries} retries")
                    raise e

            except Exception as e:
                logger.error(f"Unexpected API error: {e}")
                raise e

        return None

    def _extract_content_from_response(self, response: Any) -> str:
        """
        從 OpenAI API 回應中提取內容

        Args:
            response: OpenAI API 回應物件

        Returns:
            提取的內容字串
        """
        try:
            # 從 Responses API 回應中提取內容
            # 正確的結構: response.output[] 包含多個項目，我們需要找到 message 類型
            if hasattr(response, 'output') and response.output:
                for output_item in response.output:
                    # 尋找 message 類型的輸出
                    if hasattr(output_item, 'type') and output_item.type == 'message':
                        if hasattr(output_item, 'content') and output_item.content:
                            # content 是列表，包含 text 項目
                            for content_item in output_item.content:
                                if hasattr(content_item, 'type') and content_item.type == 'output_text':
                                    if hasattr(content_item, 'text'):
                                        logger.debug("Successfully extracted content from response.output")
                                        return content_item.text

                # 如果沒找到 message，記錄所有 output 類型用於 debug
                output_types = [getattr(item, 'type', 'unknown') for item in response.output]
                logger.debug(f"Output types found: {output_types}")

            # 備用：嘗試舊版 API 格式
            if hasattr(response, 'choices') and response.choices:
                choice = response.choices[0]
                if hasattr(choice, 'message') and hasattr(choice.message, 'content'):
                    logger.debug("Extracted content from choices format")
                    return choice.message.content

            # 最後備用：轉換整個回應為字串（用於 debug）
            logger.warning("Unable to extract content from response, attempting string conversion")
            response_str = str(response)
            logger.debug(f"Response structure (first 500 chars): {response_str[:500]}")
            return response_str

        except Exception as e:
            logger.error(f"Error extracting content from response: {e}")
            return ""

    def _extract_debug_info(self, response: Any, url: str) -> str:
        """
        從 API 回應中提取 debug 信息

        Args:
            response: OpenAI API 回應物件
            url: 原始 URL

        Returns:
            格式化的 debug 信息字串
        """
        try:
            debug_sections = []
            debug_sections.append(f"**Original URL**: {url}")

            # 提取 web search calls 信息
            web_searches = []
            citations = []
            sources = []

            if hasattr(response, 'output') and response.output:
                for output_item in response.output:
                    # Web search call 信息
                    if hasattr(output_item, 'type') and output_item.type == 'web_search_call':
                        search_info = {
                            'id': getattr(output_item, 'id', 'unknown'),
                            'status': getattr(output_item, 'status', 'unknown')
                        }

                        # 提取搜索結果
                        if hasattr(output_item, 'results'):
                            results = output_item.results
                            if hasattr(results, 'query'):
                                search_info['query'] = results.query
                            if hasattr(results, 'sources') and results.sources:
                                search_info['sources'] = [str(source) for source in results.sources]
                                sources.extend(results.sources)

                        web_searches.append(search_info)

                    # 提取 message 中的 citations
                    elif hasattr(output_item, 'type') and output_item.type == 'message':
                        if hasattr(output_item, 'content') and output_item.content:
                            for content_item in output_item.content:
                                if hasattr(content_item, 'annotations'):
                                    for annotation in content_item.annotations:
                                        if getattr(annotation, 'type', None) == 'url_citation':
                                            citations.append({
                                                'url': getattr(annotation, 'url', 'unknown'),
                                                'title': getattr(annotation, 'title', 'unknown'),
                                                'start_index': getattr(annotation, 'start_index', 0),
                                                'end_index': getattr(annotation, 'end_index', 0)
                                            })

            # 格式化 debug 信息
            if web_searches:
                debug_sections.append("### Web Search Calls")
                for i, search in enumerate(web_searches, 1):
                    debug_sections.append(f"**Search {i}:**")
                    debug_sections.append(f"- ID: `{search['id']}`")
                    debug_sections.append(f"- Status: `{search['status']}`")
                    debug_sections.append(f"- Query: `{search.get('query', 'N/A')}`")
                    if search.get('sources'):
                        debug_sections.append(f"- Sources Count: {len(search['sources'])}")

            if sources:
                debug_sections.append("### Sources Consulted")
                for i, source in enumerate(sources, 1):
                    debug_sections.append(f"{i}. {source}")

            if citations:
                debug_sections.append("### URL Citations")
                for i, citation in enumerate(citations, 1):
                    debug_sections.append(f"**Citation {i}:**")
                    debug_sections.append(f"- URL: {citation['url']}")
                    debug_sections.append(f"- Title: {citation['title']}")
                    debug_sections.append(f"- Position: {citation['start_index']}-{citation['end_index']}")

            # 統計信息
            debug_sections.append("### Statistics")
            debug_sections.append(f"- Web searches performed: {len(web_searches)}")
            debug_sections.append(f"- Sources consulted: {len(sources)}")
            debug_sections.append(f"- Citations included: {len(citations)}")

            return "\n".join(debug_sections)

        except Exception as e:
            logger.error(f"Error extracting debug info: {e}")
            return f"Debug info extraction failed: {str(e)}"

    def get_usage_stats(self) -> Dict[str, Any]:
        """
        獲取使用統計（佔位符方法）

        Returns:
            使用統計字典
        """
        return {
            "model": self.model,
            "total_requests": 0,  # 實際使用時可以實現計數器
            "total_tokens": 0     # 實際使用時可以實現計數器
        }