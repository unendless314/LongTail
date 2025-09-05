#!/usr/bin/env python3
"""
Unified configuration access for Stage1.

Provides consistent access to provider, model, max_tokens, temperature,
rate_limit, and stage1 batch size, with model-specific rules.
"""

from typing import Any, Dict, Optional

try:
    from ...utils.config_loader import get_config
except ImportError:  # fallback if executed differently
    from utils.config_loader import get_config  # type: ignore


class LLMParams:
    @staticmethod
    def infer_provider(model_name: str) -> str:
        name = (model_name or '').lower()
        if 'claude' in name or 'anthropic' in name or 'sonnet' in name or 'opus' in name or 'haiku' in name:
            return 'claude'
        # 2025年當前可用的 OpenAI 模型：gpt-4o-mini, gpt-5-mini
        return 'openai'

    @staticmethod
    def get_llm_params(llm_client: Optional[Any] = None, provider: Optional[str] = None) -> Dict[str, Any]:
        cfg = get_config()
        model_name = (getattr(llm_client, 'model_name', '') if llm_client else '') or ''
        prov = (provider or LLMParams.infer_provider(model_name)).lower()

        llm_cfg = cfg.get_llm_config(prov)
        proc_cfg = cfg.get_processing_config('stage1')

        # parameters
        max_tokens = llm_cfg.get('max_tokens') or 2000  # no large hardcoded fallback
        temperature = llm_cfg.get('temperature', 0.1)
        rate_limit = llm_cfg.get('rate_limit', 60)
        batch_size = proc_cfg.get('batch_size', 50)

        # model-specific rules
        mn = model_name.replace('_', '-').lower()
        if 'gpt-5-mini' in mn or 'gpt5-mini' in mn:
            temperature = 1.0

        return {
            'provider': prov,
            'model_name': model_name,
            'max_tokens': max_tokens,
            'temperature': temperature,
            'rate_limit': rate_limit,
            'batch_size': batch_size,
        }

    @staticmethod
    def get_max_tokens(llm_client: Optional[Any] = None, provider: Optional[str] = None) -> int:
        return LLMParams.get_llm_params(llm_client, provider)['max_tokens']

    @staticmethod
    def get_temperature(llm_client: Optional[Any] = None, provider: Optional[str] = None) -> float:
        return LLMParams.get_llm_params(llm_client, provider)['temperature']

    @staticmethod
    def get_batch_size() -> int:
        cfg = get_config()
        return cfg.get_processing_config('stage1').get('batch_size', 50)
