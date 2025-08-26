#!/usr/bin/env python3
"""
驗證與銷售相關的正面高置信度短語（token sale / TGE 等）能被檢測為 high。
"""

import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

import unittest
import importlib


class TestSalePhrases(unittest.TestCase):
    def setUp(self):
        # 確保使用 balanced 策略（包含 sale 相關關鍵字）
        os.environ['RSS_STRATEGY'] = 'balanced'
        # 重新載入配置與主模組以反映CSV變更
        import config
        import main
        importlib.reload(config)
        importlib.reload(main)
        self.monitor = main.RSSMonitor()

    def _assert_high(self, title, content):
        kws, conf = self.monitor.detect_keywords(title, content)
        self.assertEqual(conf, 'high', f"應為 high，但得到 {conf}；kws={kws}")
        self.assertGreater(len(kws), 0)

    def test_token_sale(self):
        self._assert_high('Upcoming Token Sale', 'Project announces token sale next week')

    def test_public_sale(self):
        self._assert_high('Public Sale Is Live', 'The public sale starts now')

    def test_presale_variants(self):
        self._assert_high('Presale Opens', 'Join our presale today')
        self._assert_high('Pre-Sale Starts', 'The pre-sale is open')

    def test_node_sale(self):
        self._assert_high('Node Sale Round 2', 'Node sale kicks off')

    def test_sale_status(self):
        self._assert_high('Sale is live', 'Sale is live now')
        self._assert_high('Sale Starts', 'Sale starts tomorrow')

    def test_tge(self):
        self._assert_high('TGE Announced', 'Token Generation Event scheduled')
        self._assert_high('Token Generation Event', 'We announce our token generation event')


if __name__ == '__main__':
    unittest.main(verbosity=2)
