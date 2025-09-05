#!/usr/bin/env python3
"""
LLM 客戶端模組 - 向後相容介面

支援多種 LLM 服務的統一介面，包括提示詞優化和成本控制。
此文件維持向後相容性，實際實現已模組化到 llm/ 子目錄。

支援的 LLM 服務：
- OpenAI (GPT-5-mini, GPT-4o-mini)
- Claude (Anthropic)
- 本地模組 (未來擴展)

設計原則：
- 統一介面
- 容錯處理  
- 成本追蹤
- 請求限速
"""

# 導入新的模組化實現，維持向後相容
try:
    # 嘗試相對導入（模組內部使用時）
    from .llm import (
        BaseLLMClient,
        LLMUsage,
        create_llm_client,
        RateLimitedLLMClient,
        MockLLMClient,
        OpenAIClient,
        ClaudeClient
    )
except ImportError:
    # 直接執行時的絕對導入
    import sys
    import os
    sys.path.append(os.path.dirname(__file__))
    from llm import (
        BaseLLMClient,
        LLMUsage,
        create_llm_client,
        RateLimitedLLMClient,
        MockLLMClient,
        OpenAIClient,
        ClaudeClient
    )

import logging

logger = logging.getLogger(__name__)

# 向後相容性：重新導出主要類別和函數
# 實際實現已經移至 llm/ 子模組

# 所有實現已移至 llm/ 子模組，此處維持向後相容性

def main():
    """測試 LLM 客戶端"""
    import logging
    logging.basicConfig(level=logging.INFO)
    
    print("🧪 測試 LLM 客戶端")
    print("=" * 50)
    
    # 測試模擬客戶端
    print("\\n1️⃣ 測試模擬客戶端")
    mock_client = create_llm_client('mock')
    
    test_prompts = [
        "New DeFi token launches with $10M IDO next week",
        "Bitcoin price analysis shows bullish momentum",
        "Cryptocurrency education for beginners"
    ]
    
    for i, prompt in enumerate(test_prompts):
        try:
            response = mock_client.complete(f"分析文章: {prompt}")
            print(f"   提示 {i+1}: {response[:50]}...")
        except Exception as e:
            print(f"   提示 {i+1} 失敗: {e}")
    
    # 顯示使用統計
    print("\\n2️⃣ 使用統計")
    stats = mock_client.get_usage_stats()
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    # 測試成本估算
    print("\\n3️⃣ 成本估算")
    cost = mock_client.estimate_cost(200, 50)  # 200 prompt + 50 completion tokens
    print(f"   200+50 tokens 成本: ${cost:.6f}")
    
    print("\\n✅ LLM 客戶端測試完成")

if __name__ == "__main__":
    main()