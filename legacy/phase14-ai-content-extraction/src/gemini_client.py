"""
Phase 14 Gemini Client
Gemini 2.5 Flash API 调用、重试机制、YAML 格式验证
"""

import os
import asyncio
import random
import logging
from typing import Dict, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
from collections import defaultdict

import google.generativeai as genai
import frontmatter


@dataclass
class ContentResult:
    """
    Gemini API 处理结果
    统一的内容处理结果数据结构
    """
    url_id: int                         # 对应 URLRecord ID
    success: bool                       # 处理是否成功
    content: str                        # YAML frontmatter + Markdown 内容
    error_message: Optional[str] = None # 错误详情（失败时）


class GeminiClient:
    """
    Gemini 2.5 Flash 客户端
    负责 API 调用、重试机制、内容验证
    """

    # 错误分类常量（与 ErrorLogger.ERROR_CATEGORIES 保持一致）
    RETRY_WORTHY_ERRORS = {
        "API_RATE_LIMIT",
        "API_TIMEOUT",
        "API_SERVER_ERROR",
        "API_NETWORK_ERROR"
    }

    NO_RETRY_ERRORS = {
        "API_AUTH_ERROR",
        "INVALID_RESPONSE",
        "UNSUPPORTED_FILE_TYPE",
        "CONTENT_QUALITY_LOW",
        "URL_INACCESSIBLE"
    }

    def __init__(self, config: Dict[str, Any]):
        """
        初始化 Gemini 客户端

        Args:
            config: Gemini 配置字典，来自 ConfigManager
        """
        self.logger = logging.getLogger(__name__)

        # 基本配置
        self.api_key = config['api_key']
        self.model_name = config.get('model', 'gemini-2.5-flash')
        self.timeout = config.get('timeout', 120)
        self.max_retries = config.get('max_retries', 3)

        # 重试配置
        self.base_delay = config.get('base_delay', 2.0)
        self.max_delay = config.get('max_delay', 60.0)
        self.jitter = config.get('jitter', 0.1)

        # 提示词配置
        prompt_file = config.get('prompt_file', 'config/prompts/default.txt')
        self.prompt_template = self._load_prompt(prompt_file)

        # 生成参数配置化
        generation_defaults = {
            'temperature': 0.1,
            'max_output_tokens': 8192,
        }

        # 从嵌套配置中读取生成参数
        config_generation = config.get('generation_config', {})
        self.generation_config = {}

        for key, default_value in generation_defaults.items():
            self.generation_config[key] = config_generation.get(key, default_value)

        self.logger.debug(f"Generation config: {self.generation_config}")

        # 配置 Gemini API
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(self.model_name)

        self.logger.info(f"Gemini client initialized: model={self.model_name}, timeout={self.timeout}s")

    def _load_prompt(self, prompt_file: str) -> str:
        """
        从配置文件加载提示词模板

        Args:
            prompt_file: 提示词文件路径

        Returns:
            提示词模板字符串
        """
        try:
            prompt_path = Path(prompt_file)
            if not prompt_path.exists():
                self.logger.warning(f"Prompt file not found: {prompt_file}, using default")
                return self._get_default_prompt()

            with open(prompt_path, 'r', encoding='utf-8') as f:
                prompt = f.read().strip()

            self.logger.debug(f"Loaded prompt from: {prompt_file}")
            return prompt

        except Exception as e:
            self.logger.error(f"Failed to load prompt from {prompt_file}: {e}")
            return self._get_default_prompt()

    def _get_default_prompt(self) -> str:
        """
        获取默认提示词模板

        Returns:
            默认提示词字符串
        """
        return """
Role: Content Extraction & Markdown Formatter

Goal: Given {url}, extract the main article and output clean Markdown + metadata.

Steps:
1) Fetch {url}. If 404/timeout/login/paywall prevents capture → use Error format.
2) Extract only the article body: title, paragraphs, lists, images. Exclude nav/ads/sidebars.
3) Normalize to clean Markdown format.

Output (return this structure only):
---
summary: "< less than 200 char summary>"
keywords: ["k1","k2","k3"]
reflection_question: "thought-provoking question about implications"
---

# {extracted_title}

{clean_markdown_body}

Error format (when failing):
ERROR: <specific reason>
"""

    def _prepare_prompt(self, url: str) -> str:
        """
        准备带参数的提示词

        Args:
            url: 目标网页 URL

        Returns:
            参数化后的提示词
        """
        try:
            # 安全的参数化：使用 defaultdict 避免 KeyError
            params = defaultdict(str, {'url': url})
            return self.prompt_template.format_map(params)
        except Exception as e:
            self.logger.warning(f"Prompt formatting failed, using simple replacement: {e}")
            # 回退到简单字符串替换
            return self.prompt_template.replace('{url}', url)

    def _classify_error(self, error: Exception) -> str:
        """
        分类 API 错误类型

        Args:
            error: 异常对象

        Returns:
            错误类型字符串
        """
        error_str = str(error).lower()

        # 具体 HTTP 状态码检查
        if '429' in error_str or any(term in error_str for term in ['rate limit', 'quota', 'too many requests']):
            return "RATE_LIMIT"

        if '403' in error_str or any(term in error_str for term in ['forbidden', 'access denied']):
            return "AUTH_ERROR"

        if '401' in error_str or any(term in error_str for term in ['unauthorized', 'auth', 'key', 'credential']):
            return "AUTH_ERROR"

        if '404' in error_str or any(term in error_str for term in ['not found', 'inaccessible']):
            return "URL_INACCESSIBLE"

        if any(code in error_str for code in ['500', '502', '503', '504']) or 'server error' in error_str:
            return "SERVER_ERROR_5XX"

        # 处理 SDK 特定异常类型
        error_type = type(error).__name__
        if 'timeout' in error_type.lower() or 'timeout' in error_str:
            return "TIMEOUT"

        if 'network' in error_type.lower() or any(term in error_str for term in ['network', 'connection', 'dns']):
            return "NETWORK_ERROR"

        # 泛化检查
        if any(term in error_str for term in ['quota', 'limit', 'throttle']):
            return "RATE_LIMIT"

        if any(term in error_str for term in ['permission', 'credential', 'api key']):
            return "AUTH_ERROR"

        if any(term in error_str for term in ['unsupported', 'file type']):
            return "UNSUPPORTED_FILE_TYPE"

        # 默认为无效响应
        return "INVALID_RESPONSE"

    def _is_retry_worthy(self, error_type: str) -> bool:
        """
        判断错误是否值得重试

        Args:
            error_type: 错误类型

        Returns:
            True 如果应该重试
        """
        return error_type in self.RETRY_WORTHY_ERRORS

    def _calculate_delay(self, attempt: int) -> float:
        """
        计算指数退避延迟时间

        Args:
            attempt: 当前重试次数 (0-based)

        Returns:
            延迟秒数
        """
        # 指数退避: base_delay * (2 ** attempt)
        delay = self.base_delay * (2 ** attempt)

        # 限制最大延迟
        delay = min(delay, self.max_delay)

        # 添加抖动 (±10%)
        jitter_amount = delay * self.jitter
        delay += random.uniform(-jitter_amount, jitter_amount)

        return max(0, delay)

    def _validate_yaml_format(self, ai_response: str) -> Tuple[bool, Dict[str, Any], str]:
        """
        验证 AI 响应的 YAML frontmatter 格式

        Args:
            ai_response: AI 的原始响应

        Returns:
            (is_valid, metadata, content) 元组
        """
        try:
            # 使用 python-frontmatter 解析
            post = frontmatter.loads(ai_response)

            # 检查是否有 frontmatter
            if not post.metadata:
                return False, {}, "No YAML frontmatter found"

            # 检查必需字段
            required_fields = ['summary', 'keywords', 'reflection_question']
            missing_fields = []

            for field in required_fields:
                if field not in post.metadata:
                    missing_fields.append(field)

            if missing_fields:
                return False, post.metadata, f"Missing required fields: {missing_fields}"

            # 验证字段类型和内容
            summary = post.metadata.get('summary')
            if not isinstance(summary, str) or len(summary.strip()) == 0:
                return False, post.metadata, "summary must be a non-empty string"

            keywords = post.metadata.get('keywords')
            if not isinstance(keywords, list) or len(keywords) == 0:
                return False, post.metadata, "keywords must be a non-empty list"

            # 验证 keywords 中的元素都是字符串
            for i, keyword in enumerate(keywords):
                if not isinstance(keyword, str) or len(keyword.strip()) == 0:
                    return False, post.metadata, f"keywords[{i}] must be a non-empty string"

            reflection_question = post.metadata.get('reflection_question')
            if not isinstance(reflection_question, str) or len(reflection_question.strip()) == 0:
                return False, post.metadata, "reflection_question must be a non-empty string"

            # 检查内容长度
            content = post.content.strip()
            if len(content) < 100:
                return False, post.metadata, f"Content too short ({len(content)} < 100 characters)"

            # 检查内容是否包含 Markdown 标题
            if not any(line.strip().startswith('#') for line in content.split('\n')[:10]):
                return False, post.metadata, "Content should contain at least one Markdown heading"

            return True, post.metadata, content

        except Exception as e:
            return False, {}, f"Frontmatter parsing error: {str(e)}"

    async def extract_content(self, url_record) -> ContentResult:
        """
        使用 Gemini API 提取和清洗网页内容

        Args:
            url_record: URLRecord 对象

        Returns:
            ContentResult 处理结果
        """
        start_time = asyncio.get_event_loop().time()
        self.logger.info(f"Processing URL {url_record.id}: {url_record.url}")

        # 准备提示词
        prompt = self._prepare_prompt(url_record.url)

        # 执行带重试的 API 调用
        for attempt in range(self.max_retries + 1):
            try:
                self.logger.debug(f"Attempt {attempt + 1}/{self.max_retries + 1} for URL {url_record.id}")

                # 非阻塞的 Gemini API 调用，带超时控制
                response = await asyncio.wait_for(
                    asyncio.to_thread(
                        self.model.generate_content,
                        prompt,
                        generation_config=self.generation_config
                    ),
                    timeout=self.timeout
                )

                # 检查响应状态
                if not response.candidates:
                    raise Exception("No candidates returned from Gemini API")

                candidate = response.candidates[0]

                # 检查 finish_reason (安全过滤等)
                if hasattr(candidate, 'finish_reason') and candidate.finish_reason:
                    if candidate.finish_reason == 2:  # SAFETY
                        raise Exception("Content blocked by safety filters")
                    elif candidate.finish_reason == 3:  # RECITATION
                        raise Exception("Content blocked due to recitation concerns")
                    elif candidate.finish_reason != 1:  # 1 = STOP (正常完成)
                        raise Exception(f"Generation stopped with reason: {candidate.finish_reason}")

                # 检查响应文本
                if not response.text or len(response.text.strip()) == 0:
                    raise Exception("Empty response from Gemini API")

                # 记录响应基本信息
                response_length = len(response.text)
                processing_time = asyncio.get_event_loop().time() - start_time
                self.logger.debug(f"URL {url_record.id} - Response received: {response_length} chars in {processing_time:.2f}s")

                # 验证 YAML 格式
                is_valid, metadata, content = self._validate_yaml_format(response.text)

                if not is_valid:
                    error_msg = f"Invalid YAML format: {content}"
                    self.logger.warning(f"URL {url_record.id} - {error_msg}")

                    # 记录响应片段用于诊断 (前200字符，避免日志过长)
                    response_preview = response.text[:200] + "..." if len(response.text) > 200 else response.text
                    self.logger.debug(f"Invalid response preview: {response_preview}")

                    # YAML 格式错误不重试
                    return ContentResult(
                        url_id=url_record.id,
                        success=False,
                        content="",
                        error_message=error_msg
                    )

                # 成功处理
                total_time = asyncio.get_event_loop().time() - start_time
                self.logger.info(f"Successfully processed URL {url_record.id} in {total_time:.2f}s - Content: {response_length} chars")
                return ContentResult(
                    url_id=url_record.id,
                    success=True,
                    content=response.text,
                    error_message=None
                )

            except asyncio.TimeoutError:
                error_msg = f"TIMEOUT: Request timeout after {self.timeout}s"
                self.logger.warning(f"URL {url_record.id} attempt {attempt + 1} failed: {error_msg}")

                # 超时错误可以重试
                if attempt == self.max_retries:
                    self.logger.error(f"URL {url_record.id} - Max retries exceeded: {error_msg}")
                    return ContentResult(
                        url_id=url_record.id,
                        success=False,
                        content="",
                        error_message=f"Max retries exceeded. Last error: {error_msg}"
                    )

                # 计算延迟并等待
                delay = self._calculate_delay(attempt)
                self.logger.info(f"URL {url_record.id} - Retrying in {delay:.2f}s...")
                await asyncio.sleep(delay)

            except Exception as e:
                error_type = self._classify_error(e)
                error_msg = f"{error_type}: {str(e)}"

                self.logger.warning(f"URL {url_record.id} attempt {attempt + 1} failed: {error_msg}")

                # 检查是否应该重试
                if not self._is_retry_worthy(error_type):
                    self.logger.error(f"URL {url_record.id} - Non-retry error: {error_msg}")
                    return ContentResult(
                        url_id=url_record.id,
                        success=False,
                        content="",
                        error_message=error_msg
                    )

                # 如果是最后一次尝试，返回失败
                if attempt == self.max_retries:
                    self.logger.error(f"URL {url_record.id} - Max retries exceeded: {error_msg}")
                    return ContentResult(
                        url_id=url_record.id,
                        success=False,
                        content="",
                        error_message=f"Max retries exceeded. Last error: {error_msg}"
                    )

                # 计算延迟并等待
                delay = self._calculate_delay(attempt)
                self.logger.info(f"URL {url_record.id} - Retrying in {delay:.2f}s...")
                await asyncio.sleep(delay)

        # 这行代码理论上不会执行到
        return ContentResult(
            url_id=url_record.id,
            success=False,
            content="",
            error_message="Unexpected error in retry loop"
        )