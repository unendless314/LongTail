#!/usr/bin/env python3
"""
負面關鍵字過濾（黑名單）最小實作測試
"""

import os
import sys
import tempfile
import importlib

# 確保倉庫根目錄在路徑中
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))


def _prepare_env_with_negative_list(terms):
    """建立臨時負面詞清單並設置環境變數。"""
    temp_dir = tempfile.mkdtemp()
    neg_path = os.path.join(temp_dir, 'neg.txt')
    with open(neg_path, 'w', encoding='utf-8') as f:
        for t in terms:
            f.write(t + "\n")
    os.environ['NEGATIVE_FILTER_ENABLED'] = 'True'
    os.environ['NEGATIVE_LIST_PATH'] = neg_path
    return neg_path


def test_negative_filter_basic_match():
    """命中 newsletter 與 press release 應被檢出。"""
    _prepare_env_with_negative_list(['newsletter', 'press release'])

    # 重新載入配置與主模塊
    import config
    import main
    importlib.reload(config)
    importlib.reload(main)

    monitor = main.RSSMonitor()

    # 命中情況
    hits = monitor.check_negative_keywords(
        title="Weekly Roundup: DeFi Updates",
        content="Subscribe to our newsletter for more.",
        categories_text=""
    )
    assert any('newsletter' in h.lower() or 'roundup' in h.lower() for h in hits), f"應該命中負面詞，但得到: {hits}"


def test_negative_filter_no_match():
    """不包含負面詞時不應命中。"""
    _prepare_env_with_negative_list(['newsletter', 'press release'])

    import config
    import main
    importlib.reload(config)
    importlib.reload(main)

    monitor = main.RSSMonitor()
    hits = monitor.check_negative_keywords(
        title="Airdrop Launch Today",
        content="We are excited to launch our mainnet.",
        categories_text=""
    )
    assert len(hits) == 0, f"不應命中負面詞，但得到: {hits}"


if __name__ == '__main__':
    # 允許直接運行此測試
    try:
        test_negative_filter_basic_match()
        test_negative_filter_no_match()
        print("✅ 負面關鍵字過濾測試通過")
    except AssertionError as e:
        print(f"❌ 測試失敗: {e}")
        sys.exit(1)
