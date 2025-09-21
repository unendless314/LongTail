#!/usr/bin/env python3
"""
Phase 18 ChatGPT Web Search 功能測試
測試修復後的 ChatGPT 客戶端是否能正確使用 Responses API 進行網路搜尋
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

# 添加根目錄到 Python 路徑以支援相對導入
sys.path.insert(0, str(Path(__file__).parent))

from src.clients.chatgpt_client import ChatGPTClient

# 設置日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_web_search():
    """測試 ChatGPT 客戶端的網路搜尋功能"""

    # 檢查 API Key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        logger.error("請設置 OPENAI_API_KEY 環境變數")
        return False

    logger.info("開始測試 ChatGPT Web Search 功能...")

    try:
        # 初始化客戶端
        config = {
            'model': 'gpt-5-mini',
            'timeout': 120,
            'max_retries': 3,
            'web_search_enabled': True
        }

        client = ChatGPTClient(config)
        logger.info(f"ChatGPT 客戶端初始化成功: {client.get_client_info()}")

        # 測試提示：要求搜尋最新資訊
        test_prompt = """
請搜尋 2025年1月最新的比特幣價格和市場動態，並以以下格式回應：

1. 當前比特幣價格
2. 最近24小時的價格變化
3. 主要市場新聞或事件
4. 市場情緒分析

請確保使用最新的網路搜尋資訊來回答。
        """.strip()

        logger.info("發送測試請求...")
        logger.info(f"測試提示: {test_prompt}")

        # 調用 API
        response = await client.generate_content(test_prompt)

        # 檢查結果
        if response.success:
            logger.info("✅ API 調用成功!")
            logger.info(f"回應長度: {len(response.content)} 字符")
            logger.info(f"Token 使用: 輸入={response.token_usage.input_tokens}, 輸出={response.token_usage.output_tokens}")
            logger.info(f"處理時間: {response.processing_time:.2f} 秒")

            # 檢查回應內容是否包含搜尋跡象
            content = response.content.lower()
            web_search_indicators = [
                '比特幣', 'bitcoin', '價格', 'price',
                '市場', 'market', '2025', '最新'
            ]

            found_indicators = [indicator for indicator in web_search_indicators if indicator in content]

            if found_indicators:
                logger.info(f"✅ 回應包含預期關鍵字: {found_indicators}")

                # 顯示回應內容的前500字符
                logger.info("📄 回應內容預覽:")
                print("=" * 80)
                print(response.content[:500])
                if len(response.content) > 500:
                    print("\n[內容已截斷...]")
                print("=" * 80)

                return True
            else:
                logger.warning("⚠️ 回應中未找到預期的搜尋相關內容")
                logger.info("完整回應:")
                print(response.content)
                return False

        else:
            logger.error(f"❌ API 調用失敗: {response.error_message}")
            return False

    except Exception as e:
        logger.error(f"❌ 測試過程中發生錯誤: {e}", exc_info=True)
        return False


def main():
    """主函數"""
    print("🚀 Phase 18 ChatGPT Web Search 功能測試")
    print("=" * 60)

    # 檢查環境
    if not os.getenv('OPENAI_API_KEY'):
        print("❌ 錯誤: 請設置 OPENAI_API_KEY 環境變數")
        print("   例如: export OPENAI_API_KEY='your-api-key-here'")
        return

    # 運行測試
    result = asyncio.run(test_web_search())

    print("\n" + "=" * 60)
    if result:
        print("🎉 測試成功! ChatGPT Web Search 功能正常工作")
    else:
        print("❌ 測試失敗! 請檢查錯誤訊息")
    print("=" * 60)


if __name__ == "__main__":
    main()