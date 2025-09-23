#!/usr/bin/env python3
"""
Gemini 網頁搜尋功能驗證腳本

這個腳本用來測試 Gemini API 是否正確使用了網頁搜尋功能。
會執行一些需要最新資訊的查詢，然後檢查 API 回應中的 grounding metadata。
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

# 添加 src 目錄到路徑
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from clients.gemini_client import GeminiClient

# 設置日誌格式
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

# 測試查詢（需要最新資訊的問題）
TEST_QUERIES = [
    {
        "name": "最新新聞查詢",
        "system_prompt": "你是一個新聞資訊助手，需要提供最新、準確的資訊。",
        "user_message": "2024年12月有什麼重要的科技新聞？請提供具體的事件和日期。"
    },
    {
        "name": "加密貨幣價格查詢",
        "system_prompt": "你是一個加密貨幣分析師，需要提供最新的市場資訊。",
        "user_message": "比特幣今天的價格是多少？最近一週的走勢如何？"
    },
    {
        "name": "即時事件查詢",
        "system_prompt": "你是一個即時資訊助手。",
        "user_message": "今天台灣的天氣如何？有什麼重要新聞嗎？"
    }
]

async def test_web_search_functionality():
    """測試網頁搜尋功能"""

    # 檢查 API Key
    if not os.getenv('GEMINI_API_KEY'):
        logger.error("❌ 請設置 GEMINI_API_KEY 環境變數")
        return False

    logger.info("🚀 開始測試 Gemini 網頁搜尋功能...")

    # 測試配置：啟用網頁搜尋
    config_with_search = {
        'model': 'gemini-2.5-flash',
        'timeout': 120,
        'max_retries': 3,
        'web_search_enabled': True
    }

    # 測試配置：關閉網頁搜尋
    config_without_search = {
        'model': 'gemini-2.5-flash',
        'timeout': 120,
        'max_retries': 3,
        'web_search_enabled': False
    }

    try:
        # 建立客戶端
        client_with_search = GeminiClient(config_with_search)
        client_without_search = GeminiClient(config_without_search)

        logger.info("✅ Gemini 客戶端初始化成功")

        # 對比測試
        for i, query in enumerate(TEST_QUERIES):
            logger.info(f"\n{'='*60}")
            logger.info(f"📝 測試 {i+1}: {query['name']}")
            logger.info(f"{'='*60}")

            # 測試啟用網頁搜尋
            logger.info("\n🔍 測試 1: 啟用網頁搜尋")
            logger.info("-" * 40)
            response_with = await client_with_search.generate_content(
                query['system_prompt'],
                query['user_message']
            )

            if response_with.success:
                logger.info(f"✅ 回應成功 (長度: {len(response_with.content)} 字元)")
                # 簡短顯示回應內容
                preview = response_with.content[:200] + "..." if len(response_with.content) > 200 else response_with.content
                logger.info(f"📄 回應預覽: {preview}")
            else:
                logger.error(f"❌ 回應失敗: {response_with.error_message}")

            # 測試關閉網頁搜尋
            logger.info("\n🚫 測試 2: 關閉網頁搜尋")
            logger.info("-" * 40)
            response_without = await client_without_search.generate_content(
                query['system_prompt'],
                query['user_message']
            )

            if response_without.success:
                logger.info(f"✅ 回應成功 (長度: {len(response_without.content)} 字元)")
                preview = response_without.content[:200] + "..." if len(response_without.content) > 200 else response_without.content
                logger.info(f"📄 回應預覽: {preview}")
            else:
                logger.error(f"❌ 回應失敗: {response_without.error_message}")

            # 等待一下避免 rate limiting
            if i < len(TEST_QUERIES) - 1:
                logger.info("\n⏸️ 等待 2 秒避免速率限制...")
                await asyncio.sleep(2)

        logger.info(f"\n{'='*60}")
        logger.info("🎉 測試完成！")
        logger.info("💡 檢查上面的日誌輸出：")
        logger.info("   - 看到 '🌐 Gemini 使用了網頁搜尋' = 網頁搜尋正常工作")
        logger.info("   - 看到 '🔍 搜尋查詢' = 實際執行了搜尋")
        logger.info("   - 看到 '📍 來源' = 找到了參考資料")
        logger.info("   - 啟用 vs 關閉搜尋的回應應該有明顯差異")
        logger.info(f"{'='*60}")

        return True

    except Exception as e:
        logger.error(f"❌ 測試過程中發生錯誤: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主函數"""
    print("🧪 Gemini 網頁搜尋功能驗證工具")
    print("=" * 50)
    print("此工具會測試 Gemini API 的網頁搜尋功能")
    print("請確保已設置 GEMINI_API_KEY 環境變數")
    print("=" * 50)

    # 執行異步測試
    success = asyncio.run(test_web_search_functionality())

    if success:
        print("\n✅ 測試執行完成！請檢查日誌輸出確認網頁搜尋功能。")
        sys.exit(0)
    else:
        print("\n❌ 測試執行失敗！")
        sys.exit(1)

if __name__ == "__main__":
    main()