2025-08-26 18:39:11,986 - INFO - 🔄 重試機制已啟用: 最大重試3次
2025-08-26 18:39:11,986 - INFO - 📦 ETag條件抓取已啟用
2025-08-26 18:39:11,986 - INFO - 🔍 內容去重機制已啟用
2025-08-26 18:39:11,986 - INFO - 🚀 RSS 監控系統啟動
2025-08-26 18:39:11,989 - INFO - 🎯 開始處理 611 個 RSS 源
2025-08-26 18:39:11,989 - INFO - 📡 處理源: 0x Blog - Medium
2025-08-26 18:39:12,066 - ERROR - 條件請求失敗: https://blog.0xproject.com/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:12,067 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:12,068 - INFO - 等待 1.12 秒後重試...
2025-08-26 18:39:13,194 - ERROR - 條件請求失敗: https://blog.0xproject.com/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:13,198 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:13,199 - INFO - 等待 1.69 秒後重試...
2025-08-26 18:39:14,899 - ERROR - 條件請求失敗: https://blog.0xproject.com/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:14,904 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:14,904 - INFO - 等待 3.70 秒後重試...
2025-08-26 18:39:18,616 - ERROR - 條件請求失敗: https://blog.0xproject.com/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:18,619 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:18,619 - ERROR - ETag抓取最終失敗: https://blog.0xproject.com/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:18,619 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.0xproject.com/feed
2025-08-26 18:39:18,649 - WARNING - RSS解析遇到網絡錯誤: https://blog.0xproject.com/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:18,649 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:18,649 - INFO - 等待 1.23 秒後重試...
2025-08-26 18:39:19,911 - WARNING - RSS解析遇到網絡錯誤: https://blog.0xproject.com/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:19,911 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:19,911 - INFO - 等待 2.24 秒後重試...
2025-08-26 18:39:22,188 - WARNING - RSS解析遇到網絡錯誤: https://blog.0xproject.com/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:22,189 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:22,189 - INFO - 等待 3.27 秒後重試...
2025-08-26 18:39:25,500 - WARNING - RSS解析遇到網絡錯誤: https://blog.0xproject.com/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:25,501 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:25,501 - ERROR - RSS抓取最終失敗: https://blog.0xproject.com/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:39:25,501 - WARNING - 源無效或無法訪問: https://blog.0xproject.com/feed
2025-08-26 18:39:26,508 - INFO - 📡 處理源: 1inch exchange on Medium
2025-08-26 18:39:27,121 - WARNING - HTTP錯誤 404: https://medium.com/feed/@1inch-exchange
2025-08-26 18:39:27,122 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:39:27,122 - ERROR - ETag抓取最終失敗: https://medium.com/feed/@1inch-exchange - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:39:27,122 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/@1inch-exchange
2025-08-26 18:39:27,652 - WARNING - RSS解析警告: https://medium.com/feed/@1inch-exchange - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:39:28,659 - INFO - 📡 處理源: 2key - Medium
2025-08-26 18:39:30,240 - INFO - 📡 處理源: Aave
2025-08-26 18:39:30,694 - WARNING - HTTP錯誤 429: https://aave.mirror.xyz/feed/atom
2025-08-26 18:39:30,695 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:39:30,695 - ERROR - ETag抓取最終失敗: https://aave.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:39:30,695 - WARNING - ETag抓取失敗，回退到傳統方式: https://aave.mirror.xyz/feed/atom
2025-08-26 18:39:31,079 - WARNING - RSS解析警告: https://aave.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 18:39:32,085 - INFO - 📡 處理源: Aave Blog - Medium
2025-08-26 18:39:33,617 - INFO - 📡 處理源: ACINQ on Medium
2025-08-26 18:39:35,143 - INFO - 📡 處理源: Alchemist on Medium
2025-08-26 18:39:37,222 - INFO - 📡 處理源: Alchemix Finance on Medium
2025-08-26 18:39:38,796 - INFO - 📡 處理源: Algorand - Medium
2025-08-26 18:39:40,414 - INFO - 📡 處理源: Alkemi Network - Medium
2025-08-26 18:39:41,928 - INFO - 📡 處理源: Alliance DAO - Medium
2025-08-26 18:39:43,548 - INFO - 📡 處理源: Alpha Finance Lab
2025-08-26 18:39:44,726 - ERROR - 條件請求失敗: https://blog.alphafinance.io/rss/ - <urlopen error [SSL: TLSV1_UNRECOGNIZED_NAME] tlsv1 unrecognized name (_ssl.c:1028)>
2025-08-26 18:39:44,730 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [SSL: TLSV1_UNRECOGNIZED_NAME] tlsv1 unrecognized name (_ssl.c:1028)>
2025-08-26 18:39:44,730 - INFO - 等待 0.77 秒後重試...
2025-08-26 18:39:46,192 - ERROR - 條件請求失敗: https://blog.alphafinance.io/rss/ - <urlopen error [SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1028)>
2025-08-26 18:39:46,196 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1028)>
2025-08-26 18:39:46,196 - INFO - 等待 2.22 秒後重試...
2025-08-26 18:39:49,128 - ERROR - 條件請求失敗: https://blog.alphafinance.io/rss/ - <urlopen error [SSL: TLSV1_UNRECOGNIZED_NAME] tlsv1 unrecognized name (_ssl.c:1028)>
2025-08-26 18:39:49,132 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [SSL: TLSV1_UNRECOGNIZED_NAME] tlsv1 unrecognized name (_ssl.c:1028)>
2025-08-26 18:39:49,133 - INFO - 等待 3.09 秒後重試...
2025-08-26 18:39:52,915 - ERROR - 條件請求失敗: https://blog.alphafinance.io/rss/ - <urlopen error [SSL: TLSV1_UNRECOGNIZED_NAME] tlsv1 unrecognized name (_ssl.c:1028)>
2025-08-26 18:39:52,918 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [SSL: TLSV1_UNRECOGNIZED_NAME] tlsv1 unrecognized name (_ssl.c:1028)>
2025-08-26 18:39:52,918 - ERROR - ETag抓取最終失敗: https://blog.alphafinance.io/rss/ - <urlopen error [SSL: TLSV1_UNRECOGNIZED_NAME] tlsv1 unrecognized name (_ssl.c:1028)>
2025-08-26 18:39:52,919 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.alphafinance.io/rss/
2025-08-26 18:39:53,650 - WARNING - RSS解析遇到網絡錯誤: https://blog.alphafinance.io/rss/ - <urlopen error [SSL: TLSV1_UNRECOGNIZED_NAME] tlsv1 unrecognized name (_ssl.c:1028)>
2025-08-26 18:39:53,651 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [SSL: TLSV1_UNRECOGNIZED_NAME] tlsv1 unrecognized name (_ssl.c:1028)>
2025-08-26 18:39:53,651 - INFO - 等待 1.15 秒後重試...
2025-08-26 18:39:55,578 - WARNING - RSS解析遇到網絡錯誤: https://blog.alphafinance.io/rss/ - <urlopen error [SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1028)>
2025-08-26 18:39:55,580 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1028)>
2025-08-26 18:39:55,580 - INFO - 等待 2.21 秒後重試...
2025-08-26 18:39:58,536 - WARNING - RSS解析遇到網絡錯誤: https://blog.alphafinance.io/rss/ - <urlopen error [SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1028)>
2025-08-26 18:39:58,537 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1028)>
2025-08-26 18:39:58,537 - INFO - 等待 4.23 秒後重試...
2025-08-26 18:40:03,566 - WARNING - RSS解析遇到網絡錯誤: https://blog.alphafinance.io/rss/ - <urlopen error [SSL: TLSV1_UNRECOGNIZED_NAME] tlsv1 unrecognized name (_ssl.c:1028)>
2025-08-26 18:40:03,567 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [SSL: TLSV1_UNRECOGNIZED_NAME] tlsv1 unrecognized name (_ssl.c:1028)>
2025-08-26 18:40:03,567 - ERROR - RSS抓取最終失敗: https://blog.alphafinance.io/rss/ - <urlopen error [SSL: TLSV1_UNRECOGNIZED_NAME] tlsv1 unrecognized name (_ssl.c:1028)>
2025-08-26 18:40:03,570 - WARNING - 源無效或無法訪問: https://blog.alphafinance.io/rss/
2025-08-26 18:40:04,573 - INFO - 📡 處理源: AltLayer
2025-08-26 18:40:06,198 - INFO - 📡 處理源: Anchorage Digital - Medium
2025-08-26 18:40:07,752 - INFO - 📡 處理源: Angle Protocol - Medium
2025-08-26 18:40:12,754 - INFO - 📡 處理源: Anoma - Medium
2025-08-26 18:40:14,407 - INFO - 📡 處理源: Apifiny - Medium
2025-08-26 18:40:15,901 - INFO - 📡 處理源: Aptos
2025-08-26 18:40:17,546 - INFO - 📡 處理源: APWine Finance on Medium
2025-08-26 18:40:19,094 - INFO - 📡 處理源: Arcana Network on Medium
2025-08-26 18:40:20,676 - INFO - 📡 處理源: Archer Team on Medium
2025-08-26 18:40:22,230 - INFO - 📡 處理源: ArDrive
2025-08-26 18:40:23,151 - WARNING - HTTP錯誤 404: https://ardrive.io/feed/
2025-08-26 18:40:23,152 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:40:23,152 - ERROR - ETag抓取最終失敗: https://ardrive.io/feed/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:40:23,152 - WARNING - ETag抓取失敗，回退到傳統方式: https://ardrive.io/feed/
2025-08-26 18:40:23,829 - WARNING - RSS解析警告: https://ardrive.io/feed/ - <unknown>:2:0: syntax error
2025-08-26 18:40:24,833 - INFO - 📡 處理源: Argent - Medium
2025-08-26 18:40:26,357 - INFO - 📡 處理源: Arianee - Medium
2025-08-26 18:40:27,909 - INFO - 📡 處理源: Arweave Project on Medium
2025-08-26 18:40:29,535 - INFO - 📡 處理源: Askasha.org Blog RSS Feed
2025-08-26 18:40:29,924 - WARNING - HTTP錯誤 404: https://akasha.org/rss.xml
2025-08-26 18:40:29,925 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:40:29,925 - ERROR - ETag抓取最終失敗: https://akasha.org/rss.xml - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:40:29,925 - WARNING - ETag抓取失敗，回退到傳統方式: https://akasha.org/rss.xml
2025-08-26 18:40:30,222 - WARNING - RSS解析警告: https://akasha.org/rss.xml - <unknown>:154:766: not well-formed (invalid token)
2025-08-26 18:40:31,228 - INFO - 📡 處理源: Atvanguard on Medium
2025-08-26 18:40:33,002 - INFO - 📡 處理源: Augur Weekly
2025-08-26 18:40:35,255 - INFO - 📡 處理源: Authereum - Medium
2025-08-26 18:40:36,774 - INFO - 📡 處理源: Automata Network on Medium
2025-08-26 18:40:38,319 - INFO - 📡 處理源: Ava Labs on Medium
2025-08-26 18:40:39,718 - INFO - 📡 處理源: Avalanche on Medium
2025-08-26 18:40:41,695 - INFO - 📡 處理源: Aztec Network - Medium
2025-08-26 18:40:43,219 - INFO - 📡 處理源: Babylon.finance - Medium
2025-08-26 18:40:44,829 - INFO - 📡 處理源: Badger DAO 🦡 on Medium
2025-08-26 18:40:46,334 - INFO - 📡 處理源: Bakkt Blog - Medium
2025-08-26 18:40:48,062 - INFO - 📡 處理源: Balancer Protocol - Medium
2025-08-26 18:40:49,620 - INFO - 📡 處理源: Bancor - Medium
2025-08-26 18:40:52,722 - INFO - 📡 處理源: BanklessDAO - Medium
2025-08-26 18:40:54,380 - INFO - 📡 處理源: BarnBridge - Medium
2025-08-26 18:40:55,968 - INFO - 📡 處理源: BEAM Privacy - Medium
2025-08-26 18:40:57,702 - INFO - 📡 處理源: BENQI on Medium
2025-08-26 18:40:59,208 - INFO - 📡 處理源: Bisq
2025-08-26 18:41:00,101 - INFO - 📦 RSS源未修改 (304): https://bisq.network/blog/feed.atom
2025-08-26 18:41:00,105 - INFO - 💾 RSS源 43: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:41:01,111 - INFO - 📡 處理源: Bitcoin Core releases
2025-08-26 18:41:01,746 - INFO - 📦 RSS源未修改 (304): https://bitcoin.org/en/rss/releases.rss
2025-08-26 18:41:01,750 - INFO - 💾 RSS源 44: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:41:02,754 - INFO - 📡 處理源: Bitfinex blog
2025-08-26 18:41:05,461 - INFO - 🎯 發現潛在項目 [high]: Native - Bitfinex to List MNT, Native Token of Mantle...
2025-08-26 18:41:05,464 - INFO - ✅ Bitfinex blog: 新增 1 篇文章
2025-08-26 18:41:06,469 - INFO - 📡 處理源: BitGo Blog - Medium
2025-08-26 18:41:09,908 - INFO - 📡 處理源: BitMEX Blog
2025-08-26 18:41:11,458 - INFO - 📦 RSS源未修改 (304): https://blog.bitmex.com/feed/
2025-08-26 18:41:11,463 - INFO - 💾 RSS源 47: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:41:12,470 - INFO - 📡 處理源: BitMEX Blog (Chinese)
2025-08-26 18:41:12,995 - INFO - 📦 RSS源未修改 (304): https://blog.bitmex.com/feed/?lang=zh_CN
2025-08-26 18:41:13,000 - INFO - 💾 RSS源 48: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:41:14,007 - INFO - 📡 處理源: Bitquery
2025-08-26 18:41:22,989 - INFO - 📡 處理源: Bitwise Asset Management - Medium
2025-08-26 18:41:23,541 - INFO - 📊 進度: 50/611 (8.2%) - 新文章: 1
2025-08-26 18:41:23,541 - INFO - 🔍 去重效果: 檢查 392 篇，跳過重複 391 篇，去重率 99.7%
2025-08-26 18:41:24,546 - INFO - 📡 處理源: Blockchain.com
2025-08-26 18:41:26,030 - INFO - 📡 處理源: Blockfolio on Medium
2025-08-26 18:41:27,777 - INFO - 📡 處理源: BlockNative
2025-08-26 18:41:30,415 - INFO - 📡 處理源: BlockRocket - Medium
2025-08-26 18:41:32,367 - INFO - 📡 處理源: BlocksetHQ - Medium
2025-08-26 18:41:33,846 - INFO - 📡 處理源: Blockstream
2025-08-26 18:41:36,534 - INFO - 📡 處理源: Blockstream on Medium
2025-08-26 18:41:38,153 - INFO - 📡 處理源: BlockWallet on Medium
2025-08-26 18:41:39,624 - INFO - 📡 處理源: Blockware Research & Publications - Blockware Solutions
2025-08-26 18:41:41,462 - WARNING - HTTP錯誤 404: https://www.blockwaresolutions.com/research-and-publications?format=rss
2025-08-26 18:41:41,463 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:41:41,463 - ERROR - ETag抓取最終失敗: https://www.blockwaresolutions.com/research-and-publications?format=rss - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:41:41,463 - WARNING - ETag抓取失敗，回退到傳統方式: https://www.blockwaresolutions.com/research-and-publications?format=rss
2025-08-26 18:41:43,349 - WARNING - RSS解析警告: https://www.blockwaresolutions.com/research-and-publications?format=rss - <unknown>:24:0: undefined entity
2025-08-26 18:41:44,355 - INFO - 📡 處理源: Blog - Trust Machines
2025-08-26 18:41:47,923 - INFO - 📡 處理源: Blog on Berty Technologies
2025-08-26 18:41:48,577 - INFO - 📦 RSS源未修改 (304): https://berty.tech/blog/index.xml
2025-08-26 18:41:48,582 - INFO - 💾 RSS源 61: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:41:49,588 - INFO - 📡 處理源: bloXroute Team on Medium
2025-08-26 18:41:51,091 - INFO - 📡 處理源: Bluesky
2025-08-26 18:41:52,520 - INFO - 📦 RSS源未修改 (304): https://blueskyweb.xyz/rss.xml
2025-08-26 18:41:52,524 - INFO - 💾 RSS源 63: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:41:53,531 - INFO - 📡 處理源: bluewallet - Medium
2025-08-26 18:41:55,242 - INFO - 📡 處理源: Boba
2025-08-26 18:41:56,517 - INFO - 📦 RSS源未修改 (304): https://boba.network/feed/
2025-08-26 18:41:56,521 - INFO - 💾 RSS源 65: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:41:57,528 - INFO - 📡 處理源: Borderless Capital on Medium
2025-08-26 18:41:59,125 - INFO - 📡 處理源: Bounce.finance on Medium
2025-08-26 18:42:00,869 - INFO - 📡 處理源: Brave Browser
2025-08-26 18:42:01,213 - WARNING - HTTP錯誤 404: https://brave.com/blog/feed
2025-08-26 18:42:01,214 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:42:01,214 - ERROR - ETag抓取最終失敗: https://brave.com/blog/feed - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:42:01,214 - WARNING - ETag抓取失敗，回退到傳統方式: https://brave.com/blog/feed
2025-08-26 18:42:01,570 - WARNING - RSS解析警告: https://brave.com/blog/feed - <unknown>:14:92: not well-formed (invalid token)
2025-08-26 18:42:02,575 - INFO - 📡 處理源: Breez Technology - Medium
2025-08-26 18:42:04,388 - INFO - 📡 處理源: Caitlin Long
2025-08-26 18:42:05,733 - INFO - 📦 RSS源未修改 (304): https://caitlin-long.com/feed/
2025-08-26 18:42:05,737 - INFO - 💾 RSS源 70: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:42:06,744 - INFO - 📡 處理源: Cartesi - Medium
2025-08-26 18:42:08,202 - INFO - 📡 處理源: Casa Blog
2025-08-26 18:42:10,037 - INFO - 📦 RSS源未修改 (304): https://blog.keys.casa/rss/
2025-08-26 18:42:10,041 - INFO - 💾 RSS源 72: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:42:11,048 - INFO - 📡 處理源: Celer Network
2025-08-26 18:42:11,627 - INFO - 📦 RSS源未修改 (304): https://blog.celer.network/feed/
2025-08-26 18:42:11,632 - INFO - 💾 RSS源 73: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:42:12,639 - INFO - 📡 處理源: Celestia Blog
2025-08-26 18:42:15,199 - INFO - 📡 處理源: Centre blog - Medium
2025-08-26 18:42:15,869 - WARNING - HTTP錯誤 404: https://medium.com/feed/centre-blog
2025-08-26 18:42:15,870 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:42:15,870 - ERROR - ETag抓取最終失敗: https://medium.com/feed/centre-blog - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:42:15,870 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/centre-blog
2025-08-26 18:42:16,304 - WARNING - RSS解析警告: https://medium.com/feed/centre-blog - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:42:17,310 - INFO - 📡 處理源: Centrifuge - Medium
2025-08-26 18:42:18,893 - INFO - 📡 處理源: ChainFeeds
2025-08-26 18:42:19,376 - WARNING - HTTP錯誤 429: http://mirror.xyz/chainfeeds.eth/feed/atom
2025-08-26 18:42:19,376 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:42:19,377 - ERROR - ETag抓取最終失敗: http://mirror.xyz/chainfeeds.eth/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:42:19,377 - WARNING - ETag抓取失敗，回退到傳統方式: http://mirror.xyz/chainfeeds.eth/feed/atom
2025-08-26 18:42:19,789 - WARNING - RSS解析警告: http://mirror.xyz/chainfeeds.eth/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 18:42:20,796 - INFO - 📡 處理源: Chainlink
2025-08-26 18:42:22,630 - INFO - 📦 RSS源未修改 (304): https://blog.chain.link/rss/
2025-08-26 18:42:22,634 - INFO - 💾 RSS源 78: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:42:23,641 - INFO - 📡 處理源: ChainSafe - Medium
2025-08-26 18:42:25,228 - INFO - 📡 處理源: ChainSecurity - Medium
2025-08-26 18:42:26,837 - INFO - 📡 處理源: Charm - Medium
2025-08-26 18:42:28,420 - INFO - 📡 處理源: Chia Network
2025-08-26 18:42:29,899 - WARNING - HTTP錯誤 404: https://chia.net/feed.xml
2025-08-26 18:42:29,899 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:42:29,900 - ERROR - ETag抓取最終失敗: https://chia.net/feed.xml - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:42:29,900 - WARNING - ETag抓取失敗，回退到傳統方式: https://chia.net/feed.xml
2025-08-26 18:42:31,027 - WARNING - RSS解析警告: https://chia.net/feed.xml - <unknown>:2:0: syntax error
2025-08-26 18:42:32,035 - INFO - 📡 處理源: Circle Blog
2025-08-26 18:42:33,072 - WARNING - HTTP錯誤 404: https://www.circle.com/blog/rss.xml
2025-08-26 18:42:33,072 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:42:33,073 - ERROR - ETag抓取最終失敗: https://www.circle.com/blog/rss.xml - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:42:33,073 - WARNING - ETag抓取失敗，回退到傳統方式: https://www.circle.com/blog/rss.xml
2025-08-26 18:42:34,385 - WARNING - RSS解析警告: https://www.circle.com/blog/rss.xml - <unknown>:2:858: not well-formed (invalid token)
2025-08-26 18:42:35,391 - INFO - 📡 處理源: CityDAO
2025-08-26 18:42:36,015 - WARNING - HTTP錯誤 429: http://city.mirror.xyz/feed/atom
2025-08-26 18:42:36,016 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:42:36,016 - ERROR - ETag抓取最終失敗: http://city.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:42:36,016 - WARNING - ETag抓取失敗，回退到傳統方式: http://city.mirror.xyz/feed/atom
2025-08-26 18:42:36,547 - WARNING - RSS解析警告: http://city.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 18:42:37,553 - INFO - 📡 處理源: Clipper
2025-08-26 18:42:38,678 - INFO - 📦 RSS源未修改 (304): https://blog.clipper.exchange/rss
2025-08-26 18:42:38,682 - INFO - 💾 RSS源 85: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:42:39,688 - INFO - 📡 處理源: clr.fund
2025-08-26 18:42:42,737 - INFO - 📡 處理源: CMT Digital Limited on Medium
2025-08-26 18:42:45,269 - INFO - 📡 處理源: Coin Center
2025-08-26 18:42:47,711 - INFO - 📦 RSS源未修改 (304): https://www.coincenter.org/feed
2025-08-26 18:42:47,716 - INFO - 💾 RSS源 88: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:42:48,722 - INFO - 📡 處理源: Colony Blog
2025-08-26 18:42:51,151 - INFO - 📡 處理源: Compound - Medium
2025-08-26 18:42:53,096 - INFO - 📡 處理源: Concourse Open
2025-08-26 18:42:54,388 - WARNING - HTTP錯誤 502: https://concourseopen.com/blog/feed
2025-08-26 18:42:54,389 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: HTTP Error 502: Bad Gateway
2025-08-26 18:42:54,389 - INFO - 等待 0.80 秒後重試...
2025-08-26 18:42:55,770 - WARNING - HTTP錯誤 502: https://concourseopen.com/blog/feed
2025-08-26 18:42:55,771 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: HTTP Error 502: Bad Gateway
2025-08-26 18:42:55,771 - INFO - 等待 1.63 秒後重試...
2025-08-26 18:42:57,997 - WARNING - HTTP錯誤 502: https://concourseopen.com/blog/feed
2025-08-26 18:42:57,999 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: HTTP Error 502: Bad Gateway
2025-08-26 18:42:57,999 - INFO - 等待 3.07 秒後重試...
2025-08-26 18:43:01,705 - WARNING - HTTP錯誤 502: https://concourseopen.com/blog/feed
2025-08-26 18:43:01,706 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: HTTP Error 502: Bad Gateway
2025-08-26 18:43:01,707 - ERROR - ETag抓取最終失敗: https://concourseopen.com/blog/feed - HTTP Error 502: Bad Gateway
2025-08-26 18:43:01,707 - WARNING - ETag抓取失敗，回退到傳統方式: https://concourseopen.com/blog/feed
2025-08-26 18:43:02,658 - WARNING - RSS解析警告: https://concourseopen.com/blog/feed - <unknown>:26:113: not well-formed (invalid token)
2025-08-26 18:43:03,665 - INFO - 📡 處理源: Connext - Medium
2025-08-26 18:43:05,337 - INFO - 📡 處理源: ConsenSys
2025-08-26 18:43:07,225 - INFO - 📡 處理源: ConsenSys Media - Medium
2025-08-26 18:43:08,069 - INFO - 📦 RSS源未修改 (304): https://media.consensys.net/feed
2025-08-26 18:43:08,073 - INFO - 💾 RSS源 94: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:43:09,078 - INFO - 📡 處理源: Convergence Finance on Medium
2025-08-26 18:43:11,028 - INFO - 📡 處理源: Crypto.com | Official Blog
2025-08-26 18:43:16,242 - INFO - 📡 處理源: Curve Finance
2025-08-26 18:43:16,730 - ERROR - 條件請求失敗: https://blog.curve.fi/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:16,734 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:16,734 - INFO - 等待 0.98 秒後重試...
2025-08-26 18:43:17,855 - ERROR - 條件請求失敗: https://blog.curve.fi/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:17,860 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:17,860 - INFO - 等待 2.26 秒後重試...
2025-08-26 18:43:20,269 - ERROR - 條件請求失敗: https://blog.curve.fi/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:20,273 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:20,273 - INFO - 等待 4.38 秒後重試...
2025-08-26 18:43:24,845 - ERROR - 條件請求失敗: https://blog.curve.fi/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:24,849 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:24,850 - ERROR - ETag抓取最終失敗: https://blog.curve.fi/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:24,850 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.curve.fi/feed
2025-08-26 18:43:24,992 - WARNING - RSS解析遇到網絡錯誤: https://blog.curve.fi/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:24,993 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:24,993 - INFO - 等待 0.90 秒後重試...
2025-08-26 18:43:26,056 - WARNING - RSS解析遇到網絡錯誤: https://blog.curve.fi/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:26,057 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:26,057 - INFO - 等待 1.65 秒後重試...
2025-08-26 18:43:27,895 - WARNING - RSS解析遇到網絡錯誤: https://blog.curve.fi/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:27,896 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:27,896 - INFO - 等待 3.48 秒後重試...
2025-08-26 18:43:31,546 - WARNING - RSS解析遇到網絡錯誤: https://blog.curve.fi/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:31,546 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:31,546 - ERROR - RSS抓取最終失敗: https://blog.curve.fi/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:43:31,548 - WARNING - 源無效或無法訪問: https://blog.curve.fi/feed
2025-08-26 18:43:32,555 - INFO - 📡 處理源: DAOfi - Medium
2025-08-26 18:43:34,156 - INFO - 📡 處理源: Dapper Labs on Medium
2025-08-26 18:43:35,719 - INFO - 📡 處理源: Decentraland
2025-08-26 18:43:36,763 - WARNING - HTTP錯誤 404: https://decentraland.org/blog/feed.xml
2025-08-26 18:43:36,764 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:43:36,764 - ERROR - ETag抓取最終失敗: https://decentraland.org/blog/feed.xml - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:43:36,764 - WARNING - ETag抓取失敗，回退到傳統方式: https://decentraland.org/blog/feed.xml
2025-08-26 18:43:37,136 - WARNING - RSS解析警告: https://decentraland.org/blog/feed.xml - <unknown>:2:1185: not well-formed (invalid token)
2025-08-26 18:43:37,137 - INFO - 📊 進度: 100/611 (16.4%) - 新文章: 1
2025-08-26 18:43:37,139 - INFO - 📦 ETag效果: 節省 14 次請求，0.7MB 帶寬
2025-08-26 18:43:37,140 - INFO - 🔍 去重效果: 檢查 654 篇，跳過重複 653 篇，去重率 99.8%
2025-08-26 18:43:38,145 - INFO - 📡 處理源: Defi Lab on Medium
2025-08-26 18:43:40,083 - INFO - 📡 處理源: DeFi Saver - Medium
2025-08-26 18:43:42,364 - INFO - 📡 處理源: DeGate Team on Medium
2025-08-26 18:43:43,996 - INFO - 📡 處理源: DEGO on Medium
2025-08-26 18:43:45,605 - INFO - 📡 處理源: Delphinus Lab
2025-08-26 18:43:46,040 - INFO - 📦 RSS源未修改 (304): https://delphinuslab.com/feed/
2025-08-26 18:43:46,044 - INFO - 💾 RSS源 105: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:43:47,050 - INFO - 📡 處理源: Deribit Insights
2025-08-26 18:43:48,970 - INFO - 📦 RSS源未修改 (304): https://blog.deribit.com/feed/
2025-08-26 18:43:48,974 - INFO - 💾 RSS源 106: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:43:49,980 - INFO - 📡 處理源: DerivaDEX - Medium
2025-08-26 18:43:51,560 - INFO - 📡 處理源: DFINITY on Medium
2025-08-26 18:43:53,101 - INFO - 📡 處理源: dForce - Medium
2025-08-26 18:43:54,605 - INFO - 📡 處理源: dHEDGE on Medium
2025-08-26 18:43:56,103 - INFO - 📡 處理源: DIA Insights - Medium
2025-08-26 18:43:57,688 - INFO - 📡 處理源: DMM DAO - Medium
2025-08-26 18:43:58,180 - WARNING - HTTP錯誤 404: https://medium.com/feed/dmm-dao
2025-08-26 18:43:58,180 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:43:58,181 - ERROR - ETag抓取最終失敗: https://medium.com/feed/dmm-dao - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:43:58,181 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/dmm-dao
2025-08-26 18:43:58,694 - WARNING - RSS解析警告: https://medium.com/feed/dmm-dao - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:43:59,701 - INFO - 📡 處理源: DuckDAO - Medium
2025-08-26 18:44:01,315 - INFO - 📡 處理源: dYdX - The Integral
2025-08-26 18:44:01,755 - INFO - 📦 RSS源未修改 (304): https://integral.dydx.exchange/rss/
2025-08-26 18:44:01,759 - INFO - 💾 RSS源 114: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:44:02,767 - INFO - 📡 處理源: Edgeware
2025-08-26 18:44:03,586 - WARNING - HTTP錯誤 404: https://blog.edgewa.re/rss/
2025-08-26 18:44:03,586 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:44:03,587 - ERROR - ETag抓取最終失敗: https://blog.edgewa.re/rss/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:44:03,587 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.edgewa.re/rss/
2025-08-26 18:44:04,362 - WARNING - RSS解析警告: https://blog.edgewa.re/rss/ - <unknown>:2:0: syntax error
2025-08-26 18:44:05,369 - INFO - 📡 處理源: EGL on Medium
2025-08-26 18:44:06,934 - INFO - 📡 處理源: Electric Coin Company
2025-08-26 18:44:09,124 - INFO - 📡 處理源: Electron Labs - Medium
2025-08-26 18:44:10,802 - INFO - 📡 處理源: Element Finance - Medium
2025-08-26 18:44:12,489 - INFO - 📡 處理源: Enigma - Medium
2025-08-26 18:44:12,570 - ERROR - 條件請求失敗: http://blog.enigma.co/rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:12,572 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:12,572 - INFO - 等待 1.13 秒後重試...
2025-08-26 18:44:13,710 - ERROR - 條件請求失敗: http://blog.enigma.co/rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:13,715 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:13,715 - INFO - 等待 2.30 秒後重試...
2025-08-26 18:44:16,023 - ERROR - 條件請求失敗: http://blog.enigma.co/rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:16,028 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:16,028 - INFO - 等待 4.47 秒後重試...
2025-08-26 18:44:20,504 - ERROR - 條件請求失敗: http://blog.enigma.co/rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:20,509 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:20,509 - ERROR - ETag抓取最終失敗: http://blog.enigma.co/rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:20,509 - WARNING - ETag抓取失敗，回退到傳統方式: http://blog.enigma.co/rss
2025-08-26 18:44:20,536 - WARNING - RSS解析遇到網絡錯誤: http://blog.enigma.co/rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:20,536 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:20,536 - INFO - 等待 1.21 秒後重試...
2025-08-26 18:44:21,780 - WARNING - RSS解析遇到網絡錯誤: http://blog.enigma.co/rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:21,780 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:21,780 - INFO - 等待 1.72 秒後重試...
2025-08-26 18:44:23,535 - WARNING - RSS解析遇到網絡錯誤: http://blog.enigma.co/rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:23,535 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:23,535 - INFO - 等待 4.21 秒後重試...
2025-08-26 18:44:27,778 - WARNING - RSS解析遇到網絡錯誤: http://blog.enigma.co/rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:27,778 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:27,778 - ERROR - RSS抓取最終失敗: http://blog.enigma.co/rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:27,780 - WARNING - 源無效或無法訪問: http://blog.enigma.co/rss
2025-08-26 18:44:28,786 - INFO - 📡 處理源: ENS
2025-08-26 18:44:29,138 - WARNING - HTTP錯誤 429: https://ens.mirror.xyz/feed/atom
2025-08-26 18:44:29,139 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:44:29,139 - ERROR - ETag抓取最終失敗: https://ens.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:44:29,139 - WARNING - ETag抓取失敗，回退到傳統方式: https://ens.mirror.xyz/feed/atom
2025-08-26 18:44:29,422 - WARNING - RSS解析警告: https://ens.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 18:44:30,428 - INFO - 📡 處理源: EnsoFinance - Medium
2025-08-26 18:44:32,644 - INFO - 📡 處理源: Enterprise Ethereum Alliance
2025-08-26 18:44:33,392 - INFO - 📦 RSS源未修改 (304): https://entethalliance.org/feed/
2025-08-26 18:44:33,398 - INFO - 💾 RSS源 123: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:44:34,405 - INFO - 📡 處理源: Enzyme - Medium
2025-08-26 18:44:35,997 - INFO - 📡 處理源: EOSIO
2025-08-26 18:44:36,612 - INFO - 📦 RSS源未修改 (304): https://eos.io/feed/
2025-08-26 18:44:36,617 - INFO - 💾 RSS源 125: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:44:37,624 - INFO - 📡 處理源: Equilibrium - Medium
2025-08-26 18:44:39,173 - INFO - 📡 處理源: ErisX
2025-08-26 18:44:39,842 - INFO - 📦 RSS源未修改 (304): https://www.erisx.com/feed/
2025-08-26 18:44:39,847 - INFO - 💾 RSS源 127: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:44:40,854 - INFO - 📡 處理源: ErisX Insights on Medium
2025-08-26 18:44:41,480 - WARNING - HTTP錯誤 404: https://medium.com/feed/@erisxinsights
2025-08-26 18:44:41,481 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:44:41,481 - ERROR - ETag抓取最終失敗: https://medium.com/feed/@erisxinsights - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:44:41,481 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/@erisxinsights
2025-08-26 18:44:41,929 - WARNING - RSS解析警告: https://medium.com/feed/@erisxinsights - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:44:42,936 - INFO - 📡 處理源: Esprezzo Blog
2025-08-26 18:44:44,672 - INFO - 📡 處理源: Ethereum Blog
2025-08-26 18:44:45,797 - INFO - 📦 RSS源未修改 (304): https://blog.ethereum.org/feed.xml
2025-08-26 18:44:45,801 - INFO - 💾 RSS源 130: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:44:46,807 - INFO - 📡 處理源: Ethereum Cat Herders - Medium
2025-08-26 18:44:48,601 - INFO - 📡 處理源: Ethereum Swarm - Medium
2025-08-26 18:44:50,159 - INFO - 📡 處理源: Ethereum World Blog
2025-08-26 18:44:50,491 - ERROR - 條件請求失敗: https://blog.ethereum.world/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:50,497 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:50,497 - INFO - 等待 1.04 秒後重試...
2025-08-26 18:44:51,547 - ERROR - 條件請求失敗: https://blog.ethereum.world/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:51,551 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:51,551 - INFO - 等待 2.30 秒後重試...
2025-08-26 18:44:53,858 - ERROR - 條件請求失敗: https://blog.ethereum.world/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:53,863 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:53,863 - INFO - 等待 3.37 秒後重試...
2025-08-26 18:44:57,238 - ERROR - 條件請求失敗: https://blog.ethereum.world/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:57,242 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:57,243 - ERROR - ETag抓取最終失敗: https://blog.ethereum.world/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:57,243 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.ethereum.world/rss/
2025-08-26 18:44:57,273 - WARNING - RSS解析遇到網絡錯誤: https://blog.ethereum.world/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:57,273 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:57,273 - INFO - 等待 1.01 秒後重試...
2025-08-26 18:44:58,327 - WARNING - RSS解析遇到網絡錯誤: https://blog.ethereum.world/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:58,327 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:44:58,327 - INFO - 等待 1.85 秒後重試...
2025-08-26 18:45:00,221 - WARNING - RSS解析遇到網絡錯誤: https://blog.ethereum.world/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:45:00,222 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:45:00,222 - INFO - 等待 3.01 秒後重試...
2025-08-26 18:45:03,274 - WARNING - RSS解析遇到網絡錯誤: https://blog.ethereum.world/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:45:03,274 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:45:03,274 - ERROR - RSS抓取最終失敗: https://blog.ethereum.world/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:45:03,275 - WARNING - 源無效或無法訪問: https://blog.ethereum.world/rss/
2025-08-26 18:45:04,287 - INFO - 📡 處理源: Ethernity Chain on Medium
2025-08-26 18:45:04,840 - WARNING - HTTP錯誤 404: https://medium.com/feed/@ethernitychain
2025-08-26 18:45:04,841 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:45:04,841 - ERROR - ETag抓取最終失敗: https://medium.com/feed/@ethernitychain - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:45:04,841 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/@ethernitychain
2025-08-26 18:45:05,364 - WARNING - RSS解析警告: https://medium.com/feed/@ethernitychain - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:45:06,375 - INFO - 📡 處理源: Etherscan Blog - Medium
2025-08-26 18:45:08,111 - INFO - 📡 處理源: eToro
2025-08-26 18:45:09,936 - INFO - 📡 處理源: Euler Newsletter
2025-08-26 18:45:12,199 - INFO - 📡 處理源: Fei Protocol - Medium
2025-08-26 18:45:13,797 - INFO - 📡 處理源: Filecoin
2025-08-26 18:45:14,302 - WARNING - HTTP錯誤 404: https://filecoin.io/blog/feed/index.xml
2025-08-26 18:45:14,302 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:45:14,302 - ERROR - ETag抓取最終失敗: https://filecoin.io/blog/feed/index.xml - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:45:14,303 - WARNING - ETag抓取失敗，回退到傳統方式: https://filecoin.io/blog/feed/index.xml
2025-08-26 18:45:14,558 - WARNING - RSS解析警告: https://filecoin.io/blog/feed/index.xml - <unknown>:2:0: syntax error
2025-08-26 18:45:15,571 - INFO - 📡 處理源: Findora - Medium
2025-08-26 18:45:17,112 - INFO - 📡 處理源: FIO Blog - Medium
2025-08-26 18:45:18,704 - INFO - 📡 處理源: Firefly - Medium
2025-08-26 18:45:20,256 - INFO - 📡 處理源: Flashbots - Medium
2025-08-26 18:45:21,951 - INFO - 📡 處理源: Fleek Blog
2025-08-26 18:45:25,278 - INFO - 📡 處理源: Flexa - Medium
2025-08-26 18:45:27,312 - INFO - 📡 處理源: Float Protocol on Medium
2025-08-26 18:45:29,178 - INFO - 📡 處理源: Fluidity - Medium
2025-08-26 18:45:31,321 - INFO - 📡 處理源: Force on Medium
2025-08-26 18:45:32,842 - INFO - 📡 處理源: Forta Network
2025-08-26 18:45:34,192 - WARNING - HTTP錯誤 404: https://forta.org/blog/feed
2025-08-26 18:45:34,193 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:45:34,193 - ERROR - ETag抓取最終失敗: https://forta.org/blog/feed - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:45:34,193 - WARNING - ETag抓取失敗，回退到傳統方式: https://forta.org/blog/feed
2025-08-26 18:45:34,982 - WARNING - RSS解析警告: https://forta.org/blog/feed - <unknown>:2:733: not well-formed (invalid token)
2025-08-26 18:45:35,994 - INFO - 📡 處理源: Frame Labs
2025-08-26 18:45:37,494 - INFO - 📦 RSS源未修改 (304): https://blog.frame.sh/rss/
2025-08-26 18:45:37,498 - INFO - 💾 RSS源 150: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:45:37,500 - INFO - 📊 進度: 150/611 (24.5%) - 新文章: 1
2025-08-26 18:45:37,501 - INFO - 🔍 去重效果: 檢查 949 篇，跳過重複 948 篇，去重率 99.9%
2025-08-26 18:45:38,511 - INFO - 📡 處理源: Fuel Labs
2025-08-26 18:45:39,979 - INFO - 📦 RSS源未修改 (304): https://fuel-labs.ghost.io/rss/
2025-08-26 18:45:39,983 - INFO - 💾 RSS源 151: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:45:40,991 - INFO - 📡 處理源: Futureswap - Medium
2025-08-26 18:45:42,496 - INFO - 📡 處理源: Gelato Network on Medium
2025-08-26 18:45:44,381 - INFO - 📡 處理源: Ghost
2025-08-26 18:45:45,776 - INFO - 📦 RSS源未修改 (304): https://ghost.org/changelog/rss/
2025-08-26 18:45:45,780 - INFO - 💾 RSS源 154: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:45:46,793 - INFO - 📡 處理源: Gitcoin's Blog
2025-08-26 18:45:48,257 - WARNING - HTTP錯誤 404: https://gitcoin.co/blog/feed/
2025-08-26 18:45:48,257 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:45:48,257 - ERROR - ETag抓取最終失敗: https://gitcoin.co/blog/feed/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:45:48,258 - WARNING - ETag抓取失敗，回退到傳統方式: https://gitcoin.co/blog/feed/
2025-08-26 18:45:49,386 - WARNING - RSS解析警告: https://gitcoin.co/blog/feed/ - <unknown>:2:885: not well-formed (invalid token)
2025-08-26 18:45:50,399 - INFO - 📡 處理源: GiveCrypto.org - Medium
2025-08-26 18:45:52,404 - INFO - 📡 處理源: Gnosis - Medium
2025-08-26 18:45:54,492 - WARNING - HTTP錯誤 404: https://blog.gnosis.pm/feed
2025-08-26 18:45:54,493 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:45:54,493 - ERROR - ETag抓取最終失敗: https://blog.gnosis.pm/feed - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:45:54,493 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.gnosis.pm/feed
2025-08-26 18:45:55,748 - WARNING - RSS解析警告: https://blog.gnosis.pm/feed - <unknown>:2:0: syntax error
2025-08-26 18:45:56,759 - INFO - 📡 處理源: Gnosis on Medium
2025-08-26 18:45:58,399 - INFO - 📡 處理源: Gnosis Safe
2025-08-26 18:45:58,728 - WARNING - HTTP錯誤 429: https://safe.mirror.xyz/feed/atom
2025-08-26 18:45:58,729 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:45:58,729 - ERROR - ETag抓取最終失敗: https://safe.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:45:58,730 - WARNING - ETag抓取失敗，回退到傳統方式: https://safe.mirror.xyz/feed/atom
2025-08-26 18:45:58,979 - WARNING - RSS解析警告: https://safe.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 18:45:59,990 - INFO - 📡 處理源: Golem
2025-08-26 18:46:07,323 - INFO - 📡 處理源: GoodGhosting on Medium
2025-08-26 18:46:07,809 - WARNING - HTTP錯誤 404: https://medium.com/feed/@goodghosting
2025-08-26 18:46:07,809 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:46:07,810 - ERROR - ETag抓取最終失敗: https://medium.com/feed/@goodghosting - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:46:07,810 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/@goodghosting
2025-08-26 18:46:08,439 - WARNING - RSS解析警告: https://medium.com/feed/@goodghosting - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:46:09,450 - INFO - 📡 處理源: GPU Report on Medium
2025-08-26 18:46:11,000 - INFO - 📡 處理源: Grayscale Investments
2025-08-26 18:46:13,721 - INFO - 📡 處理源: GridPlus - Medium
2025-08-26 18:46:14,704 - WARNING - HTTP錯誤 404: https://blog.gridplus.io/feed
2025-08-26 18:46:14,705 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:46:14,705 - ERROR - ETag抓取最終失敗: https://blog.gridplus.io/feed - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:46:14,705 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.gridplus.io/feed
2025-08-26 18:46:15,341 - WARNING - RSS解析警告: https://blog.gridplus.io/feed - <unknown>:2:0: syntax error
2025-08-26 18:46:16,347 - INFO - 📡 處理源: Gro on Medium
2025-08-26 18:46:17,834 - INFO - 📡 處理源: gyroscope-protocol - Medium
2025-08-26 18:46:19,434 - INFO - 📡 處理源: Hang
2025-08-26 18:46:19,643 - WARNING - HTTP錯誤 429: https://mirror.xyz/0x86D4b75B33989e04cfaA630d243642a7784e06ED/feed/atom
2025-08-26 18:46:19,643 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:46:19,643 - ERROR - ETag抓取最終失敗: https://mirror.xyz/0x86D4b75B33989e04cfaA630d243642a7784e06ED/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:46:19,644 - WARNING - ETag抓取失敗，回退到傳統方式: https://mirror.xyz/0x86D4b75B33989e04cfaA630d243642a7784e06ED/feed/atom
2025-08-26 18:46:19,942 - WARNING - RSS解析警告: https://mirror.xyz/0x86D4b75B33989e04cfaA630d243642a7784e06ED/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 18:46:20,949 - INFO - 📡 處理源: Helium Foundation on Medium
2025-08-26 18:46:21,633 - WARNING - HTTP錯誤 404: https://medium.com/feed/@dewialliance
2025-08-26 18:46:21,633 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:46:21,634 - ERROR - ETag抓取最終失敗: https://medium.com/feed/@dewialliance - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:46:21,634 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/@dewialliance
2025-08-26 18:46:22,116 - WARNING - RSS解析警告: https://medium.com/feed/@dewialliance - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:46:23,123 - INFO - 📡 處理源: Hermez | Blog
2025-08-26 18:46:24,384 - INFO - 📦 RSS源未修改 (304): https://blog.hermez.io/feed
2025-08-26 18:46:24,389 - INFO - 💾 RSS源 169: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:46:25,397 - INFO - 📡 處理源: Hop
2025-08-26 18:46:25,827 - WARNING - HTTP錯誤 429: https://hop.mirror.xyz/feed/atom
2025-08-26 18:46:25,828 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:46:25,828 - ERROR - ETag抓取最終失敗: https://hop.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:46:25,828 - WARNING - ETag抓取失敗，回退到傳統方式: https://hop.mirror.xyz/feed/atom
2025-08-26 18:46:26,179 - WARNING - RSS解析警告: https://hop.mirror.xyz/feed/atom - <unknown>:2:0: syntax error
2025-08-26 18:46:27,184 - INFO - 📡 處理源: HOPR - Medium
2025-08-26 18:46:28,768 - INFO - 📡 處理源: Horizon Games - Medium
2025-08-26 18:46:30,304 - INFO - 📡 處理源: Hyperledger
2025-08-26 18:46:33,299 - WARNING - HTTP錯誤 404: https://www.hyperledger.org/feed
2025-08-26 18:46:33,299 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:46:33,299 - ERROR - ETag抓取最終失敗: https://www.hyperledger.org/feed - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:46:33,300 - WARNING - ETag抓取失敗，回退到傳統方式: https://www.hyperledger.org/feed
2025-08-26 18:46:34,627 - WARNING - RSS解析警告: https://www.hyperledger.org/feed - <unknown>:2:0: syntax error
2025-08-26 18:46:35,633 - INFO - 📡 處理源: IDEX Blog
2025-08-26 18:46:37,787 - INFO - 📡 處理源: Idle on Medium
2025-08-26 18:46:39,293 - INFO - 📡 處理源: Illuvium on Medium
2025-08-26 18:46:39,772 - WARNING - HTTP錯誤 404: https://medium.com/feed/@illuvium
2025-08-26 18:46:39,772 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:46:39,773 - ERROR - ETag抓取最終失敗: https://medium.com/feed/@illuvium - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:46:39,773 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/@illuvium
2025-08-26 18:46:40,251 - WARNING - RSS解析警告: https://medium.com/feed/@illuvium - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:46:41,258 - INFO - 📡 處理源: InstaDApp - Medium
2025-08-26 18:46:43,540 - INFO - 📡 處理源: Interlay - Medium
2025-08-26 18:46:45,164 - INFO - 📡 處理源: IPFS Blog & News
2025-08-26 18:46:46,633 - INFO - 📦 RSS源未修改 (304): https://blog.ipfs.io/index.xml
2025-08-26 18:46:46,637 - INFO - 💾 RSS源 179: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:46:47,644 - INFO - 📡 處理源: Jack Mallers on Medium
2025-08-26 18:46:49,320 - INFO - 📡 處理源: Jarvis Network - Medium
2025-08-26 18:46:50,988 - INFO - 📡 處理源: Keep Network - Medium
2025-08-26 18:46:53,800 - INFO - 📡 處理源: Keystone Wallet
2025-08-26 18:46:59,309 - WARNING - HTTP錯誤 500: https://blog.keyst.one/feed
2025-08-26 18:46:59,310 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: HTTP Error 500: Internal Server Error
2025-08-26 18:46:59,310 - INFO - 等待 1.01 秒後重試...
2025-08-26 18:47:05,253 - WARNING - HTTP錯誤 500: https://blog.keyst.one/feed
2025-08-26 18:47:05,255 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: HTTP Error 500: Internal Server Error
2025-08-26 18:47:05,256 - INFO - 等待 2.14 秒後重試...
2025-08-26 18:47:12,416 - WARNING - HTTP錯誤 500: https://blog.keyst.one/feed
2025-08-26 18:47:12,417 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: HTTP Error 500: Internal Server Error
2025-08-26 18:47:12,417 - INFO - 等待 4.46 秒後重試...
2025-08-26 18:47:21,835 - WARNING - HTTP錯誤 500: https://blog.keyst.one/feed
2025-08-26 18:47:21,836 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: HTTP Error 500: Internal Server Error
2025-08-26 18:47:21,836 - ERROR - ETag抓取最終失敗: https://blog.keyst.one/feed - HTTP Error 500: Internal Server Error
2025-08-26 18:47:21,836 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.keyst.one/feed
2025-08-26 18:47:26,858 - WARNING - RSS解析警告: https://blog.keyst.one/feed - text/html; charset=utf-8 is not an XML media type
2025-08-26 18:47:27,866 - INFO - 📡 處理源: Keystone Wallet (Chinese)
2025-08-26 18:47:28,084 - WARNING - HTTP錯誤 429: https://mirror.xyz/keystonecn.eth/feed/atom
2025-08-26 18:47:28,084 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:47:28,085 - ERROR - ETag抓取最終失敗: https://mirror.xyz/keystonecn.eth/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:47:28,085 - WARNING - ETag抓取失敗，回退到傳統方式: https://mirror.xyz/keystonecn.eth/feed/atom
2025-08-26 18:47:28,341 - WARNING - RSS解析警告: https://mirror.xyz/keystonecn.eth/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 18:47:29,347 - INFO - 📡 處理源: Klaytn - Medium
2025-08-26 18:47:31,413 - INFO - 📡 處理源: Kraken Blog
2025-08-26 18:47:32,428 - INFO - 📦 RSS源未修改 (304): https://blog.kraken.com/feed/
2025-08-26 18:47:32,431 - INFO - 💾 RSS源 186: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:47:33,433 - INFO - 📡 處理源: Krystal DeFi - Medium
2025-08-26 18:47:35,655 - INFO - 📡 處理源: KYVE - Medium
2025-08-26 18:47:37,581 - INFO - 📡 處理源: LayerZero Official - Medium
2025-08-26 18:47:39,234 - INFO - 📡 處理源: Ledger
2025-08-26 18:47:39,615 - INFO - 📦 RSS源未修改 (304): https://www.ledger.com/category/blog-posts/feed/
2025-08-26 18:47:39,619 - INFO - 💾 RSS源 190: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:47:40,626 - INFO - 📡 處理源: LEVERJ - Medium
2025-08-26 18:47:43,891 - INFO - 📡 處理源: LexDAOism - Medium
2025-08-26 18:47:45,503 - INFO - 📡 處理源: Lien - Medium
2025-08-26 18:47:47,073 - INFO - 📡 處理源: Liquity - Medium
2025-08-26 18:47:49,590 - INFO - 📡 處理源: Magic - Medium
2025-08-26 18:47:51,168 - INFO - 📡 處理源: Maker Blog
2025-08-26 18:47:54,067 - INFO - 📡 處理源: Mask Network (Chinese)
2025-08-26 18:47:54,281 - ERROR - 條件請求失敗: https://news.mask.io/zh-Hans/rss-feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:47:54,286 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:47:54,286 - INFO - 等待 1.20 秒後重試...
2025-08-26 18:47:55,498 - ERROR - 條件請求失敗: https://news.mask.io/zh-Hans/rss-feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:47:55,503 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:47:55,503 - INFO - 等待 1.88 秒後重試...
2025-08-26 18:47:57,395 - ERROR - 條件請求失敗: https://news.mask.io/zh-Hans/rss-feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:47:57,400 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:47:57,400 - INFO - 等待 4.18 秒後重試...
2025-08-26 18:48:01,583 - ERROR - 條件請求失敗: https://news.mask.io/zh-Hans/rss-feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:48:01,585 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:48:01,585 - ERROR - ETag抓取最終失敗: https://news.mask.io/zh-Hans/rss-feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:48:01,585 - WARNING - ETag抓取失敗，回退到傳統方式: https://news.mask.io/zh-Hans/rss-feed.xml
2025-08-26 18:48:01,612 - WARNING - RSS解析遇到網絡錯誤: https://news.mask.io/zh-Hans/rss-feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:48:01,612 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:48:01,612 - INFO - 等待 0.87 秒後重試...
2025-08-26 18:48:02,516 - WARNING - RSS解析遇到網絡錯誤: https://news.mask.io/zh-Hans/rss-feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:48:02,516 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:48:02,516 - INFO - 等待 2.21 秒後重試...
2025-08-26 18:48:04,768 - WARNING - RSS解析遇到網絡錯誤: https://news.mask.io/zh-Hans/rss-feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:48:04,768 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:48:04,768 - INFO - 等待 4.73 秒後重試...
2025-08-26 18:48:09,533 - WARNING - RSS解析遇到網絡錯誤: https://news.mask.io/zh-Hans/rss-feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:48:09,534 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:48:09,534 - ERROR - RSS抓取最終失敗: https://news.mask.io/zh-Hans/rss-feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:48:09,534 - WARNING - 源無效或無法訪問: https://news.mask.io/zh-Hans/rss-feed.xml
2025-08-26 18:48:10,541 - INFO - 📡 處理源: Matter Labs - Medium
2025-08-26 18:48:12,202 - INFO - 📡 處理源: Matter Labs on Medium
2025-08-26 18:48:13,694 - INFO - 📡 處理源: Mechanism Capital
2025-08-26 18:48:14,345 - WARNING - HTTP錯誤 404: https://www.mechanism.capital/feed/
2025-08-26 18:48:14,345 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:48:14,346 - ERROR - ETag抓取最終失敗: https://www.mechanism.capital/feed/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:48:14,346 - WARNING - ETag抓取失敗，回退到傳統方式: https://www.mechanism.capital/feed/
2025-08-26 18:48:14,724 - WARNING - RSS解析警告: https://www.mechanism.capital/feed/ - <unknown>:2:0: syntax error
2025-08-26 18:48:14,725 - INFO - 📊 進度: 200/611 (32.7%) - 新文章: 1
2025-08-26 18:48:14,728 - INFO - 📦 ETag效果: 節省 28 次請求，1.3MB 帶寬
2025-08-26 18:48:14,728 - INFO - 🔍 去重效果: 檢查 1191 篇，跳過重複 1190 篇，去重率 99.9%
2025-08-26 18:48:15,733 - INFO - 📡 處理源: Mercuryo - Medium
2025-08-26 18:48:17,287 - INFO - 📡 處理源: MetaCartel DAO - Medium
2025-08-26 18:48:18,958 - INFO - 📡 處理源: MetaMask - Medium
2025-08-26 18:48:20,451 - INFO - 📡 處理源: MetisDAO
2025-08-26 18:48:20,908 - WARNING - HTTP錯誤 404: https://medium.com/feed/@metisdao
2025-08-26 18:48:20,909 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:48:20,909 - ERROR - ETag抓取最終失敗: https://medium.com/feed/@metisdao - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:48:20,910 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/@metisdao
2025-08-26 18:48:21,450 - WARNING - RSS解析警告: https://medium.com/feed/@metisdao - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:48:22,456 - INFO - 📡 處理源: Mina Protocol
2025-08-26 18:48:23,220 - INFO - 📦 RSS源未修改 (304): https://minaprotocol.com/feed
2025-08-26 18:48:23,225 - INFO - 💾 RSS源 205: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:48:24,232 - INFO - 📡 處理源: MinaProtocol - Medium
2025-08-26 18:48:26,193 - INFO - 📡 處理源: Mining DAO - Medium
2025-08-26 18:48:27,686 - INFO - 📡 處理源: Mintbase - Medium
2025-08-26 18:48:29,264 - INFO - 📡 處理源: Mirror Development
2025-08-26 18:48:29,718 - WARNING - HTTP錯誤 429: https://dev.mirror.xyz/feed/atom
2025-08-26 18:48:29,718 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:48:29,719 - ERROR - ETag抓取最終失敗: https://dev.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:48:29,719 - WARNING - ETag抓取失敗，回退到傳統方式: https://dev.mirror.xyz/feed/atom
2025-08-26 18:48:30,081 - WARNING - RSS解析警告: https://dev.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 18:48:31,087 - INFO - 📡 處理源: MIXMARVEL on Medium
2025-08-26 18:48:32,614 - INFO - 📡 處理源: Monolith - Medium
2025-08-26 18:48:34,773 - INFO - 📡 處理源: Moralis
2025-08-26 18:48:37,954 - INFO - 📡 處理源: mStable - Medium
2025-08-26 18:48:39,502 - INFO - 📡 處理源: Muun - Medium
2025-08-26 18:48:41,073 - INFO - 📡 處理源: MyCrypto - Medium
2025-08-26 18:48:42,573 - INFO - 📡 處理源: MyEtherWallet on Medium
2025-08-26 18:48:44,091 - INFO - 📡 處理源: Mysterium Network - Medium
2025-08-26 18:48:45,670 - INFO - 📡 處理源: NEAR Protocol
2025-08-26 18:49:00,815 - ERROR - 條件請求失敗: https://nearprotocol.com/feed/ - <urlopen error timed out>
2025-08-26 18:49:00,819 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error timed out>
2025-08-26 18:49:00,819 - INFO - 等待 0.89 秒後重試...
2025-08-26 18:49:16,718 - ERROR - 條件請求失敗: https://nearprotocol.com/feed/ - <urlopen error timed out>
2025-08-26 18:49:16,723 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error timed out>
2025-08-26 18:49:16,723 - INFO - 等待 1.73 秒後重試...
2025-08-26 18:49:33,461 - ERROR - 條件請求失敗: https://nearprotocol.com/feed/ - <urlopen error timed out>
2025-08-26 18:49:33,466 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error timed out>
2025-08-26 18:49:33,466 - INFO - 等待 3.07 秒後重試...
2025-08-26 18:49:51,543 - ERROR - 條件請求失敗: https://nearprotocol.com/feed/ - <urlopen error timed out>
2025-08-26 18:49:51,547 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error timed out>
2025-08-26 18:49:51,548 - ERROR - ETag抓取最終失敗: https://nearprotocol.com/feed/ - <urlopen error timed out>
2025-08-26 18:49:51,548 - WARNING - ETag抓取失敗，回退到傳統方式: https://nearprotocol.com/feed/
2025-08-26 18:50:06,579 - WARNING - RSS解析遇到網絡錯誤: https://nearprotocol.com/feed/ - <urlopen error timed out>
2025-08-26 18:50:06,581 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error timed out>
2025-08-26 18:50:06,581 - INFO - 等待 0.78 秒後重試...
2025-08-26 18:50:22,401 - WARNING - RSS解析遇到網絡錯誤: https://nearprotocol.com/feed/ - <urlopen error timed out>
2025-08-26 18:50:22,401 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error timed out>
2025-08-26 18:50:22,402 - INFO - 等待 1.83 秒後重試...
2025-08-26 18:50:39,283 - WARNING - RSS解析遇到網絡錯誤: https://nearprotocol.com/feed/ - <urlopen error timed out>
2025-08-26 18:50:39,285 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error timed out>
2025-08-26 18:50:39,285 - INFO - 等待 3.02 秒後重試...
2025-08-26 18:50:57,357 - WARNING - RSS解析遇到網絡錯誤: https://nearprotocol.com/feed/ - <urlopen error timed out>
2025-08-26 18:50:57,357 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error timed out>
2025-08-26 18:50:57,358 - ERROR - RSS抓取最終失敗: https://nearprotocol.com/feed/ - <urlopen error timed out>
2025-08-26 18:50:57,361 - WARNING - 源無效或無法訪問: https://nearprotocol.com/feed/
2025-08-26 18:50:58,365 - INFO - 📡 處理源: NEAR Protocol - Medium
2025-08-26 18:50:59,947 - INFO - 📡 處理源: Neo blog posts list
2025-08-26 18:51:01,535 - INFO - 📡 處理源: Nethermind.eth - Medium
2025-08-26 18:51:03,339 - INFO - 📡 處理源: Nexo - Medium
2025-08-26 18:51:05,155 - INFO - 📡 處理源: Nexus Mutual - Medium
2025-08-26 18:51:06,675 - INFO - 📡 處理源: nickler's
2025-08-26 18:51:08,036 - INFO - 📦 RSS源未修改 (304): https://nickler.ninja/atom.xml
2025-08-26 18:51:08,041 - INFO - 💾 RSS源 224: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:51:09,048 - INFO - 📡 處理源: NKN - Medium
2025-08-26 18:51:10,584 - INFO - 📡 處理源: NODE from Voyager
2025-08-26 18:51:11,639 - WARNING - HTTP錯誤 404: https://www.investvoyager.com/blog/rss
2025-08-26 18:51:11,640 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:51:11,640 - ERROR - ETag抓取最終失敗: https://www.investvoyager.com/blog/rss - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:51:11,640 - WARNING - ETag抓取失敗，回退到傳統方式: https://www.investvoyager.com/blog/rss
2025-08-26 18:51:12,467 - WARNING - RSS解析警告: https://www.investvoyager.com/blog/rss - <unknown>:2:0: syntax error
2025-08-26 18:51:13,475 - INFO - 📡 處理源: Nodle - Medium
2025-08-26 18:51:15,064 - INFO - 📡 處理源: Nomic Foundation - Medium
2025-08-26 18:51:16,593 - INFO - 📡 處理源: Nomics Blog
2025-08-26 18:51:16,944 - ERROR - 條件請求失敗: https://blog.nomics.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:16,948 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:16,948 - INFO - 等待 1.16 秒後重試...
2025-08-26 18:51:18,116 - ERROR - 條件請求失敗: https://blog.nomics.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:18,121 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:18,121 - INFO - 等待 2.22 秒後重試...
2025-08-26 18:51:20,347 - ERROR - 條件請求失敗: https://blog.nomics.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:20,352 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:20,352 - INFO - 等待 4.01 秒後重試...
2025-08-26 18:51:24,366 - ERROR - 條件請求失敗: https://blog.nomics.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:24,370 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:24,370 - ERROR - ETag抓取最終失敗: https://blog.nomics.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:24,370 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.nomics.com/feed/
2025-08-26 18:51:24,405 - WARNING - RSS解析遇到網絡錯誤: https://blog.nomics.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:24,405 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:24,405 - INFO - 等待 0.88 秒後重試...
2025-08-26 18:51:25,337 - WARNING - RSS解析遇到網絡錯誤: https://blog.nomics.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:25,337 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:25,337 - INFO - 等待 1.68 秒後重試...
2025-08-26 18:51:27,063 - WARNING - RSS解析遇到網絡錯誤: https://blog.nomics.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:27,063 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:27,063 - INFO - 等待 4.64 秒後重試...
2025-08-26 18:51:31,741 - WARNING - RSS解析遇到網絡錯誤: https://blog.nomics.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:31,741 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:31,741 - ERROR - RSS抓取最終失敗: https://blog.nomics.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:31,742 - WARNING - 源無效或無法訪問: https://blog.nomics.com/feed/
2025-08-26 18:51:32,748 - INFO - 📡 處理源: Notes.Finance - Medium
2025-08-26 18:51:34,215 - INFO - 📡 處理源: NuCypher
2025-08-26 18:51:34,349 - ERROR - 條件請求失敗: https://blog.nucypher.com/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:34,352 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:34,352 - INFO - 等待 1.22 秒後重試...
2025-08-26 18:51:35,574 - ERROR - 條件請求失敗: https://blog.nucypher.com/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:35,576 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:35,576 - INFO - 等待 2.03 秒後重試...
2025-08-26 18:51:37,611 - ERROR - 條件請求失敗: https://blog.nucypher.com/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:37,616 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:37,616 - INFO - 等待 3.39 秒後重試...
2025-08-26 18:51:41,015 - ERROR - 條件請求失敗: https://blog.nucypher.com/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:41,021 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:41,022 - ERROR - ETag抓取最終失敗: https://blog.nucypher.com/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:41,023 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.nucypher.com/rss/
2025-08-26 18:51:41,046 - WARNING - RSS解析遇到網絡錯誤: https://blog.nucypher.com/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:41,046 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:41,046 - INFO - 等待 1.07 秒後重試...
2025-08-26 18:51:42,156 - WARNING - RSS解析遇到網絡錯誤: https://blog.nucypher.com/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:42,156 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:42,156 - INFO - 等待 2.41 秒後重試...
2025-08-26 18:51:44,604 - WARNING - RSS解析遇到網絡錯誤: https://blog.nucypher.com/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:44,605 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:44,605 - INFO - 等待 4.03 秒後重試...
2025-08-26 18:51:48,679 - WARNING - RSS解析遇到網絡錯誤: https://blog.nucypher.com/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:48,679 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:48,679 - ERROR - RSS抓取最終失敗: https://blog.nucypher.com/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:51:48,680 - WARNING - 源無效或無法訪問: https://blog.nucypher.com/rss/
2025-08-26 18:51:49,686 - INFO - 📡 處理源: Nym on Medium
2025-08-26 18:51:50,065 - WARNING - HTTP錯誤 404: https://medium.com/feed/@nymtech
2025-08-26 18:51:50,066 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:51:50,066 - ERROR - ETag抓取最終失敗: https://medium.com/feed/@nymtech - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:51:50,066 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/@nymtech
2025-08-26 18:51:50,522 - WARNING - RSS解析警告: https://medium.com/feed/@nymtech - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:51:51,529 - INFO - 📡 處理源: Offchain Labs
2025-08-26 18:51:54,121 - INFO - 📡 處理源: Offchain Labs (Arbitrum)
2025-08-26 18:51:55,684 - INFO - 📡 處理源: OmniBOLT - Medium
2025-08-26 18:51:57,208 - INFO - 📡 處理源: OpenDAO - Medium
2025-08-26 18:51:59,261 - INFO - 📡 處理源: OpenGSN on Medium
2025-08-26 18:52:00,735 - INFO - 📡 處理源: OpenNode Blog
2025-08-26 18:52:02,595 - INFO - 📦 RSS源未修改 (304): https://www.opennode.co/blog/feed/
2025-08-26 18:52:02,599 - INFO - 💾 RSS源 238: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:52:03,607 - INFO - 📡 處理源: OpenZeppelin blog
2025-08-26 18:52:04,381 - WARNING - HTTP錯誤 404: https://blog.openzeppelin.com/feed/
2025-08-26 18:52:04,381 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:52:04,382 - ERROR - ETag抓取最終失敗: https://blog.openzeppelin.com/feed/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:52:04,382 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.openzeppelin.com/feed/
2025-08-26 18:52:05,062 - WARNING - RSS解析警告: https://blog.openzeppelin.com/feed/ - <unknown>:2:0: syntax error
2025-08-26 18:52:06,068 - INFO - 📡 處理源: Opium Team - Medium
2025-08-26 18:52:07,834 - INFO - 📡 處理源: Opyn - Medium
2025-08-26 18:52:09,401 - INFO - 📡 處理源: Orchid RSS feed
2025-08-26 18:52:10,771 - INFO - 📦 RSS源未修改 (304): https://blog.orchid.com/rss.xml
2025-08-26 18:52:10,775 - INFO - 💾 RSS源 242: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:52:11,782 - INFO - 📡 處理源: Our Status
2025-08-26 18:52:14,907 - INFO - 📡 處理源: PayPal Newsroom
2025-08-26 18:52:17,288 - INFO - 📡 處理源: Pendle - Medium
2025-08-26 18:52:18,865 - INFO - 📡 處理源: Percent
2025-08-26 18:52:21,196 - INFO - 📡 處理源: Phoenix Finance - Medium
2025-08-26 18:52:22,688 - INFO - 📡 處理源: PieDAO - Medium
2025-08-26 18:52:24,221 - INFO - 📡 處理源: Pinata - Medium
2025-08-26 18:52:26,069 - INFO - 📡 處理源: pNetwork Team on Medium
2025-08-26 18:52:26,565 - INFO - 📊 進度: 250/611 (40.9%) - 新文章: 1
2025-08-26 18:52:26,565 - INFO - 🔍 去重效果: 檢查 1534 篇，跳過重複 1533 篇，去重率 99.9%
2025-08-26 18:52:27,570 - INFO - 📡 處理源: POAP - Medium
2025-08-26 18:52:29,400 - INFO - 📡 處理源: Pods - Medium
2025-08-26 18:52:29,678 - ERROR - 條件請求失敗: https://blog.pods.finance/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:29,680 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:29,680 - INFO - 等待 0.87 秒後重試...
2025-08-26 18:52:30,556 - ERROR - 條件請求失敗: https://blog.pods.finance/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:30,559 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:30,559 - INFO - 等待 1.61 秒後重試...
2025-08-26 18:52:32,178 - ERROR - 條件請求失敗: https://blog.pods.finance/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:32,181 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:32,181 - INFO - 等待 3.76 秒後重試...
2025-08-26 18:52:35,951 - ERROR - 條件請求失敗: https://blog.pods.finance/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:35,953 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:35,954 - ERROR - ETag抓取最終失敗: https://blog.pods.finance/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:35,954 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.pods.finance/feed
2025-08-26 18:52:35,987 - WARNING - RSS解析遇到網絡錯誤: https://blog.pods.finance/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:35,987 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:35,987 - INFO - 等待 0.82 秒後重試...
2025-08-26 18:52:36,853 - WARNING - RSS解析遇到網絡錯誤: https://blog.pods.finance/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:36,853 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:36,853 - INFO - 等待 1.52 秒後重試...
2025-08-26 18:52:38,418 - WARNING - RSS解析遇到網絡錯誤: https://blog.pods.finance/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:38,419 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:38,419 - INFO - 等待 3.49 秒後重試...
2025-08-26 18:52:41,953 - WARNING - RSS解析遇到網絡錯誤: https://blog.pods.finance/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:41,954 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:41,954 - ERROR - RSS抓取最終失敗: https://blog.pods.finance/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:41,955 - WARNING - 源無效或無法訪問: https://blog.pods.finance/feed
2025-08-26 18:52:42,960 - INFO - 📡 處理源: Polkadot Network
2025-08-26 18:52:44,423 - WARNING - HTTP錯誤 404: https://polkadot.network/blog/feed
2025-08-26 18:52:44,424 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:52:44,424 - ERROR - ETag抓取最終失敗: https://polkadot.network/blog/feed - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:52:44,424 - WARNING - ETag抓取失敗，回退到傳統方式: https://polkadot.network/blog/feed
2025-08-26 18:52:44,758 - WARNING - RSS解析警告: https://polkadot.network/blog/feed - <unknown>:2:11433: unbound prefix
2025-08-26 18:52:45,764 - INFO - 📡 處理源: Polkadot Network - Medium
2025-08-26 18:52:47,409 - INFO - 📡 處理源: PoolTogether - Medium
2025-08-26 18:52:48,939 - INFO - 📡 處理源: Portis on Medium
2025-08-26 18:52:50,424 - INFO - 📡 處理源: PowerPool - Medium
2025-08-26 18:52:52,363 - INFO - 📡 處理源: PrimeDAO on Medium
2025-08-26 18:52:52,820 - WARNING - HTTP錯誤 404: https://medium.com/feed/@primefoundation
2025-08-26 18:52:52,820 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:52:52,820 - ERROR - ETag抓取最終失敗: https://medium.com/feed/@primefoundation - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:52:52,820 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/@primefoundation
2025-08-26 18:52:53,273 - WARNING - RSS解析警告: https://medium.com/feed/@primefoundation - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:52:54,280 - INFO - 📡 處理源: Primitive on Medium
2025-08-26 18:52:55,758 - INFO - 📡 處理源: Propine
2025-08-26 18:52:55,973 - ERROR - 條件請求失敗: https://www.propine.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:55,976 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:55,976 - INFO - 等待 1.06 秒後重試...
2025-08-26 18:52:57,038 - ERROR - 條件請求失敗: https://www.propine.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:57,041 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:57,042 - INFO - 等待 1.57 秒後重試...
2025-08-26 18:52:58,619 - ERROR - 條件請求失敗: https://www.propine.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:58,622 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:52:58,622 - INFO - 等待 3.13 秒後重試...
2025-08-26 18:53:01,755 - ERROR - 條件請求失敗: https://www.propine.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:53:01,758 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:53:01,758 - ERROR - ETag抓取最終失敗: https://www.propine.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:53:01,758 - WARNING - ETag抓取失敗，回退到傳統方式: https://www.propine.com/feed/
2025-08-26 18:53:01,785 - WARNING - RSS解析遇到網絡錯誤: https://www.propine.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:53:01,786 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:53:01,786 - INFO - 等待 0.87 秒後重試...
2025-08-26 18:53:02,692 - WARNING - RSS解析遇到網絡錯誤: https://www.propine.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:53:02,692 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:53:02,692 - INFO - 等待 2.11 秒後重試...
2025-08-26 18:53:04,820 - WARNING - RSS解析遇到網絡錯誤: https://www.propine.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:53:04,820 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:53:04,820 - INFO - 等待 4.35 秒後重試...
2025-08-26 18:53:09,198 - WARNING - RSS解析遇到網絡錯誤: https://www.propine.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:53:09,198 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:53:09,198 - ERROR - RSS抓取最終失敗: https://www.propine.com/feed/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:53:09,198 - WARNING - 源無效或無法訪問: https://www.propine.com/feed/
2025-08-26 18:53:10,204 - INFO - 📡 處理源: Prysmatic Labs - Medium
2025-08-26 18:53:12,013 - INFO - 📡 處理源: Quoletta on Medium
2025-08-26 18:53:13,669 - INFO - 📡 處理源: RabbitHole
2025-08-26 18:53:14,029 - WARNING - HTTP錯誤 429: https://rabbithole.mirror.xyz/feed/atom
2025-08-26 18:53:14,030 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:53:14,030 - ERROR - ETag抓取最終失敗: https://rabbithole.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:53:14,030 - WARNING - ETag抓取失敗，回退到傳統方式: https://rabbithole.mirror.xyz/feed/atom
2025-08-26 18:53:14,264 - WARNING - RSS解析警告: https://rabbithole.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 18:53:15,270 - INFO - 📡 處理源: Radicle
2025-08-26 18:53:15,716 - WARNING - HTTP錯誤 429: https://radicle.mirror.xyz/feed/atom
2025-08-26 18:53:15,716 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:53:15,717 - ERROR - ETag抓取最終失敗: https://radicle.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:53:15,717 - WARNING - ETag抓取失敗，回退到傳統方式: https://radicle.mirror.xyz/feed/atom
2025-08-26 18:53:16,063 - WARNING - RSS解析警告: https://radicle.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 18:53:17,069 - INFO - 📡 處理源: Reach Platform - Medium
2025-08-26 18:53:18,676 - INFO - 📡 處理源: Reflexer Labs - Medium
2025-08-26 18:53:20,247 - INFO - 📡 處理源: Ren Project - Medium
2025-08-26 18:53:21,838 - INFO - 📡 處理源: Reserve - Medium
2025-08-26 18:53:23,467 - INFO - 📡 處理源: Revolut Blog
2025-08-26 18:53:24,978 - WARNING - HTTP錯誤 404: https://blog.revolut.com/rss
2025-08-26 18:53:24,979 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:53:24,979 - ERROR - ETag抓取最終失敗: https://blog.revolut.com/rss - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:53:24,979 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.revolut.com/rss
2025-08-26 18:53:26,268 - WARNING - RSS解析警告: https://blog.revolut.com/rss - <unknown>:2:0: syntax error
2025-08-26 18:53:27,274 - INFO - 📡 處理源: Ribbon Finance on Medium
2025-08-26 18:53:28,779 - INFO - 📡 處理源: RISC Zero Blog
2025-08-26 18:53:30,029 - WARNING - HTTP錯誤 404: https://www.risczero.com/blog/rss.xml
2025-08-26 18:53:30,029 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:53:30,030 - ERROR - ETag抓取最終失敗: https://www.risczero.com/blog/rss.xml - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:53:30,030 - WARNING - ETag抓取失敗，回退到傳統方式: https://www.risczero.com/blog/rss.xml
2025-08-26 18:53:30,999 - WARNING - RSS解析警告: https://www.risczero.com/blog/rss.xml - <unknown>:2:4439: not well-formed (invalid token)
2025-08-26 18:53:32,004 - INFO - 📡 處理源: Rocket Pool - Medium
2025-08-26 18:53:33,514 - INFO - 📡 處理源: Roll – the new standard in social money
2025-08-26 18:53:34,366 - WARNING - HTTP錯誤 404: https://tryroll.com/feed/
2025-08-26 18:53:34,366 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:53:34,366 - ERROR - ETag抓取最終失敗: https://tryroll.com/feed/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:53:34,367 - WARNING - ETag抓取失敗，回退到傳統方式: https://tryroll.com/feed/
2025-08-26 18:53:35,158 - WARNING - RSS解析警告: https://tryroll.com/feed/ - <unknown>:2:0: syntax error
2025-08-26 18:53:36,162 - INFO - 📡 處理源: safenetwork - Medium
2025-08-26 18:53:38,112 - INFO - 📡 處理源: Samourai Wallet
2025-08-26 18:53:40,172 - INFO - 📡 處理源: Samourai Wallet on Medium
2025-08-26 18:53:41,829 - INFO - 📡 處理源: ScopeLift - High Caliber Crypto
2025-08-26 18:53:43,990 - INFO - 📦 RSS源未修改 (304): https://www.scopelift.co/blog?format=rss
2025-08-26 18:53:43,995 - INFO - 💾 RSS源 277: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:53:45,002 - INFO - 📡 處理源: Scroll
2025-08-26 18:53:45,231 - WARNING - HTTP錯誤 429: https://mirror.xyz/scroll.eth/feed/atom
2025-08-26 18:53:45,232 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:53:45,232 - ERROR - ETag抓取最終失敗: https://mirror.xyz/scroll.eth/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:53:45,232 - WARNING - ETag抓取失敗，回退到傳統方式: https://mirror.xyz/scroll.eth/feed/atom
2025-08-26 18:53:45,500 - WARNING - RSS解析警告: https://mirror.xyz/scroll.eth/feed/atom - <unknown>:2:0: syntax error
2025-08-26 18:53:46,506 - INFO - 📡 處理源: Set Labs - Medium
2025-08-26 18:53:48,042 - INFO - 📡 處理源: Sia and Skynet Blog - Medium
2025-08-26 18:53:48,817 - WARNING - HTTP錯誤 404: https://blog.sia.tech/feed
2025-08-26 18:53:48,818 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:53:48,818 - ERROR - ETag抓取最終失敗: https://blog.sia.tech/feed - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:53:48,818 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.sia.tech/feed
2025-08-26 18:53:49,445 - WARNING - RSS解析警告: https://blog.sia.tech/feed - text/html; charset=utf-8 is not an XML media type
2025-08-26 18:53:50,452 - INFO - 📡 處理源: Sigma Prime
2025-08-26 18:53:50,933 - INFO - 📦 RSS源未修改 (304): https://blog.sigmaprime.io/feeds/all.atom.xml
2025-08-26 18:53:50,937 - INFO - 💾 RSS源 281: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:53:51,945 - INFO - 📡 處理源: SIMBA Chain Blog
2025-08-26 18:53:52,214 - ERROR - 條件請求失敗: https://blog.simbachain.com/blog/rss.xml - <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:53:52,219 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:53:52,219 - INFO - 等待 1.00 秒後重試...
2025-08-26 18:53:53,334 - ERROR - 條件請求失敗: https://blog.simbachain.com/blog/rss.xml - <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:53:53,339 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:53:53,339 - INFO - 等待 1.71 秒後重試...
2025-08-26 18:53:55,177 - ERROR - 條件請求失敗: https://blog.simbachain.com/blog/rss.xml - <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:53:55,182 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:53:55,182 - INFO - 等待 4.55 秒後重試...
2025-08-26 18:53:59,922 - ERROR - 條件請求失敗: https://blog.simbachain.com/blog/rss.xml - <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:53:59,925 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:53:59,925 - ERROR - ETag抓取最終失敗: https://blog.simbachain.com/blog/rss.xml - <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:53:59,925 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.simbachain.com/blog/rss.xml
2025-08-26 18:54:00,081 - WARNING - RSS解析遇到網絡錯誤: https://blog.simbachain.com/blog/rss.xml - <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:54:00,082 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:54:00,082 - INFO - 等待 0.84 秒後重試...
2025-08-26 18:54:01,055 - WARNING - RSS解析遇到網絡錯誤: https://blog.simbachain.com/blog/rss.xml - <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:54:01,056 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:54:01,056 - INFO - 等待 1.79 秒後重試...
2025-08-26 18:54:02,982 - WARNING - RSS解析遇到網絡錯誤: https://blog.simbachain.com/blog/rss.xml - <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:54:02,983 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:54:02,983 - INFO - 等待 4.62 秒後重試...
2025-08-26 18:54:07,756 - WARNING - RSS解析遇到網絡錯誤: https://blog.simbachain.com/blog/rss.xml - <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:54:07,757 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:54:07,757 - ERROR - RSS抓取最終失敗: https://blog.simbachain.com/blog/rss.xml - <urlopen error [SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)>
2025-08-26 18:54:07,760 - WARNING - 源無效或無法訪問: https://blog.simbachain.com/blog/rss.xml
2025-08-26 18:54:08,763 - INFO - 📡 處理源: Sismo on Medium
2025-08-26 18:54:09,046 - ERROR - 條件請求失敗: https://blog.sismo.io/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:09,050 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:09,050 - INFO - 等待 1.24 秒後重試...
2025-08-26 18:54:10,299 - ERROR - 條件請求失敗: https://blog.sismo.io/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:10,302 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:10,303 - INFO - 等待 1.93 秒後重試...
2025-08-26 18:54:12,245 - ERROR - 條件請求失敗: https://blog.sismo.io/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:12,249 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:12,249 - INFO - 等待 3.83 秒後重試...
2025-08-26 18:54:16,084 - ERROR - 條件請求失敗: https://blog.sismo.io/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:16,089 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:16,089 - ERROR - ETag抓取最終失敗: https://blog.sismo.io/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:16,089 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.sismo.io/feed
2025-08-26 18:54:16,119 - WARNING - RSS解析遇到網絡錯誤: https://blog.sismo.io/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:16,119 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:16,119 - INFO - 等待 1.10 秒後重試...
2025-08-26 18:54:17,252 - WARNING - RSS解析遇到網絡錯誤: https://blog.sismo.io/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:17,252 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:17,252 - INFO - 等待 2.42 秒後重試...
2025-08-26 18:54:19,713 - WARNING - RSS解析遇到網絡錯誤: https://blog.sismo.io/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:19,713 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:19,713 - INFO - 等待 4.31 秒後重試...
2025-08-26 18:54:24,063 - WARNING - RSS解析遇到網絡錯誤: https://blog.sismo.io/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:24,064 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:24,064 - ERROR - RSS抓取最終失敗: https://blog.sismo.io/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:54:24,065 - WARNING - 源無效或無法訪問: https://blog.sismo.io/feed
2025-08-26 18:54:25,070 - INFO - 📡 處理源: SKALE Blog
2025-08-26 18:54:27,769 - WARNING - HTTP錯誤 404: https://skale.network/blog/rss
2025-08-26 18:54:27,769 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:54:27,770 - ERROR - ETag抓取最終失敗: https://skale.network/blog/rss - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:54:27,770 - WARNING - ETag抓取失敗，回退到傳統方式: https://skale.network/blog/rss
2025-08-26 18:54:29,593 - WARNING - RSS解析警告: https://skale.network/blog/rss - <unknown>:2:1168: not well-formed (invalid token)
2025-08-26 18:54:30,600 - INFO - 📡 處理源: slock.it Blog - Medium
2025-08-26 18:54:45,919 - ERROR - 條件請求失敗: https://blog.slock.it/feed - <urlopen error timed out>
2025-08-26 18:54:45,923 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error timed out>
2025-08-26 18:54:45,923 - INFO - 等待 1.20 秒後重試...
2025-08-26 18:55:02,133 - ERROR - 條件請求失敗: https://blog.slock.it/feed - <urlopen error timed out>
2025-08-26 18:55:02,137 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error timed out>
2025-08-26 18:55:02,138 - INFO - 等待 1.85 秒後重試...
2025-08-26 18:55:18,992 - ERROR - 條件請求失敗: https://blog.slock.it/feed - <urlopen error timed out>
2025-08-26 18:55:18,997 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error timed out>
2025-08-26 18:55:18,997 - INFO - 等待 4.62 秒後重試...
2025-08-26 18:55:38,628 - ERROR - 條件請求失敗: https://blog.slock.it/feed - <urlopen error timed out>
2025-08-26 18:55:38,632 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error timed out>
2025-08-26 18:55:38,632 - ERROR - ETag抓取最終失敗: https://blog.slock.it/feed - <urlopen error timed out>
2025-08-26 18:55:38,632 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.slock.it/feed
2025-08-26 18:55:53,664 - WARNING - RSS解析遇到網絡錯誤: https://blog.slock.it/feed - <urlopen error timed out>
2025-08-26 18:55:53,665 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error timed out>
2025-08-26 18:55:53,665 - INFO - 等待 1.10 秒後重試...
2025-08-26 18:56:09,809 - WARNING - RSS解析遇到網絡錯誤: https://blog.slock.it/feed - <urlopen error timed out>
2025-08-26 18:56:09,810 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error timed out>
2025-08-26 18:56:09,810 - INFO - 等待 2.13 秒後重試...
2025-08-26 18:56:26,978 - WARNING - RSS解析遇到網絡錯誤: https://blog.slock.it/feed - <urlopen error timed out>
2025-08-26 18:56:26,979 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error timed out>
2025-08-26 18:56:26,979 - INFO - 等待 3.75 秒後重試...
2025-08-26 18:56:45,759 - WARNING - RSS解析遇到網絡錯誤: https://blog.slock.it/feed - <urlopen error timed out>
2025-08-26 18:56:45,759 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error timed out>
2025-08-26 18:56:45,760 - ERROR - RSS抓取最終失敗: https://blog.slock.it/feed - <urlopen error timed out>
2025-08-26 18:56:45,761 - WARNING - 源無效或無法訪問: https://blog.slock.it/feed
2025-08-26 18:56:46,766 - INFO - 📡 處理源: SlowMist on Medium
2025-08-26 18:56:48,361 - INFO - 📡 處理源: Smart Token Labs - Medium
2025-08-26 18:56:49,900 - INFO - 📡 處理源: Snake Charmers
2025-08-26 18:56:50,617 - INFO - 📦 RSS源未修改 (304): https://snakecharmers.ethereum.org/rss/
2025-08-26 18:56:50,621 - INFO - 💾 RSS源 288: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:56:51,622 - INFO - 📡 處理源: Snapshot Labs
2025-08-26 18:56:51,963 - WARNING - HTTP錯誤 429: https://snapshot.mirror.xyz/feed/atom
2025-08-26 18:56:51,963 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:56:51,963 - ERROR - ETag抓取最終失敗: https://snapshot.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:56:51,963 - WARNING - ETag抓取失敗，回退到傳統方式: https://snapshot.mirror.xyz/feed/atom
2025-08-26 18:56:52,237 - WARNING - RSS解析警告: https://snapshot.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 18:56:53,243 - INFO - 📡 處理源: Solidity Blog
2025-08-26 18:56:54,727 - WARNING - HTTP錯誤 404: https://solidity.ethereum.org/feed.xml
2025-08-26 18:56:54,728 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:56:54,728 - ERROR - ETag抓取最終失敗: https://solidity.ethereum.org/feed.xml - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:56:54,728 - WARNING - ETag抓取失敗，回退到傳統方式: https://solidity.ethereum.org/feed.xml
2025-08-26 18:56:55,340 - WARNING - RSS解析警告: https://solidity.ethereum.org/feed.xml - text/html; charset=utf-8 is not an XML media type
2025-08-26 18:56:56,347 - INFO - 📡 處理源: Solv Protocol
2025-08-26 18:56:56,909 - WARNING - HTTP錯誤 404: https://solvprotocol.medium.com/feed
2025-08-26 18:56:56,910 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:56:56,910 - ERROR - ETag抓取最終失敗: https://solvprotocol.medium.com/feed - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:56:56,910 - WARNING - ETag抓取失敗，回退到傳統方式: https://solvprotocol.medium.com/feed
2025-08-26 18:56:57,441 - WARNING - RSS解析警告: https://solvprotocol.medium.com/feed - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:56:58,448 - INFO - 📡 處理源: Spatium Blog - Medium
2025-08-26 18:57:00,134 - INFO - 📡 處理源: Spruce
2025-08-26 18:57:01,073 - INFO - 📦 RSS源未修改 (304): https://blog.spruceid.com/rss
2025-08-26 18:57:01,078 - INFO - 💾 RSS源 293: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:57:02,084 - INFO - 📡 處理源: Stacks Blog – Apps and smart contracts for Bitcoin
2025-08-26 18:57:02,544 - WARNING - HTTP錯誤 404: https://blog.blockstack.org/feed/
2025-08-26 18:57:02,544 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:57:02,545 - ERROR - ETag抓取最終失敗: https://blog.blockstack.org/feed/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:57:02,545 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.blockstack.org/feed/
2025-08-26 18:57:03,063 - WARNING - RSS解析警告: https://blog.blockstack.org/feed/ - <unknown>:117:150: not well-formed (invalid token)
2025-08-26 18:57:04,070 - INFO - 📡 處理源: Stakenet - Medium
2025-08-26 18:57:05,671 - INFO - 📡 處理源: StarkWare on Medium
2025-08-26 18:57:07,251 - INFO - 📡 處理源: STASIS Blog - Medium
2025-08-26 18:57:08,854 - INFO - 📡 處理源: SubQuery Network on Medium
2025-08-26 18:57:09,401 - INFO - 🎯 發現潛在項目 [medium]: strong - Inside the Stack: How Web3 Companies Choose Their ...
2025-08-26 18:57:09,417 - INFO - ✅ SubQuery Network on Medium: 新增 1 篇文章
2025-08-26 18:57:10,422 - INFO - 📡 處理源: Sui by Mysten Labs
2025-08-26 18:57:12,089 - INFO - 📡 處理源: Superfluid on Medium
2025-08-26 18:57:12,650 - INFO - 📊 進度: 300/611 (49.1%) - 新文章: 2
2025-08-26 18:57:12,652 - INFO - 📦 ETag效果: 節省 36 次請求，1.7MB 帶寬
2025-08-26 18:57:12,652 - INFO - 🔍 去重效果: 檢查 1790 篇，跳過重複 1788 篇，去重率 99.9%
2025-08-26 18:57:13,657 - INFO - 📡 處理源: Sushi - Medium
2025-08-26 18:57:15,198 - INFO - 📡 處理源: Swipe - Medium
2025-08-26 18:57:15,651 - WARNING - HTTP錯誤 404: https://medium.com/feed/swipe
2025-08-26 18:57:15,652 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:57:15,652 - ERROR - ETag抓取最終失敗: https://medium.com/feed/swipe - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:57:15,653 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/swipe
2025-08-26 18:57:16,365 - WARNING - RSS解析警告: https://medium.com/feed/swipe - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:57:17,372 - INFO - 📡 處理源: Sylo - Medium
2025-08-26 18:57:17,802 - WARNING - HTTP錯誤 404: https://medium.com/feed/sylo-io
2025-08-26 18:57:17,803 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:57:17,803 - ERROR - ETag抓取最終失敗: https://medium.com/feed/sylo-io - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:57:17,804 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/sylo-io
2025-08-26 18:57:18,302 - WARNING - RSS解析警告: https://medium.com/feed/sylo-io - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:57:19,309 - INFO - 📡 處理源: Synthetix Blog
2025-08-26 18:57:19,869 - INFO - 📦 RSS源未修改 (304): https://blog.synthetix.io/rss/
2025-08-26 18:57:19,873 - INFO - 💾 RSS源 304: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:57:20,880 - INFO - 📡 處理源: Tally Ho!
2025-08-26 18:57:22,430 - INFO - 📦 RSS源未修改 (304): https://blog.tally.cash/rss
2025-08-26 18:57:22,434 - INFO - 💾 RSS源 305: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:57:23,438 - INFO - 📡 處理源: Taxa Network - Medium
2025-08-26 18:57:25,010 - INFO - 📡 處理源: tbDEX - @TBD54566975
2025-08-26 18:57:25,369 - INFO - 📦 RSS源未修改 (304): https://tbd54566975.ghost.io/rss/
2025-08-26 18:57:25,373 - INFO - 💾 RSS源 307: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:57:26,380 - INFO - 📡 處理源: Tellor Core on Medium
2025-08-26 18:57:27,995 - INFO - 📡 處理源: tempus - Medium
2025-08-26 18:57:29,559 - INFO - 📡 處理源: Thales on Medium
2025-08-26 18:57:31,450 - INFO - 📡 處理源: The BitPay Blog
2025-08-26 18:57:32,167 - INFO - 📦 RSS源未修改 (304): https://bitpay.com/blog/feed
2025-08-26 18:57:32,172 - INFO - 💾 RSS源 311: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:57:33,177 - INFO - 📡 處理源: The Celo Blog - Medium
2025-08-26 18:57:34,857 - INFO - 📡 處理源: The Ceramic Blog
2025-08-26 18:57:35,431 - INFO - 📦 RSS源未修改 (304): https://blog.ceramic.network/rss/
2025-08-26 18:57:35,436 - INFO - 💾 RSS源 313: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:57:36,443 - INFO - 📡 處理源: The Coinbase Blog - Medium
2025-08-26 18:57:39,170 - INFO - 📡 處理源: The DeversiFi Blog
2025-08-26 18:57:40,902 - WARNING - HTTP錯誤 404: https://blog.ethfinex.com/rss/
2025-08-26 18:57:40,903 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:57:40,903 - ERROR - ETag抓取最終失敗: https://blog.ethfinex.com/rss/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:57:40,903 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.ethfinex.com/rss/
2025-08-26 18:57:42,254 - WARNING - RSS解析警告: https://blog.ethfinex.com/rss/ - <unknown>:2:0: syntax error
2025-08-26 18:57:43,256 - INFO - 📡 處理源: The Ethereum Name Service - Medium
2025-08-26 18:57:44,737 - INFO - 📡 處理源: The Index Coop - Medium
2025-08-26 18:57:46,348 - INFO - 📡 處理源: The LAO on Medium
2025-08-26 18:57:47,832 - INFO - 📡 處理源: The Optimism Collective
2025-08-26 18:57:48,177 - WARNING - HTTP錯誤 429: https://optimism.mirror.xyz/feed/atom
2025-08-26 18:57:48,178 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:57:48,178 - ERROR - ETag抓取最終失敗: https://optimism.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 18:57:48,178 - WARNING - ETag抓取失敗，回退到傳統方式: https://optimism.mirror.xyz/feed/atom
2025-08-26 18:57:48,454 - WARNING - RSS解析警告: https://optimism.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 18:57:49,460 - INFO - 📡 處理源: The Optimistic Dev Blog
2025-08-26 18:57:50,907 - WARNING - HTTP錯誤 404: https://dev.optimism.io/rss/
2025-08-26 18:57:50,908 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:57:50,908 - ERROR - ETag抓取最終失敗: https://dev.optimism.io/rss/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:57:50,908 - WARNING - ETag抓取失敗，回退到傳統方式: https://dev.optimism.io/rss/
2025-08-26 18:57:52,181 - WARNING - RSS解析警告: https://dev.optimism.io/rss/ - <unknown>:2:0: syntax error
2025-08-26 18:57:53,188 - INFO - 📡 處理源: The Rook Blog
2025-08-26 18:57:53,821 - ERROR - 條件請求失敗: https://blog.rook.fi/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:57:53,825 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:57:53,826 - INFO - 等待 0.76 秒後重試...
2025-08-26 18:57:54,802 - ERROR - 條件請求失敗: https://blog.rook.fi/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:57:54,806 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:57:54,806 - INFO - 等待 1.99 秒後重試...
2025-08-26 18:57:56,983 - ERROR - 條件請求失敗: https://blog.rook.fi/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:57:56,986 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:57:56,986 - INFO - 等待 3.21 秒後重試...
2025-08-26 18:58:00,375 - ERROR - 條件請求失敗: https://blog.rook.fi/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:58:00,388 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:58:00,388 - ERROR - ETag抓取最終失敗: https://blog.rook.fi/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:58:00,388 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.rook.fi/rss/
2025-08-26 18:58:00,596 - WARNING - RSS解析遇到網絡錯誤: https://blog.rook.fi/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:58:00,597 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:58:00,597 - INFO - 等待 0.95 秒後重試...
2025-08-26 18:58:01,780 - WARNING - RSS解析遇到網絡錯誤: https://blog.rook.fi/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:58:01,780 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:58:01,781 - INFO - 等待 1.71 秒後重試...
2025-08-26 18:58:03,728 - WARNING - RSS解析遇到網絡錯誤: https://blog.rook.fi/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:58:03,729 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:58:03,729 - INFO - 等待 4.42 秒後重試...
2025-08-26 18:58:08,374 - WARNING - RSS解析遇到網絡錯誤: https://blog.rook.fi/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:58:08,375 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:58:08,375 - ERROR - RSS抓取最終失敗: https://blog.rook.fi/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)>
2025-08-26 18:58:08,376 - WARNING - 源無效或無法訪問: https://blog.rook.fi/rss/
2025-08-26 18:58:09,383 - INFO - 📡 處理源: The Sandbox - Medium
2025-08-26 18:58:11,874 - INFO - 📡 處理源: Theta Network - Medium
2025-08-26 18:58:13,443 - INFO - 📡 處理源: THORChain - Medium
2025-08-26 18:58:15,129 - INFO - 📡 處理源: Tornado Cash on Medium
2025-08-26 18:58:16,606 - INFO - 📡 處理源: Truebit Network Sync
2025-08-26 18:58:18,120 - INFO - 📡 處理源: Trustless Fund - Medium
2025-08-26 18:58:19,640 - INFO - 📡 處理源: UMA Project - Medium
2025-08-26 18:58:21,264 - INFO - 📡 處理源: Umbrel Blog - Medium
2025-08-26 18:58:22,962 - INFO - 📡 處理源: UniLogin - Medium
2025-08-26 18:58:24,475 - INFO - 📡 處理源: Unitradeappnews on Medium
2025-08-26 18:58:25,948 - INFO - 📡 處理源: Universal Protocol - Medium
2025-08-26 18:58:27,459 - INFO - 📡 處理源: Uphold Blog
2025-08-26 18:58:29,812 - WARNING - HTTP錯誤 404: https://uphold.com/en/blog/feed
2025-08-26 18:58:29,813 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:58:29,813 - ERROR - ETag抓取最終失敗: https://uphold.com/en/blog/feed - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:58:29,813 - WARNING - ETag抓取失敗，回退到傳統方式: https://uphold.com/en/blog/feed
2025-08-26 18:58:32,204 - WARNING - RSS解析警告: https://uphold.com/en/blog/feed - <unknown>:441:2: mismatched tag
2025-08-26 18:58:33,211 - INFO - 📡 處理源: UpshotHQ - Medium
2025-08-26 18:58:34,758 - INFO - 📡 處理源: Utopia Labs
2025-08-26 18:58:35,030 - WARNING - HTTP錯誤 403: https://mirror.xyz/utopialabs.eth/feed/atom
2025-08-26 18:58:35,031 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 403: Forbidden
2025-08-26 18:58:35,031 - ERROR - ETag抓取最終失敗: https://mirror.xyz/utopialabs.eth/feed/atom - 不可重試錯誤: HTTP Error 403: Forbidden
2025-08-26 18:58:35,031 - WARNING - ETag抓取失敗，回退到傳統方式: https://mirror.xyz/utopialabs.eth/feed/atom
2025-08-26 18:58:35,255 - WARNING - RSS解析警告: https://mirror.xyz/utopialabs.eth/feed/atom - <unknown>:2:0: syntax error
2025-08-26 18:58:36,259 - INFO - 📡 處理源: Vega Protocol - Medium
2025-08-26 18:58:37,826 - INFO - 📡 處理源: Vertalo on Medium
2025-08-26 18:58:39,381 - INFO - 📡 處理源: Vesper Finance - Medium
2025-08-26 18:58:40,997 - INFO - 📡 處理源: Visor Finance - Medium
2025-08-26 18:58:42,509 - INFO - 📡 處理源: Visor Finance on Medium
2025-08-26 18:58:44,052 - INFO - 📡 處理源: WalletConnect - Medium
2025-08-26 18:58:45,618 - INFO - 📡 處理源: WalletConnect — Mirror
2025-08-26 18:58:49,350 - WARNING - HTTP錯誤 308: http://walletconnect.submirror.xyz/
2025-08-26 18:58:49,351 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 308: The HTTP server returned a redirect error that would lead to an infinite loop.
The last 30x error message was:
Permanent Redirect
2025-08-26 18:58:49,351 - ERROR - ETag抓取最終失敗: http://walletconnect.submirror.xyz/ - 不可重試錯誤: HTTP Error 308: The HTTP server returned a redirect error that would lead to an infinite loop.
The last 30x error message was:
Permanent Redirect
2025-08-26 18:58:49,351 - WARNING - ETag抓取失敗，回退到傳統方式: http://walletconnect.submirror.xyz/
2025-08-26 18:58:52,832 - WARNING - RSS解析警告: http://walletconnect.submirror.xyz/ - HTTP Error 308: The HTTP server returned a redirect error that would lead to an infinite loop.
The last 30x error message was:
Permanent Redirect
2025-08-26 18:58:53,839 - INFO - 📡 處理源: Wasabi Wallet Blog
2025-08-26 18:58:53,984 - ERROR - 條件請求失敗: https://blog.wasabiwallet.io/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:58:53,988 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:58:53,988 - INFO - 等待 0.98 秒後重試...
2025-08-26 18:58:54,976 - ERROR - 條件請求失敗: https://blog.wasabiwallet.io/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:58:54,981 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:58:54,981 - INFO - 等待 2.42 秒後重試...
2025-08-26 18:58:57,407 - ERROR - 條件請求失敗: https://blog.wasabiwallet.io/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:58:57,411 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:58:57,411 - INFO - 等待 4.66 秒後重試...
2025-08-26 18:59:02,077 - ERROR - 條件請求失敗: https://blog.wasabiwallet.io/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:59:02,081 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:59:02,081 - ERROR - ETag抓取最終失敗: https://blog.wasabiwallet.io/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:59:02,081 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.wasabiwallet.io/rss/
2025-08-26 18:59:02,112 - WARNING - RSS解析遇到網絡錯誤: https://blog.wasabiwallet.io/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:59:02,112 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:59:02,112 - INFO - 等待 1.22 秒後重試...
2025-08-26 18:59:03,375 - WARNING - RSS解析遇到網絡錯誤: https://blog.wasabiwallet.io/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:59:03,375 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:59:03,375 - INFO - 等待 1.74 秒後重試...
2025-08-26 18:59:05,157 - WARNING - RSS解析遇到網絡錯誤: https://blog.wasabiwallet.io/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:59:05,157 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:59:05,157 - INFO - 等待 4.39 秒後重試...
2025-08-26 18:59:09,590 - WARNING - RSS解析遇到網絡錯誤: https://blog.wasabiwallet.io/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:59:09,590 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:59:09,590 - ERROR - RSS抓取最終失敗: https://blog.wasabiwallet.io/rss/ - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 18:59:09,591 - WARNING - 源無效或無法訪問: https://blog.wasabiwallet.io/rss/
2025-08-26 18:59:10,602 - INFO - 📡 處理源: Web3Auth - Medium
2025-08-26 18:59:12,558 - INFO - 📡 處理源: Whale Shark on Medium
2025-08-26 18:59:13,106 - WARNING - HTTP錯誤 404: https://medium.com/feed/@whalesharkdotpro
2025-08-26 18:59:13,107 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:59:13,108 - ERROR - ETag抓取最終失敗: https://medium.com/feed/@whalesharkdotpro - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 18:59:13,108 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/@whalesharkdotpro
2025-08-26 18:59:13,640 - WARNING - RSS解析警告: https://medium.com/feed/@whalesharkdotpro - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 18:59:14,652 - INFO - 📡 處理源: Wyre on Medium
2025-08-26 18:59:16,208 - INFO - 📡 處理源: Xage Security
2025-08-26 18:59:17,613 - INFO - 📦 RSS源未修改 (304): https://xage.com/feed/
2025-08-26 18:59:17,618 - INFO - 💾 RSS源 347: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:59:18,630 - INFO - 📡 處理源: XDEFI Wallet on Medium
2025-08-26 18:59:20,054 - INFO - 📡 處理源: Yearn - Medium
2025-08-26 18:59:21,722 - INFO - 📡 處理源: Zcash foundation
2025-08-26 18:59:22,972 - INFO - 📦 RSS源未修改 (304): https://zfnd.org/feed/
2025-08-26 18:59:22,976 - INFO - 💾 RSS源 350: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:59:22,978 - INFO - 📊 進度: 350/611 (57.3%) - 新文章: 2
2025-08-26 18:59:22,978 - INFO - 🔍 去重效果: 檢查 2073 篇，跳過重複 2071 篇，去重率 99.9%
2025-08-26 18:59:23,983 - INFO - 📡 處理源: Zeitgeist
2025-08-26 18:59:24,381 - ERROR - 條件請求失敗: https://blog.zeitgeist.pm/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:24,385 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:24,385 - INFO - 等待 1.20 秒後重試...
2025-08-26 18:59:25,753 - ERROR - 條件請求失敗: https://blog.zeitgeist.pm/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:25,758 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:25,758 - INFO - 等待 2.14 秒後重試...
2025-08-26 18:59:28,110 - ERROR - 條件請求失敗: https://blog.zeitgeist.pm/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:28,114 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:28,114 - INFO - 等待 3.03 秒後重試...
2025-08-26 18:59:31,328 - ERROR - 條件請求失敗: https://blog.zeitgeist.pm/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:31,332 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:31,333 - ERROR - ETag抓取最終失敗: https://blog.zeitgeist.pm/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:31,333 - WARNING - ETag抓取失敗，回退到傳統方式: https://blog.zeitgeist.pm/rss/
2025-08-26 18:59:31,534 - WARNING - RSS解析遇到網絡錯誤: https://blog.zeitgeist.pm/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:31,534 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:31,534 - INFO - 等待 1.21 秒後重試...
2025-08-26 18:59:32,962 - WARNING - RSS解析遇到網絡錯誤: https://blog.zeitgeist.pm/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:32,963 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:32,963 - INFO - 等待 2.49 秒後重試...
2025-08-26 18:59:35,687 - WARNING - RSS解析遇到網絡錯誤: https://blog.zeitgeist.pm/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:35,688 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:35,688 - INFO - 等待 3.79 秒後重試...
2025-08-26 18:59:39,711 - WARNING - RSS解析遇到網絡錯誤: https://blog.zeitgeist.pm/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:39,713 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:39,713 - ERROR - RSS抓取最終失敗: https://blog.zeitgeist.pm/rss/ - <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)>
2025-08-26 18:59:39,715 - WARNING - 源無效或無法訪問: https://blog.zeitgeist.pm/rss/
2025-08-26 18:59:40,727 - INFO - 📡 處理源: ZenGo – Bitcoin & Cryptocurrency Wallet
2025-08-26 18:59:44,223 - INFO - 📡 處理源: Zilliqa — Official Blog - Medium
2025-08-26 18:59:45,505 - INFO - 📦 RSS源未修改 (304): https://blog.zilliqa.com/feed
2025-08-26 18:59:45,511 - INFO - 💾 RSS源 353: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 18:59:46,522 - INFO - 📡 處理源: zkLinkDeFi - Medium
2025-08-26 18:59:48,101 - INFO - 📡 處理源: ZKOPRU (EF)
2025-08-26 18:59:49,790 - INFO - 📡 處理源: BlockTempo (Chinese)
2025-08-26 18:59:50,503 - INFO - ✅ BlockTempo (Chinese): 新增 6 篇文章
2025-08-26 18:59:51,513 - INFO - 📡 處理源: Blockworks
2025-08-26 18:59:53,698 - INFO - 📡 處理源: ChainFeeds Selected (Chinese)
2025-08-26 18:59:55,699 - INFO - 📡 處理源: CoinDesk
2025-08-26 18:59:56,489 - INFO - ✅ CoinDesk: 新增 2 篇文章
2025-08-26 18:59:57,500 - INFO - 📡 處理源: Cointelegraph.com News
2025-08-26 18:59:58,290 - INFO - ✅ Cointelegraph.com News: 新增 3 篇文章
2025-08-26 18:59:59,300 - INFO - 📡 處理源: Crunchbase Crypto
2025-08-26 19:00:00,312 - INFO - 📦 RSS源未修改 (304): https://news.crunchbase.com/sections/crypto/feed/
2025-08-26 19:00:00,317 - INFO - 💾 RSS源 361: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:00:01,329 - INFO - 📡 處理源: Crypto Briefing
2025-08-26 19:00:01,709 - INFO - ✅ Crypto Briefing: 新增 1 篇文章
2025-08-26 19:00:02,719 - INFO - 📡 處理源: Crypto News on Seeking Alpha
2025-08-26 19:00:03,307 - WARNING - HTTP錯誤 403: https://seekingalpha.com/news/crypto/feed
2025-08-26 19:00:03,308 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 403: Forbidden
2025-08-26 19:00:03,309 - ERROR - ETag抓取最終失敗: https://seekingalpha.com/news/crypto/feed - 不可重試錯誤: HTTP Error 403: Forbidden
2025-08-26 19:00:03,309 - WARNING - ETag抓取失敗，回退到傳統方式: https://seekingalpha.com/news/crypto/feed
2025-08-26 19:00:03,760 - INFO - ✅ Crypto News on Seeking Alpha: 新增 7 篇文章
2025-08-26 19:00:04,770 - INFO - 📡 處理源: Decrypt
2025-08-26 19:00:06,192 - INFO - ✅ Decrypt: 新增 1 篇文章
2025-08-26 19:00:07,203 - INFO - 📡 處理源: ECN (Chinese)
2025-08-26 19:00:08,265 - ERROR - 條件請求失敗: https://news.ethereum.cn/rss.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:08,269 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:08,270 - INFO - 等待 0.83 秒後重試...
2025-08-26 19:00:09,118 - ERROR - 條件請求失敗: https://news.ethereum.cn/rss.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:09,122 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:09,122 - INFO - 等待 1.58 秒後重試...
2025-08-26 19:00:10,721 - ERROR - 條件請求失敗: https://news.ethereum.cn/rss.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:10,726 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:10,726 - INFO - 等待 4.56 秒後重試...
2025-08-26 19:00:15,303 - ERROR - 條件請求失敗: https://news.ethereum.cn/rss.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:15,307 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:15,308 - ERROR - ETag抓取最終失敗: https://news.ethereum.cn/rss.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:15,308 - WARNING - ETag抓取失敗，回退到傳統方式: https://news.ethereum.cn/rss.xml
2025-08-26 19:00:15,338 - WARNING - RSS解析遇到網絡錯誤: https://news.ethereum.cn/rss.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:15,338 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:15,338 - INFO - 等待 0.98 秒後重試...
2025-08-26 19:00:16,366 - WARNING - RSS解析遇到網絡錯誤: https://news.ethereum.cn/rss.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:16,366 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:16,366 - INFO - 等待 2.00 秒後重試...
2025-08-26 19:00:18,404 - WARNING - RSS解析遇到網絡錯誤: https://news.ethereum.cn/rss.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:18,404 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:18,405 - INFO - 等待 4.66 秒後重試...
2025-08-26 19:00:23,112 - WARNING - RSS解析遇到網絡錯誤: https://news.ethereum.cn/rss.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:23,112 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:23,112 - ERROR - RSS抓取最終失敗: https://news.ethereum.cn/rss.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:23,112 - WARNING - 源無效或無法訪問: https://news.ethereum.cn/rss.xml
2025-08-26 19:00:24,124 - INFO - 📡 處理源: Hacker Noon
2025-08-26 19:00:24,405 - INFO - 📦 RSS源未修改 (304): https://hackernoon.com/feed
2025-08-26 19:00:24,408 - INFO - 💾 RSS源 366: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:00:25,419 - INFO - 📡 處理源: Messari Crypto News Feed
2025-08-26 19:00:28,285 - INFO - 📡 處理源: Paradigm Fund
2025-08-26 19:00:29,087 - WARNING - HTTP錯誤 404: https://medium.com/feed/paradigm-fund/
2025-08-26 19:00:29,088 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:00:29,088 - ERROR - ETag抓取最終失敗: https://medium.com/feed/paradigm-fund/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:00:29,088 - WARNING - ETag抓取失敗，回退到傳統方式: https://medium.com/feed/paradigm-fund/
2025-08-26 19:00:30,026 - WARNING - RSS解析警告: https://medium.com/feed/paradigm-fund/ - <unknown>:2:2072: not well-formed (invalid token)
2025-08-26 19:00:31,038 - INFO - 📡 處理源: TechCrunch - Bitcoin
2025-08-26 19:00:32,333 - INFO - 📦 RSS源未修改 (304): https://techcrunch.com/tag/bitcoin/feed
2025-08-26 19:00:32,337 - INFO - 💾 RSS源 369: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:00:33,349 - INFO - 📡 處理源: TechFlow (Chinese)
2025-08-26 19:00:33,784 - WARNING - HTTP錯誤 429: https://techflowpost.mirror.xyz/feed/atom
2025-08-26 19:00:33,785 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:00:33,785 - ERROR - ETag抓取最終失敗: https://techflowpost.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:00:33,785 - WARNING - ETag抓取失敗，回退到傳統方式: https://techflowpost.mirror.xyz/feed/atom
2025-08-26 19:00:34,154 - WARNING - RSS解析警告: https://techflowpost.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 19:00:35,165 - INFO - 📡 處理源: Trustnodes
2025-08-26 19:00:37,601 - INFO - 📡 處理源: 🔐Kurt Pan’s Crypto Weekly
2025-08-26 19:00:38,878 - ERROR - 條件請求失敗: https://www.getrevue.co/profile/kurtpan?format=rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:38,882 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:38,882 - INFO - 等待 0.91 秒後重試...
2025-08-26 19:00:39,807 - ERROR - 條件請求失敗: https://www.getrevue.co/profile/kurtpan?format=rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:39,811 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:39,812 - INFO - 等待 1.93 秒後重試...
2025-08-26 19:00:41,753 - ERROR - 條件請求失敗: https://www.getrevue.co/profile/kurtpan?format=rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:41,756 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:41,756 - INFO - 等待 4.59 秒後重試...
2025-08-26 19:00:46,361 - ERROR - 條件請求失敗: https://www.getrevue.co/profile/kurtpan?format=rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:46,367 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:46,367 - ERROR - ETag抓取最終失敗: https://www.getrevue.co/profile/kurtpan?format=rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:46,367 - WARNING - ETag抓取失敗，回退到傳統方式: https://www.getrevue.co/profile/kurtpan?format=rss
2025-08-26 19:00:46,398 - WARNING - RSS解析遇到網絡錯誤: https://www.getrevue.co/profile/kurtpan?format=rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:46,398 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:46,398 - INFO - 等待 1.06 秒後重試...
2025-08-26 19:00:47,503 - WARNING - RSS解析遇到網絡錯誤: https://www.getrevue.co/profile/kurtpan?format=rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:47,503 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:47,503 - INFO - 等待 1.66 秒後重試...
2025-08-26 19:00:49,203 - WARNING - RSS解析遇到網絡錯誤: https://www.getrevue.co/profile/kurtpan?format=rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:49,203 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:49,203 - INFO - 等待 3.02 秒後重試...
2025-08-26 19:00:52,262 - WARNING - RSS解析遇到網絡錯誤: https://www.getrevue.co/profile/kurtpan?format=rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:52,263 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:52,263 - ERROR - RSS抓取最終失敗: https://www.getrevue.co/profile/kurtpan?format=rss - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:00:52,264 - WARNING - 源無效或無法訪問: https://www.getrevue.co/profile/kurtpan?format=rss
2025-08-26 19:00:53,275 - INFO - 📡 處理源: 0xSoros (Chinese)
2025-08-26 19:00:55,138 - INFO - 📡 處理源: a16z web3 weekly
2025-08-26 19:00:56,863 - INFO - 📡 處理源: AllCoreDevs Updates  — Mirror
2025-08-26 19:01:00,833 - WARNING - HTTP錯誤 308: https://tim.submirror.xyz/
2025-08-26 19:01:00,834 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 308: The HTTP server returned a redirect error that would lead to an infinite loop.
The last 30x error message was:
Permanent Redirect
2025-08-26 19:01:00,834 - ERROR - ETag抓取最終失敗: https://tim.submirror.xyz/ - 不可重試錯誤: HTTP Error 308: The HTTP server returned a redirect error that would lead to an infinite loop.
The last 30x error message was:
Permanent Redirect
2025-08-26 19:01:00,834 - WARNING - ETag抓取失敗，回退到傳統方式: https://tim.submirror.xyz/
2025-08-26 19:01:04,743 - WARNING - RSS解析警告: https://tim.submirror.xyz/ - HTTP Error 308: The HTTP server returned a redirect error that would lead to an infinite loop.
The last 30x error message was:
Permanent Redirect
2025-08-26 19:01:05,748 - INFO - 📡 處理源: Bitcoin Magazine PRO®
2025-08-26 19:01:07,656 - INFO - 📡 處理源: Bitcoin Optech
2025-08-26 19:01:08,397 - INFO - 📦 RSS源未修改 (304): https://bitcoinops.org/feed.xml
2025-08-26 19:01:08,401 - INFO - 💾 RSS源 377: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:01:09,410 - INFO - 📡 處理源: Boardroom
2025-08-26 19:01:11,163 - INFO - 📡 處理源: ChainBreaker (Chinese)
2025-08-26 19:01:11,248 - ERROR - 條件請求失敗: https://submirror.xyz/0xchainbreaker.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:11,251 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:11,251 - INFO - 等待 0.92 秒後重試...
2025-08-26 19:01:12,182 - ERROR - 條件請求失敗: https://submirror.xyz/0xchainbreaker.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:12,185 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:12,185 - INFO - 等待 1.61 秒後重試...
2025-08-26 19:01:13,809 - ERROR - 條件請求失敗: https://submirror.xyz/0xchainbreaker.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:13,813 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:13,813 - INFO - 等待 4.01 秒後重試...
2025-08-26 19:01:17,833 - ERROR - 條件請求失敗: https://submirror.xyz/0xchainbreaker.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:17,837 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:17,838 - ERROR - ETag抓取最終失敗: https://submirror.xyz/0xchainbreaker.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:17,838 - WARNING - ETag抓取失敗，回退到傳統方式: https://submirror.xyz/0xchainbreaker.eth
2025-08-26 19:01:17,866 - WARNING - RSS解析遇到網絡錯誤: https://submirror.xyz/0xchainbreaker.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:17,866 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:17,866 - INFO - 等待 0.85 秒後重試...
2025-08-26 19:01:18,761 - WARNING - RSS解析遇到網絡錯誤: https://submirror.xyz/0xchainbreaker.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:18,761 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:18,761 - INFO - 等待 2.15 秒後重試...
2025-08-26 19:01:20,951 - WARNING - RSS解析遇到網絡錯誤: https://submirror.xyz/0xchainbreaker.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:20,952 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:20,952 - INFO - 等待 4.04 秒後重試...
2025-08-26 19:01:25,035 - WARNING - RSS解析遇到網絡錯誤: https://submirror.xyz/0xchainbreaker.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:25,035 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:25,036 - ERROR - RSS抓取最終失敗: https://submirror.xyz/0xchainbreaker.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:25,036 - WARNING - 源無效或無法訪問: https://submirror.xyz/0xchainbreaker.eth
2025-08-26 19:01:26,048 - INFO - 📡 處理源: ChainFeeds Selection
2025-08-26 19:01:28,433 - INFO - 📡 處理源: ChainFeeds Selection — Mirror
2025-08-26 19:01:28,439 - ERROR - 條件請求失敗: https://submirror.xyz/feedselection.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:28,443 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:28,443 - INFO - 等待 1.10 秒後重試...
2025-08-26 19:01:29,550 - ERROR - 條件請求失敗: https://submirror.xyz/feedselection.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:29,554 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:29,555 - INFO - 等待 1.82 秒後重試...
2025-08-26 19:01:31,379 - ERROR - 條件請求失敗: https://submirror.xyz/feedselection.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:31,383 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:31,384 - INFO - 等待 3.56 秒後重試...
2025-08-26 19:01:34,952 - ERROR - 條件請求失敗: https://submirror.xyz/feedselection.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:34,957 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:34,957 - ERROR - ETag抓取最終失敗: https://submirror.xyz/feedselection.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:34,957 - WARNING - ETag抓取失敗，回退到傳統方式: https://submirror.xyz/feedselection.eth
2025-08-26 19:01:34,987 - WARNING - RSS解析遇到網絡錯誤: https://submirror.xyz/feedselection.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:34,987 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:34,988 - INFO - 等待 0.93 秒後重試...
2025-08-26 19:01:35,964 - WARNING - RSS解析遇到網絡錯誤: https://submirror.xyz/feedselection.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:35,964 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:35,964 - INFO - 等待 1.72 秒後重試...
2025-08-26 19:01:37,723 - WARNING - RSS解析遇到網絡錯誤: https://submirror.xyz/feedselection.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:37,723 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:37,723 - INFO - 等待 4.93 秒後重試...
2025-08-26 19:01:42,691 - WARNING - RSS解析遇到網絡錯誤: https://submirror.xyz/feedselection.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:42,692 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:42,692 - ERROR - RSS抓取最終失敗: https://submirror.xyz/feedselection.eth - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:01:42,693 - WARNING - 源無效或無法訪問: https://submirror.xyz/feedselection.eth
2025-08-26 19:01:43,704 - INFO - 📡 處理源: Coin Metrics' State of the Network
2025-08-26 19:01:45,852 - INFO - 📡 處理源: DeFi Weekly
2025-08-26 19:01:48,461 - INFO - 📡 處理源: DotLeap
2025-08-26 19:01:50,651 - INFO - 📡 處理源: Dove Dispatch
2025-08-26 19:01:52,477 - INFO - 📡 處理源: EthHub
2025-08-26 19:01:54,223 - INFO - 📡 處理源: Grin Newsletter
2025-08-26 19:01:55,874 - INFO - 📡 處理源: MatrixDAO’s Newsletter
2025-08-26 19:01:57,907 - INFO - 📡 處理源: mcdao
2025-08-26 19:01:58,302 - WARNING - HTTP錯誤 429: https://mcdao.mirror.xyz/feed/atom
2025-08-26 19:01:58,302 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:01:58,302 - ERROR - ETag抓取最終失敗: https://mcdao.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:01:58,303 - WARNING - ETag抓取失敗，回退到傳統方式: https://mcdao.mirror.xyz/feed/atom
2025-08-26 19:01:58,648 - WARNING - RSS解析警告: https://mcdao.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 19:01:59,656 - INFO - 📡 處理源: MinerUpdate
2025-08-26 19:02:01,271 - INFO - 📡 處理源: Mirror DAO
2025-08-26 19:02:01,699 - WARNING - HTTP錯誤 429: https://dao.mirror.xyz/feed/atom
2025-08-26 19:02:01,700 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:02:01,700 - ERROR - ETag抓取最終失敗: https://dao.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:02:01,700 - WARNING - ETag抓取失敗，回退到傳統方式: https://dao.mirror.xyz/feed/atom
2025-08-26 19:02:02,064 - WARNING - RSS解析警告: https://dao.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 19:02:03,135 - INFO - 📡 處理源: O’Reilly Radar
2025-08-26 19:02:08,661 - INFO - ✅ O’Reilly Radar: 新增 1 篇文章
2025-08-26 19:02:09,666 - INFO - 📡 處理源: Orange Paper (Chinese)
2025-08-26 19:02:10,054 - WARNING - HTTP錯誤 429: https://orangexyz.mirror.xyz/feed/atom
2025-08-26 19:02:10,054 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:02:10,054 - ERROR - ETag抓取最終失敗: https://orangexyz.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:02:10,055 - WARNING - ETag抓取失敗，回退到傳統方式: https://orangexyz.mirror.xyz/feed/atom
2025-08-26 19:02:10,304 - WARNING - RSS解析警告: https://orangexyz.mirror.xyz/feed/atom - <unknown>:2:0: syntax error
2025-08-26 19:02:11,313 - INFO - 📡 處理源: Proof of Work
2025-08-26 19:02:11,665 - ERROR - 條件請求失敗: https://proofofwork.news/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:11,669 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:11,670 - INFO - 等待 1.19 秒後重試...
2025-08-26 19:02:12,874 - ERROR - 條件請求失敗: https://proofofwork.news/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:12,878 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:12,879 - INFO - 等待 1.82 秒後重試...
2025-08-26 19:02:14,708 - ERROR - 條件請求失敗: https://proofofwork.news/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:14,713 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:14,714 - INFO - 等待 4.75 秒後重試...
2025-08-26 19:02:19,468 - ERROR - 條件請求失敗: https://proofofwork.news/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:19,473 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:19,474 - ERROR - ETag抓取最終失敗: https://proofofwork.news/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:19,474 - WARNING - ETag抓取失敗，回退到傳統方式: https://proofofwork.news/feed
2025-08-26 19:02:19,512 - WARNING - RSS解析遇到網絡錯誤: https://proofofwork.news/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:19,512 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:19,512 - INFO - 等待 1.21 秒後重試...
2025-08-26 19:02:20,779 - WARNING - RSS解析遇到網絡錯誤: https://proofofwork.news/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:20,779 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:20,779 - INFO - 等待 2.02 秒後重試...
2025-08-26 19:02:22,841 - WARNING - RSS解析遇到網絡錯誤: https://proofofwork.news/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:22,842 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:22,842 - INFO - 等待 4.52 秒後重試...
2025-08-26 19:02:27,408 - WARNING - RSS解析遇到網絡錯誤: https://proofofwork.news/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:27,409 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:27,409 - ERROR - RSS抓取最終失敗: https://proofofwork.news/feed - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:02:27,409 - WARNING - 源無效或無法訪問: https://proofofwork.news/feed
2025-08-26 19:02:28,416 - INFO - 📡 處理源: StarkNet CN (Chinese)
2025-08-26 19:02:29,321 - INFO - ✅ StarkNet CN (Chinese): 新增 1 篇文章
2025-08-26 19:02:30,327 - INFO - 📡 處理源: TechFlow (Chinese)
2025-08-26 19:02:31,198 - INFO - ✅ TechFlow (Chinese): 新增 1 篇文章
2025-08-26 19:02:32,203 - INFO - 📡 處理源: The Daily Gwei
2025-08-26 19:02:33,797 - INFO - 📡 處理源: The Defiant
2025-08-26 19:02:35,976 - INFO - 📡 處理源: un.Block 周报
2025-08-26 19:02:38,089 - INFO - 📡 處理源: Week in Ethereum News
2025-08-26 19:02:39,180 - INFO - 📦 RSS源未修改 (304): https://weekinethereumnews.com/feed/
2025-08-26 19:02:39,184 - INFO - 💾 RSS源 400: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:02:39,187 - INFO - 📊 進度: 400/611 (65.5%) - 新文章: 25
2025-08-26 19:02:39,189 - INFO - 📦 ETag效果: 節省 49 次請求，2.3MB 帶寬
2025-08-26 19:02:39,190 - INFO - 🔍 去重效果: 檢查 2380 篇，跳過重複 2355 篇，去重率 98.9%
2025-08-26 19:02:40,195 - INFO - 📡 處理源: ZK Whiteboard Sessions
2025-08-26 19:02:42,392 - INFO - 📦 RSS源未修改 (304): https://whiteboard.zkhack.dev/feed/
2025-08-26 19:02:42,395 - INFO - 💾 RSS源 401: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:02:43,402 - INFO - 📡 處理源: zkMesh
2025-08-26 19:02:45,188 - INFO - 📡 處理源: Alpha-wallet-ios
2025-08-26 19:02:45,789 - INFO - 📦 RSS源未修改 (304): https://github.com/AlphaWallet/alpha-wallet-ios/releases.atom
2025-08-26 19:02:45,794 - INFO - 💾 RSS源 403: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:02:46,800 - INFO - 📡 處理源: Anoma
2025-08-26 19:02:47,432 - INFO - 📦 RSS源未修改 (304): https://github.com/anoma/anoma/releases.atom
2025-08-26 19:02:47,438 - INFO - 💾 RSS源 404: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:02:48,444 - INFO - 📡 處理源: Arbitrum
2025-08-26 19:02:49,927 - INFO - 📡 處理源: Ardrive-web
2025-08-26 19:02:50,604 - INFO - 📦 RSS源未修改 (304): https://github.com/ardriveapp/ardrive-web/releases.atom
2025-08-26 19:02:50,609 - INFO - 💾 RSS源 406: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:02:51,615 - INFO - 📡 處理源: Argent-x
2025-08-26 19:02:52,210 - INFO - 📦 RSS源未修改 (304): https://github.com/argentlabs/argent-x/releases.atom
2025-08-26 19:02:52,214 - INFO - 💾 RSS源 407: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:02:53,221 - INFO - 📡 處理源: Arweave
2025-08-26 19:02:55,080 - INFO - 📡 處理源: Bitcoin
2025-08-26 19:02:55,724 - INFO - 📦 RSS源未修改 (304): https://github.com/bitcoin/bitcoin/releases.atom
2025-08-26 19:02:55,729 - INFO - 💾 RSS源 409: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:02:56,735 - INFO - 📡 處理源: BlueWallet
2025-08-26 19:02:57,875 - INFO - 📦 RSS源未修改 (304): https://github.com/BlueWallet/BlueWallet/releases.atom
2025-08-26 19:02:57,879 - INFO - 💾 RSS源 410: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:02:58,887 - INFO - 📡 處理源: Brave-ios
2025-08-26 19:02:59,718 - INFO - 📦 RSS源未修改 (304): https://github.com/brave/brave-ios/releases.atom
2025-08-26 19:02:59,722 - INFO - 💾 RSS源 411: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:00,728 - INFO - 📡 處理源: Breezmobile
2025-08-26 19:03:01,360 - INFO - 📦 RSS源未修改 (304): https://github.com/breez/breezmobile/releases.atom
2025-08-26 19:03:01,365 - INFO - 💾 RSS源 412: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:02,371 - INFO - 📡 處理源: Cairo-contracts
2025-08-26 19:03:03,630 - INFO - 📦 RSS源未修改 (304): https://github.com/OpenZeppelin/cairo-contracts/releases.atom
2025-08-26 19:03:03,635 - INFO - 💾 RSS源 413: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:04,642 - INFO - 📡 處理源: Cairo-lang
2025-08-26 19:03:05,144 - INFO - 📦 RSS源未修改 (304): https://github.com/starkware-libs/cairo-lang/releases.atom
2025-08-26 19:03:05,148 - INFO - 💾 RSS源 414: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:06,150 - INFO - 📡 處理源: Cape by Espresso
2025-08-26 19:03:06,895 - INFO - 📦 RSS源未修改 (304): https://github.com/EspressoSystems/cape/releases.atom
2025-08-26 19:03:06,899 - INFO - 💾 RSS源 415: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:07,904 - INFO - 📡 處理源: Cardano-node
2025-08-26 19:03:10,739 - INFO - 📡 處理源: Celo-blockchain
2025-08-26 19:03:12,006 - INFO - 📦 RSS源未修改 (304): https://github.com/celo-org/celo-blockchain/releases.atom
2025-08-26 19:03:12,010 - INFO - 💾 RSS源 417: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:13,016 - INFO - 📡 處理源: ceno-browser
2025-08-26 19:03:14,156 - INFO - 📦 RSS源未修改 (304): https://github.com/censorship-no/ceno-browser/releases.atom
2025-08-26 19:03:14,160 - INFO - 💾 RSS源 418: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:15,166 - INFO - 📡 處理源: Chia-blockchain
2025-08-26 19:03:15,895 - INFO - 📦 RSS源未修改 (304): https://github.com/Chia-Network/chia-blockchain/releases.atom
2025-08-26 19:03:15,899 - INFO - 💾 RSS源 419: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:16,907 - INFO - 📡 處理源: ckb
2025-08-26 19:03:17,954 - INFO - 📦 RSS源未修改 (304): https://github.com/nervosnetwork/ckb/releases.atom
2025-08-26 19:03:17,957 - INFO - 💾 RSS源 420: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:18,964 - INFO - 📡 處理源: clr.fund
2025-08-26 19:03:19,659 - INFO - 📦 RSS源未修改 (304): https://github.com/clrfund/monorepo/releases.atom
2025-08-26 19:03:19,662 - INFO - 💾 RSS源 421: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:20,669 - INFO - 📡 處理源: Cosmos-sdk
2025-08-26 19:03:21,328 - INFO - 📦 RSS源未修改 (304): https://github.com/cosmos/cosmos-sdk/releases.atom
2025-08-26 19:03:21,332 - INFO - 💾 RSS源 422: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:22,339 - INFO - 📡 處理源: council by Element
2025-08-26 19:03:24,432 - INFO - 📡 處理源: COWswap
2025-08-26 19:03:25,129 - INFO - 📦 RSS源未修改 (304): https://github.com/gnosis/cowswap/releases.atom
2025-08-26 19:03:25,135 - INFO - 💾 RSS源 424: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:26,139 - INFO - 📡 處理源: Daedalus
2025-08-26 19:03:26,703 - INFO - 📦 RSS源未修改 (304): https://github.com/input-output-hk/daedalus/releases.atom
2025-08-26 19:03:26,709 - INFO - 💾 RSS源 425: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:27,717 - INFO - 📡 處理源: Eclair
2025-08-26 19:03:28,390 - INFO - 📦 RSS源未修改 (304): https://github.com/ACINQ/eclair/releases.atom
2025-08-26 19:03:28,393 - INFO - 💾 RSS源 426: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:29,396 - INFO - 📡 處理源: EEA L2
2025-08-26 19:03:31,271 - INFO - 📡 處理源: Erigon
2025-08-26 19:03:32,563 - INFO - 📦 RSS源未修改 (304): https://github.com/ledgerwatch/erigon/releases.atom
2025-08-26 19:03:32,567 - INFO - 💾 RSS源 428: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:33,572 - INFO - 📡 處理源: Facebook Winterfell
2025-08-26 19:03:34,626 - INFO - 📦 RSS源未修改 (304): https://github.com/novifinancial/winterfell/releases.atom
2025-08-26 19:03:34,630 - INFO - 💾 RSS源 429: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:35,636 - INFO - 📡 處理源: forta-node
2025-08-26 19:03:36,376 - INFO - 📦 RSS源未修改 (304): https://github.com/forta-network/forta-node/releases.atom
2025-08-26 19:03:36,380 - INFO - 💾 RSS源 430: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:37,388 - INFO - 📡 處理源: Frame wallet
2025-08-26 19:03:38,247 - INFO - 📦 RSS源未修改 (304): https://github.com/floating/frame/releases.atom
2025-08-26 19:03:38,251 - INFO - 💾 RSS源 431: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:39,254 - INFO - 📡 處理源: Fuel-core
2025-08-26 19:03:40,068 - INFO - 📦 RSS源未修改 (304): https://github.com/FuelLabs/fuel-core/releases.atom
2025-08-26 19:03:40,072 - INFO - 💾 RSS源 432: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:41,074 - INFO - 📡 處理源: Gitcoin web
2025-08-26 19:03:41,805 - INFO - 📦 RSS源未修改 (304): https://github.com/gitcoinco/web/releases.atom
2025-08-26 19:03:41,809 - INFO - 💾 RSS源 433: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:42,817 - INFO - 📡 處理源: go-ethereum
2025-08-26 19:03:43,543 - INFO - 📦 RSS源未修改 (304): https://github.com/ethereum/go-ethereum/releases.atom
2025-08-26 19:03:43,546 - INFO - 💾 RSS源 434: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:44,552 - INFO - 📡 處理源: go-ipfs
2025-08-26 19:03:47,820 - INFO - 📡 處理源: go-spacemesh
2025-08-26 19:03:48,460 - INFO - 📦 RSS源未修改 (304): https://github.com/spacemeshos/go-spacemesh/releases.atom
2025-08-26 19:03:48,464 - INFO - 💾 RSS源 436: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:49,472 - INFO - 📡 處理源: green_ios
2025-08-26 19:03:50,100 - INFO - 📦 RSS源未修改 (304): https://github.com/Blockstream/green_ios/releases.atom
2025-08-26 19:03:50,104 - INFO - 💾 RSS源 437: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:51,111 - INFO - 📡 處理源: Grin
2025-08-26 19:03:51,840 - INFO - 📦 RSS源未修改 (304): https://github.com/mimblewimble/grin/releases.atom
2025-08-26 19:03:51,844 - INFO - 💾 RSS源 438: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:52,849 - INFO - 📡 處理源: hubble-contracts
2025-08-26 19:03:53,681 - INFO - 📦 RSS源未修改 (304): https://github.com/thehubbleproject/hubble-contracts/releases.atom
2025-08-26 19:03:53,684 - INFO - 💾 RSS源 439: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:54,691 - INFO - 📡 處理源: Huff (Low level language for EVM)
2025-08-26 19:03:56,153 - INFO - 📡 處理源: ibc-go
2025-08-26 19:03:56,754 - INFO - 📦 RSS源未修改 (304): https://github.com/cosmos/ibc-go/releases.atom
2025-08-26 19:03:56,759 - INFO - 💾 RSS源 441: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:57,766 - INFO - 📡 處理源: js-ceramic
2025-08-26 19:03:58,598 - INFO - 📦 RSS源未修改 (304): https://github.com/ceramicnetwork/js-ceramic/releases.atom
2025-08-26 19:03:58,601 - INFO - 💾 RSS源 442: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:03:59,609 - INFO - 📡 處理源: juvix
2025-08-26 19:04:00,543 - INFO - 📦 RSS源未修改 (304): https://github.com/anoma/juvix/releases.atom
2025-08-26 19:04:00,547 - INFO - 💾 RSS源 443: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:01,554 - INFO - 📡 處理源: kepler
2025-08-26 19:04:02,181 - INFO - 📦 RSS源未修改 (304): https://github.com/spruceid/kepler/releases.atom
2025-08-26 19:04:02,186 - INFO - 💾 RSS源 444: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:03,192 - INFO - 📡 處理源: Kryptology
2025-08-26 19:04:03,706 - INFO - 📦 RSS源未修改 (304): https://github.com/coinbase/kryptology/commits/master.atom
2025-08-26 19:04:03,709 - INFO - 💾 RSS源 445: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:04,715 - INFO - 📡 處理源: KYVE
2025-08-26 19:04:05,458 - INFO - 📦 RSS源未修改 (304): https://github.com/KYVENetwork/chain/releases.atom
2025-08-26 19:04:05,462 - INFO - 💾 RSS源 446: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:06,469 - INFO - 📡 處理源: Ledger-live-desktop
2025-08-26 19:04:07,035 - INFO - 📦 RSS源未修改 (304): https://github.com/LedgerHQ/ledger-live-desktop/releases.atom
2025-08-26 19:04:07,040 - INFO - 💾 RSS源 447: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:08,047 - INFO - 📡 處理源: Lighthouse
2025-08-26 19:04:09,964 - INFO - 📦 RSS源未修改 (304): https://github.com/sigp/lighthouse/releases.atom
2025-08-26 19:04:09,968 - INFO - 💾 RSS源 448: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:10,971 - INFO - 📡 處理源: Lightning
2025-08-26 19:04:11,588 - INFO - 📦 RSS源未修改 (304): https://github.com/ElementsProject/lightning/releases.atom
2025-08-26 19:04:11,593 - INFO - 💾 RSS源 449: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:12,600 - INFO - 📡 處理源: lnd
2025-08-26 19:04:13,349 - INFO - 📦 RSS源未修改 (304): https://github.com/lightningnetwork/lnd/releases.atom
2025-08-26 19:04:13,354 - INFO - 💾 RSS源 450: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:13,355 - INFO - 📊 進度: 450/611 (73.6%) - 新文章: 25
2025-08-26 19:04:13,355 - INFO - 🔍 去重效果: 檢查 2420 篇，跳過重複 2395 篇，去重率 99.0%
2025-08-26 19:04:14,360 - INFO - 📡 處理源: Lodestar
2025-08-26 19:04:15,471 - INFO - 📦 RSS源未修改 (304): https://github.com/ChainSafe/lodestar/releases.atom
2025-08-26 19:04:15,475 - INFO - 💾 RSS源 451: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:16,482 - INFO - 📡 處理源: Loop
2025-08-26 19:04:17,132 - INFO - 📦 RSS源未修改 (304): https://github.com/lightninglabs/loop/releases.atom
2025-08-26 19:04:17,136 - INFO - 💾 RSS源 452: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:18,139 - INFO - 📡 處理源: Maskbook
2025-08-26 19:04:18,976 - INFO - 📦 RSS源未修改 (304): https://github.com/DimensionDev/Maskbook/releases.atom
2025-08-26 19:04:18,981 - INFO - 💾 RSS源 453: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:19,988 - INFO - 📡 處理源: Metamask-mobile
2025-08-26 19:04:21,300 - INFO - 📦 RSS源未修改 (304): https://github.com/MetaMask/metamask-mobile/releases.atom
2025-08-26 19:04:21,304 - INFO - 💾 RSS源 454: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:22,311 - INFO - 📡 處理源: MEV-geth
2025-08-26 19:04:23,070 - INFO - 📦 RSS源未修改 (304): https://github.com/flashbots/mev-geth/releases.atom
2025-08-26 19:04:23,075 - INFO - 💾 RSS源 455: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:24,080 - INFO - 📡 處理源: Monero
2025-08-26 19:04:24,811 - INFO - 📦 RSS源未修改 (304): https://github.com/monero-project/monero/releases.atom
2025-08-26 19:04:24,815 - INFO - 💾 RSS源 456: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:25,821 - INFO - 📡 處理源: Mysterium
2025-08-26 19:04:26,755 - INFO - 📦 RSS源未修改 (304): https://github.com/MysteriumNetwork/node/releases.atom
2025-08-26 19:04:26,760 - INFO - 💾 RSS源 457: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:27,767 - INFO - 📡 處理源: NEAR Core
2025-08-26 19:04:28,396 - INFO - 📦 RSS源未修改 (304): https://github.com/near/nearcore/releases.atom
2025-08-26 19:04:28,400 - INFO - 💾 RSS源 458: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:29,407 - INFO - 📡 處理源: Nethermind
2025-08-26 19:04:31,912 - INFO - 📡 處理源: Nimbus-eth1
2025-08-26 19:04:32,420 - INFO - 📦 RSS源未修改 (304): https://github.com/status-im/nimbus-eth1/releases.atom
2025-08-26 19:04:32,425 - INFO - 💾 RSS源 460: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:33,433 - INFO - 📡 處理源: Nimbus-eth2
2025-08-26 19:04:34,209 - INFO - 📦 RSS源未修改 (304): https://github.com/status-im/nimbus-eth2/releases.atom
2025-08-26 19:04:34,214 - INFO - 💾 RSS源 461: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:35,221 - INFO - 📡 處理源: NXTP
2025-08-26 19:04:36,355 - INFO - 📦 RSS源未修改 (304): https://github.com/connext/nxtp/releases.atom
2025-08-26 19:04:36,359 - INFO - 💾 RSS源 462: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:37,365 - INFO - 📡 處理源: NYM
2025-08-26 19:04:37,994 - INFO - 📦 RSS源未修改 (304): https://github.com/nymtech/nym/releases.atom
2025-08-26 19:04:37,999 - INFO - 💾 RSS源 463: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:39,004 - INFO - 📡 處理源: Oasis-core
2025-08-26 19:04:39,560 - INFO - 📦 RSS源未修改 (304): https://github.com/oasisprotocol/oasis-core/releases.atom
2025-08-26 19:04:39,564 - INFO - 💾 RSS源 464: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:40,570 - INFO - 📡 處理源: OpenEthereum
2025-08-26 19:04:41,431 - INFO - 📦 RSS源未修改 (304): https://github.com/openethereum/openethereum/releases.atom
2025-08-26 19:04:41,436 - INFO - 💾 RSS源 465: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:42,443 - INFO - 📡 處理源: Openzeppelin-contracts
2025-08-26 19:04:43,243 - INFO - 📦 RSS源未修改 (304): https://github.com/OpenZeppelin/openzeppelin-contracts/releases.atom
2025-08-26 19:04:43,247 - INFO - 💾 RSS源 466: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:44,254 - INFO - 📡 處理源: Opera Desktop
2025-08-26 19:04:45,699 - INFO - 📦 RSS源未修改 (304): https://blogs.opera.com/desktop/feed/
2025-08-26 19:04:45,703 - INFO - 💾 RSS源 467: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:46,710 - INFO - 📡 處理源: Opera Mobile
2025-08-26 19:04:47,951 - INFO - 📦 RSS源未修改 (304): https://blogs.opera.com/mobile/feed/
2025-08-26 19:04:47,956 - INFO - 💾 RSS源 468: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:48,958 - INFO - 📡 處理源: Otterscan
2025-08-26 19:04:50,453 - INFO - 📡 處理源: Phoenix
2025-08-26 19:04:51,075 - INFO - 📦 RSS源未修改 (304): https://github.com/ACINQ/phoenix/releases.atom
2025-08-26 19:04:51,079 - INFO - 💾 RSS源 470: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:52,086 - INFO - 📡 處理源: PlatON-Go
2025-08-26 19:04:52,757 - INFO - 📦 RSS源未修改 (304): https://github.com/PlatONnetwork/PlatON-Go/releases.atom
2025-08-26 19:04:52,762 - INFO - 💾 RSS源 471: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:53,768 - INFO - 📡 處理源: Pocket-core
2025-08-26 19:04:54,590 - INFO - 📦 RSS源未修改 (304): https://github.com/pokt-network/pocket-core/releases.atom
2025-08-26 19:04:54,595 - INFO - 💾 RSS源 472: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:55,603 - INFO - 📡 處理源: Polkadot
2025-08-26 19:04:56,249 - INFO - 📦 RSS源未修改 (304): https://github.com/paritytech/polkadot/releases.atom
2025-08-26 19:04:56,253 - INFO - 💾 RSS源 473: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:57,258 - INFO - 📡 處理源: prysm
2025-08-26 19:04:58,511 - INFO - 📦 RSS源未修改 (304): https://github.com/prysmaticlabs/prysm/releases.atom
2025-08-26 19:04:58,515 - INFO - 💾 RSS源 474: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:04:59,523 - INFO - 📡 處理源: Recent Commits to eth:master
2025-08-26 19:05:00,140 - INFO - 📦 RSS源未修改 (304): https://github.com/darkforest-eth/eth/commits/master.atom
2025-08-26 19:05:00,144 - INFO - 💾 RSS源 475: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:01,150 - INFO - 📡 處理源: Recent Commits to ferveo:master
2025-08-26 19:05:01,673 - WARNING - HTTP錯誤 404: https://github.com/anoma/ferveo/commits/master.atom
2025-08-26 19:05:01,674 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:05:01,674 - ERROR - ETag抓取最終失敗: https://github.com/anoma/ferveo/commits/master.atom - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:05:01,674 - WARNING - ETag抓取失敗，回退到傳統方式: https://github.com/anoma/ferveo/commits/master.atom
2025-08-26 19:05:02,290 - WARNING - RSS解析警告: https://github.com/anoma/ferveo/commits/master.atom - <unknown>:2:0: syntax error
2025-08-26 19:05:03,299 - INFO - 📡 處理源: Release notes from akula
2025-08-26 19:05:04,768 - INFO - 📡 處理源: Release notes from almonit-plugin
2025-08-26 19:05:05,375 - INFO - 📦 RSS源未修改 (304): https://github.com/almonit/almonit-plugin/releases.atom
2025-08-26 19:05:05,379 - INFO - 💾 RSS源 478: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:06,387 - INFO - 📡 處理源: Release notes from aptos-core
2025-08-26 19:05:07,515 - INFO - 📦 RSS源未修改 (304): https://github.com/aptos-labs/aptos-core/releases.atom
2025-08-26 19:05:07,519 - INFO - 💾 RSS源 479: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:08,526 - INFO - 📡 處理源: Release notes from argent-contracts
2025-08-26 19:05:09,355 - INFO - 📦 RSS源未修改 (304): https://github.com/argentlabs/argent-contracts/releases.atom
2025-08-26 19:05:09,359 - INFO - 💾 RSS源 480: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:10,367 - INFO - 📡 處理源: Release notes from baseline
2025-08-26 19:05:11,300 - INFO - 📦 RSS源未修改 (304): https://github.com/eea-oasis/baseline/releases.atom
2025-08-26 19:05:11,304 - INFO - 💾 RSS源 481: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:12,311 - INFO - 📡 處理源: Release notes from beaker
2025-08-26 19:05:12,837 - INFO - 📦 RSS源未修改 (304): https://github.com/beakerbrowser/beaker/releases.atom
2025-08-26 19:05:12,841 - INFO - 💾 RSS源 482: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:13,844 - INFO - 📡 處理源: Release notes from celestia-core
2025-08-26 19:05:14,686 - INFO - 📦 RSS源未修改 (304): https://github.com/celestiaorg/celestia-core/releases.atom
2025-08-26 19:05:14,690 - INFO - 💾 RSS源 483: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:15,698 - INFO - 📡 處理源: Release notes from consensus-specs
2025-08-26 19:05:17,151 - INFO - 📦 RSS源未修改 (304): https://github.com/ethereum/eth2.0-specs/releases.atom
2025-08-26 19:05:17,154 - INFO - 💾 RSS源 484: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:18,161 - INFO - 📡 處理源: Release notes from contracts
2025-08-26 19:05:18,982 - INFO - 📦 RSS源未修改 (304): https://github.com/hermeznetwork/contracts/releases.atom
2025-08-26 19:05:18,986 - INFO - 💾 RSS源 485: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:19,993 - INFO - 📡 處理源: Release notes from core
2025-08-26 19:05:21,029 - INFO - 📦 RSS源未修改 (304): https://github.com/aave/lens-protocol/releases.atom
2025-08-26 19:05:21,034 - INFO - 💾 RSS源 486: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:22,040 - INFO - 📡 處理源: Release notes from eclair-mobile
2025-08-26 19:05:23,076 - INFO - 📦 RSS源未修改 (304): https://github.com/ACINQ/eclair-wallet/releases.atom
2025-08-26 19:05:23,081 - INFO - 💾 RSS源 487: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:24,087 - INFO - 📡 處理源: Release notes from electrum
2025-08-26 19:05:24,715 - INFO - 📦 RSS源未修改 (304): https://github.com/spesmilo/electrum/releases.atom
2025-08-26 19:05:24,720 - INFO - 💾 RSS源 488: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:25,726 - INFO - 📡 處理源: Release notes from extension
2025-08-26 19:05:27,328 - INFO - 📦 RSS源未修改 (304): https://github.com/tallycash/tally-extension/releases.atom
2025-08-26 19:05:27,332 - INFO - 💾 RSS源 489: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:28,337 - INFO - 📡 處理源: Release notes from fe
2025-08-26 19:05:29,250 - INFO - 📦 RSS源未修改 (304): https://github.com/ethereum/fe/releases.atom
2025-08-26 19:05:29,255 - INFO - 💾 RSS源 490: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:30,261 - INFO - 📡 處理源: Release notes from green_qt
2025-08-26 19:05:30,863 - INFO - 📦 RSS源未修改 (304): https://github.com/Blockstream/green_qt/releases.atom
2025-08-26 19:05:30,867 - INFO - 💾 RSS源 491: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:31,871 - INFO - 📡 處理源: Release notes from hardhat
2025-08-26 19:05:33,009 - INFO - 📦 RSS源未修改 (304): https://github.com/nomiclabs/hardhat/releases.atom
2025-08-26 19:05:33,013 - INFO - 💾 RSS源 492: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:34,021 - INFO - 📡 處理源: Release notes from hummingbot
2025-08-26 19:05:34,646 - INFO - 📦 RSS源未修改 (304): https://github.com/CoinAlpha/hummingbot/releases.atom
2025-08-26 19:05:34,650 - INFO - 💾 RSS源 493: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:35,658 - INFO - 📡 處理源: Release notes from keep-core
2025-08-26 19:05:36,677 - INFO - 📦 RSS源未修改 (304): https://github.com/keep-network/keep-core/releases.atom
2025-08-26 19:05:36,681 - INFO - 💾 RSS源 494: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:37,688 - INFO - 📡 處理源: Release notes from metamask-extension
2025-08-26 19:05:38,431 - INFO - 📦 RSS源未修改 (304): https://github.com/MetaMask/metamask-extension/releases.atom
2025-08-26 19:05:38,436 - INFO - 💾 RSS源 495: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:39,442 - INFO - 📡 處理源: Release notes from miden
2025-08-26 19:05:40,587 - INFO - 📦 RSS源未修改 (304): https://github.com/maticnetwork/miden/releases.atom
2025-08-26 19:05:40,592 - INFO - 💾 RSS源 496: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:41,598 - INFO - 📡 處理源: Release notes from mina
2025-08-26 19:05:43,927 - INFO - 📦 RSS源未修改 (304): https://github.com/MinaProtocol/mina/releases.atom
2025-08-26 19:05:43,932 - INFO - 💾 RSS源 497: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:44,937 - INFO - 📡 處理源: Release notes from mobilecoin
2025-08-26 19:05:45,635 - INFO - 📦 RSS源未修改 (304): https://github.com/mobilecoinfoundation/mobilecoin/releases.atom
2025-08-26 19:05:45,641 - INFO - 💾 RSS源 498: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:46,648 - INFO - 📡 處理源: Release notes from motoko
2025-08-26 19:05:47,451 - INFO - 📦 RSS源未修改 (304): https://github.com/dfinity/motoko/releases.atom
2025-08-26 19:05:47,455 - INFO - 💾 RSS源 499: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:48,462 - INFO - 📡 處理源: Release notes from MyCrypto
2025-08-26 19:05:48,958 - INFO - 📦 RSS源未修改 (304): https://github.com/MyCryptoHQ/MyCrypto/releases.atom
2025-08-26 19:05:48,962 - INFO - 💾 RSS源 500: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:48,964 - INFO - 📊 進度: 500/611 (81.8%) - 新文章: 25
2025-08-26 19:05:48,967 - INFO - 📦 ETag效果: 節省 137 次請求，6.5MB 帶寬
2025-08-26 19:05:48,967 - INFO - 🔍 去重效果: 檢查 2430 篇，跳過重複 2405 篇，去重率 99.0%
2025-08-26 19:05:49,973 - INFO - 📡 處理源: Release notes from MyEtherWallet
2025-08-26 19:05:50,723 - INFO - 📦 RSS源未修改 (304): https://github.com/MyEtherWallet/MyEtherWallet/releases.atom
2025-08-26 19:05:50,727 - INFO - 💾 RSS源 501: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:51,734 - INFO - 📡 處理源: Release notes from nightfall_3
2025-08-26 19:05:52,671 - INFO - 📦 RSS源未修改 (304): https://github.com/EYBlockchain/nightfall_3/releases.atom
2025-08-26 19:05:52,675 - INFO - 💾 RSS源 502: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:53,681 - INFO - 📡 處理源: Release notes from Planet
2025-08-26 19:05:54,204 - INFO - 📦 RSS源未修改 (304): https://github.com/Planetable/Planet/releases.atom
2025-08-26 19:05:54,208 - INFO - 💾 RSS源 503: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:55,215 - INFO - 📡 處理源: Release notes from protocol-monorepo
2025-08-26 19:05:56,251 - INFO - 📦 RSS源未修改 (304): https://github.com/superfluid-finance/protocol-monorepo/releases.atom
2025-08-26 19:05:56,255 - INFO - 💾 RSS源 504: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:57,263 - INFO - 📡 處理源: Release notes from rust-lightning
2025-08-26 19:05:58,403 - INFO - 📦 RSS源未修改 (304): https://github.com/rust-bitcoin/rust-lightning/releases.atom
2025-08-26 19:05:58,407 - INFO - 💾 RSS源 505: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:05:59,413 - INFO - 📡 處理源: Release notes from safe-contracts
2025-08-26 19:06:00,554 - INFO - 📦 RSS源未修改 (304): https://github.com/gnosis/safe-contracts/releases.atom
2025-08-26 19:06:00,559 - INFO - 💾 RSS源 506: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:01,564 - INFO - 📡 處理源: Release notes from safe-ios
2025-08-26 19:06:02,631 - INFO - 📦 RSS源未修改 (304): https://github.com/gnosis/safe-ios/releases.atom
2025-08-26 19:06:02,635 - INFO - 💾 RSS源 507: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:03,642 - INFO - 📡 處理源: Release notes from safe-react
2025-08-26 19:06:04,754 - INFO - 📦 RSS源未修改 (304): https://github.com/gnosis/safe-react/releases.atom
2025-08-26 19:06:04,758 - INFO - 💾 RSS源 508: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:05,764 - INFO - 📡 處理源: Release notes from siwe
2025-08-26 19:06:06,392 - INFO - 📦 RSS源未修改 (304): https://github.com/spruceid/siwe/releases.atom
2025-08-26 19:06:06,397 - INFO - 💾 RSS源 509: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:07,403 - INFO - 📡 處理源: Release notes from snarkVM
2025-08-26 19:06:07,839 - WARNING - HTTP錯誤 404: https://github.com/AleoHQ/snarkVM/releases.atom
2025-08-26 19:06:07,840 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:06:07,840 - ERROR - ETag抓取最終失敗: https://github.com/AleoHQ/snarkVM/releases.atom - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:06:07,840 - WARNING - ETag抓取失敗，回退到傳統方式: https://github.com/AleoHQ/snarkVM/releases.atom
2025-08-26 19:06:08,290 - WARNING - RSS解析警告: https://github.com/AleoHQ/snarkVM/releases.atom - <unknown>:2:0: syntax error
2025-08-26 19:06:09,296 - INFO - 📡 處理源: Release notes from sparrow
2025-08-26 19:06:09,976 - INFO - 📦 RSS源未修改 (304): https://github.com/sparrowwallet/sparrow/releases.atom
2025-08-26 19:06:09,980 - INFO - 💾 RSS源 511: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:10,986 - INFO - 📡 處理源: Release notes from specter-desktop
2025-08-26 19:06:11,832 - INFO - 📦 RSS源未修改 (304): https://github.com/cryptoadvance/specter-desktop/releases.atom
2025-08-26 19:06:11,836 - INFO - 💾 RSS源 512: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:12,843 - INFO - 📡 處理源: Release notes from synthetix
2025-08-26 19:06:13,560 - INFO - 📦 RSS源未修改 (304): https://github.com/Synthetixio/synthetix/releases.atom
2025-08-26 19:06:13,565 - INFO - 💾 RSS源 513: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:14,569 - INFO - 📡 處理源: Release notes from venus
2025-08-26 19:06:15,693 - INFO - 📦 RSS源未修改 (304): https://github.com/filecoin-project/go-filecoin/releases.atom
2025-08-26 19:06:15,698 - INFO - 💾 RSS源 514: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:16,705 - INFO - 📡 處理源: Release notes from wallet
2025-08-26 19:06:17,450 - INFO - 📦 RSS源未修改 (304): https://github.com/liquality/wallet/releases.atom
2025-08-26 19:06:17,455 - INFO - 💾 RSS源 515: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:18,462 - INFO - 📡 處理源: Release notes from WalletWasabi
2025-08-26 19:06:20,587 - INFO - 📦 RSS源未修改 (304): https://github.com/zkSNACKs/WalletWasabi/releases.atom
2025-08-26 19:06:20,592 - INFO - 💾 RSS源 516: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:21,599 - INFO - 📡 處理源: Release notes from zcash-ios-wallet
2025-08-26 19:06:22,059 - WARNING - HTTP錯誤 404: https://github.com/zcash/zcash-ios-wallet/releases.atom
2025-08-26 19:06:22,060 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:06:22,060 - ERROR - ETag抓取最終失敗: https://github.com/zcash/zcash-ios-wallet/releases.atom - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:06:22,060 - WARNING - ETag抓取失敗，回退到傳統方式: https://github.com/zcash/zcash-ios-wallet/releases.atom
2025-08-26 19:06:22,514 - WARNING - RSS解析警告: https://github.com/zcash/zcash-ios-wallet/releases.atom - <unknown>:2:0: syntax error
2025-08-26 19:06:23,520 - INFO - 📡 處理源: Release notes from zebra
2025-08-26 19:06:24,820 - INFO - 📦 RSS源未修改 (304): https://github.com/ZcashFoundation/zebra/releases.atom
2025-08-26 19:06:24,824 - INFO - 💾 RSS源 518: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:25,829 - INFO - 📡 處理源: Release notes from zkevm-circuits
2025-08-26 19:06:27,179 - INFO - 📦 RSS源未修改 (304): https://github.com/appliedzkp/zkevm-circuits/releases.atom
2025-08-26 19:06:27,183 - INFO - 💾 RSS源 519: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:28,189 - INFO - 📡 處理源: Release notes from zodiac
2025-08-26 19:06:29,284 - INFO - 📦 RSS源未修改 (304): https://github.com/gnosis/zodiac/releases.atom
2025-08-26 19:06:29,288 - INFO - 💾 RSS源 520: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:30,295 - INFO - 📡 處理源: Remix-desktop
2025-08-26 19:06:30,873 - INFO - 📦 RSS源未修改 (304): https://github.com/ethereum/remix-desktop/releases.atom
2025-08-26 19:06:30,877 - INFO - 💾 RSS源 521: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:31,884 - INFO - 📡 處理源: risc0
2025-08-26 19:06:32,504 - INFO - 📦 RSS源未修改 (304): https://github.com/risc0/risc0/releases.atom
2025-08-26 19:06:32,508 - INFO - 💾 RSS源 522: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:33,515 - INFO - 📡 處理源: Rosetta-specifications
2025-08-26 19:06:34,625 - INFO - 📦 RSS源未修改 (304): https://github.com/coinbase/rosetta-specifications/releases.atom
2025-08-26 19:06:34,632 - INFO - 💾 RSS源 523: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:35,639 - INFO - 📡 處理源: Rotki
2025-08-26 19:06:38,188 - INFO - 📡 處理源: RSS Aggregator for Web3
2025-08-26 19:06:38,619 - INFO - 📦 RSS源未修改 (304): https://github.com/chainfeeds/RSSAggregatorforWeb3/releases.atom
2025-08-26 19:06:38,624 - INFO - 💾 RSS源 525: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:39,630 - INFO - 📡 處理源: Seaport from Opensea
2025-08-26 19:06:40,184 - INFO - 📦 RSS源未修改 (304): https://github.com/ProjectOpenSea/seaport/releases.atom
2025-08-26 19:06:40,188 - INFO - 💾 RSS源 526: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:41,196 - INFO - 📡 處理源: Secret Network
2025-08-26 19:06:41,822 - INFO - 📦 RSS源未修改 (304): https://github.com/scrtlabs/SecretNetwork/releases.atom
2025-08-26 19:06:41,826 - INFO - 💾 RSS源 527: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:42,833 - INFO - 📡 處理源: semaphore
2025-08-26 19:06:43,565 - INFO - 📦 RSS源未修改 (304): https://github.com/semaphore-protocol/semaphore/releases.atom
2025-08-26 19:06:43,569 - INFO - 💾 RSS源 528: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:44,574 - INFO - 📡 處理源: snarkOS by Aleo
2025-08-26 19:06:45,007 - WARNING - HTTP錯誤 404: https://github.com/AleoHQ/snarkOS/releases.atom
2025-08-26 19:06:45,008 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:06:45,008 - ERROR - ETag抓取最終失敗: https://github.com/AleoHQ/snarkOS/releases.atom - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:06:45,008 - WARNING - ETag抓取失敗，回退到傳統方式: https://github.com/AleoHQ/snarkOS/releases.atom
2025-08-26 19:06:45,467 - WARNING - RSS解析警告: https://github.com/AleoHQ/snarkOS/releases.atom - <unknown>:2:0: syntax error
2025-08-26 19:06:46,473 - INFO - 📡 處理源: Solana
2025-08-26 19:06:47,340 - INFO - 📦 RSS源未修改 (304): https://github.com/solana-labs/solana/releases.atom
2025-08-26 19:06:47,344 - INFO - 💾 RSS源 530: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:48,350 - INFO - 📡 處理源: Solidity
2025-08-26 19:06:48,995 - INFO - 📦 RSS源未修改 (304): https://github.com/ethereum/solidity/releases.atom
2025-08-26 19:06:48,999 - INFO - 💾 RSS源 531: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:50,004 - INFO - 📡 處理源: StarkEx-contracts
2025-08-26 19:06:50,630 - INFO - 📦 RSS源未修改 (304): https://github.com/starkware-libs/starkex-contracts/releases.atom
2025-08-26 19:06:50,635 - INFO - 💾 RSS源 532: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:51,642 - INFO - 📡 處理源: Status-desktop
2025-08-26 19:06:52,164 - INFO - 📦 RSS源未修改 (304): https://github.com/status-im/status-desktop/releases.atom
2025-08-26 19:06:52,168 - INFO - 💾 RSS源 533: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:53,175 - INFO - 📡 處理源: Status-react
2025-08-26 19:06:54,733 - INFO - 📦 RSS源未修改 (304): https://github.com/status-im/status-react/releases.atom
2025-08-26 19:06:54,737 - INFO - 💾 RSS源 534: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:55,744 - INFO - 📡 處理源: Substrate
2025-08-26 19:06:56,467 - INFO - 📦 RSS源未修改 (304): https://github.com/paritytech/substrate/releases.atom
2025-08-26 19:06:56,471 - INFO - 💾 RSS源 535: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:06:57,477 - INFO - 📡 處理源: Sui
2025-08-26 19:06:58,592 - INFO - ✅ Sui: 新增 2 篇文章
2025-08-26 19:06:59,597 - INFO - 📡 處理源: Swarm Desktop
2025-08-26 19:07:00,767 - INFO - 📦 RSS源未修改 (304): https://github.com/ethersphere/bee-desktop/releases.atom
2025-08-26 19:07:00,771 - INFO - 💾 RSS源 537: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:01,776 - INFO - 📡 處理源: Sway by Fuel
2025-08-26 19:07:02,454 - INFO - 📦 RSS源未修改 (304): https://github.com/FuelLabs/sway/releases.atom
2025-08-26 19:07:02,458 - INFO - 💾 RSS源 538: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:03,465 - INFO - 📡 處理源: Tags from radicle-upstream
2025-08-26 19:07:03,967 - INFO - 📦 RSS源未修改 (304): https://github.com/radicle-dev/radicle-upstream/tags.atom
2025-08-26 19:07:03,971 - INFO - 💾 RSS源 539: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:04,978 - INFO - 📡 處理源: Tags from tor
2025-08-26 19:07:05,579 - INFO - 📦 RSS源未修改 (304): https://github.com/torproject/tor/tags.atom
2025-08-26 19:07:05,584 - INFO - 💾 RSS源 540: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:06,591 - INFO - 📡 處理源: Trueblocks-core
2025-08-26 19:07:07,319 - INFO - 📦 RSS源未修改 (304): https://github.com/TrueBlocks/trueblocks-core/releases.atom
2025-08-26 19:07:07,322 - INFO - 💾 RSS源 541: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:08,328 - INFO - 📡 處理源: Trust wallet core
2025-08-26 19:07:09,061 - INFO - 📦 RSS源未修改 (304): https://github.com/trustwallet/wallet-core/releases.atom
2025-08-26 19:07:09,065 - INFO - 💾 RSS源 542: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:10,069 - INFO - 📡 處理源: umbrel
2025-08-26 19:07:11,866 - INFO - 📡 處理源: Walletconnect
2025-08-26 19:07:12,543 - INFO - 📦 RSS源未修改 (304): https://github.com/WalletConnect/walletconnect-monorepo/releases.atom
2025-08-26 19:07:12,547 - INFO - 💾 RSS源 544: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:13,552 - INFO - 📡 處理源: Zap-desktop
2025-08-26 19:07:14,180 - INFO - 📦 RSS源未修改 (304): https://github.com/LN-Zap/zap-desktop/releases.atom
2025-08-26 19:07:14,184 - INFO - 💾 RSS源 545: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:15,191 - INFO - 📡 處理源: ZCash
2025-08-26 19:07:15,726 - INFO - 📦 RSS源未修改 (304): https://github.com/zcash/zcash/releases.atom
2025-08-26 19:07:15,730 - INFO - 💾 RSS源 546: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:16,738 - INFO - 📡 處理源: Zeus
2025-08-26 19:07:18,975 - INFO - 📡 處理源: zkopru
2025-08-26 19:07:19,956 - INFO - 📦 RSS源未修改 (304): https://github.com/zkopru-network/zkopru/releases.atom
2025-08-26 19:07:19,960 - INFO - 💾 RSS源 548: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:20,967 - INFO - 📡 處理源: zkSync
2025-08-26 19:07:21,552 - INFO - 📦 RSS源未修改 (304): https://github.com/matter-labs/zksync/releases.atom
2025-08-26 19:07:21,556 - INFO - 💾 RSS源 549: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:22,562 - INFO - 📡 處理源: 0xB10C's Blog: German Bitcoin freelance developer on 0xB10C's Blog
2025-08-26 19:07:24,002 - INFO - 📦 RSS源未修改 (304): https://b10c.me/feed.xml
2025-08-26 19:07:24,006 - INFO - 💾 RSS源 550: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:24,008 - INFO - 📊 進度: 550/611 (90.0%) - 新文章: 27
2025-08-26 19:07:24,008 - INFO - 🔍 去重效果: 檢查 2470 篇，跳過重複 2443 篇，去重率 98.9%
2025-08-26 19:07:25,013 - INFO - 📡 處理源: a16z Crypto
2025-08-26 19:07:25,948 - WARNING - HTTP錯誤 404: https://a16z.com/category/blockchain-cryptocurrencies/feed/
2025-08-26 19:07:25,948 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:07:25,948 - ERROR - ETag抓取最終失敗: https://a16z.com/category/blockchain-cryptocurrencies/feed/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:07:25,949 - WARNING - ETag抓取失敗，回退到傳統方式: https://a16z.com/category/blockchain-cryptocurrencies/feed/
2025-08-26 19:07:27,166 - WARNING - RSS解析警告: https://a16z.com/category/blockchain-cryptocurrencies/feed/ - <unknown>:3:44: not well-formed (invalid token)
2025-08-26 19:07:28,173 - INFO - 📡 處理源: Alex Beckett
2025-08-26 19:07:28,647 - INFO - 📦 RSS源未修改 (304): https://www.alexbeckett.xyz/rss/
2025-08-26 19:07:28,651 - INFO - 💾 RSS源 552: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:29,657 - INFO - 📡 處理源: AlfaBlok
2025-08-26 19:07:31,336 - INFO - 📡 處理源: bitcoin-dev blog
2025-08-26 19:07:34,718 - INFO - 📡 處理源: BTC Study (Chinese)
2025-08-26 19:07:36,847 - INFO - 📡 處理源: Chainalysis
2025-08-26 19:07:38,803 - INFO - 📡 處理源: Cobie
2025-08-26 19:07:40,430 - INFO - 📡 處理源: Collider Ventures - Medium
2025-08-26 19:07:42,033 - INFO - 📡 處理源: Crypto Punks - Medium
2025-08-26 19:07:43,861 - INFO - 📡 處理源: Cypherpunk Cogitations
2025-08-26 19:07:48,546 - INFO - 📡 處理源: Dan Finlay
2025-08-26 19:07:48,739 - WARNING - HTTP錯誤 403: https://mirror.xyz/0x55e2780588aa5000F464f700D2676fD0a22Ee160/feed/atom
2025-08-26 19:07:48,739 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 403: Forbidden
2025-08-26 19:07:48,739 - ERROR - ETag抓取最終失敗: https://mirror.xyz/0x55e2780588aa5000F464f700D2676fD0a22Ee160/feed/atom - 不可重試錯誤: HTTP Error 403: Forbidden
2025-08-26 19:07:48,740 - WARNING - ETag抓取失敗，回退到傳統方式: https://mirror.xyz/0x55e2780588aa5000F464f700D2676fD0a22Ee160/feed/atom
2025-08-26 19:07:48,951 - WARNING - RSS解析警告: https://mirror.xyz/0x55e2780588aa5000F464f700D2676fD0a22Ee160/feed/atom - <unknown>:2:0: syntax error
2025-08-26 19:07:49,965 - INFO - 📡 處理源: Dankrad Feist
2025-08-26 19:07:50,633 - INFO - 📦 RSS源未修改 (304): https://dankradfeist.de/feed.xml
2025-08-26 19:07:50,637 - INFO - 💾 RSS源 562: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:07:51,646 - INFO - 📡 處理源: Dragonfly Research - Medium
2025-08-26 19:07:53,310 - INFO - 📡 處理源: Electric Capital - Medium
2025-08-26 19:07:54,977 - INFO - 📡 處理源: Elliptic Blog
2025-08-26 19:07:56,538 - INFO - 📡 處理源: Fabric Ventures - Medium
2025-08-26 19:07:58,302 - INFO - 📡 處理源: freeyao (Chinese)
2025-08-26 19:07:58,513 - WARNING - HTTP錯誤 403: https://mirror.xyz/0xbeC73ba0817403cd11C11bE891D671EA30443562/feed/atom
2025-08-26 19:07:58,513 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 403: Forbidden
2025-08-26 19:07:58,513 - ERROR - ETag抓取最終失敗: https://mirror.xyz/0xbeC73ba0817403cd11C11bE891D671EA30443562/feed/atom - 不可重試錯誤: HTTP Error 403: Forbidden
2025-08-26 19:07:58,513 - WARNING - ETag抓取失敗，回退到傳統方式: https://mirror.xyz/0xbeC73ba0817403cd11C11bE891D671EA30443562/feed/atom
2025-08-26 19:07:58,750 - WARNING - RSS解析警告: https://mirror.xyz/0xbeC73ba0817403cd11C11bE891D671EA30443562/feed/atom - <unknown>:2:0: syntax error
2025-08-26 19:07:59,756 - INFO - 📡 處理源: Fundamental Labs
2025-08-26 19:07:59,961 - WARNING - HTTP錯誤 403: https://mirror.xyz/fundamentalabs.eth/feed/atom
2025-08-26 19:07:59,961 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 403: Forbidden
2025-08-26 19:07:59,961 - ERROR - ETag抓取最終失敗: https://mirror.xyz/fundamentalabs.eth/feed/atom - 不可重試錯誤: HTTP Error 403: Forbidden
2025-08-26 19:07:59,962 - WARNING - ETag抓取失敗，回退到傳統方式: https://mirror.xyz/fundamentalabs.eth/feed/atom
2025-08-26 19:08:00,262 - WARNING - RSS解析警告: https://mirror.xyz/fundamentalabs.eth/feed/atom - <unknown>:2:0: syntax error
2025-08-26 19:08:01,267 - INFO - 📡 處理源: Gauntlet - Medium
2025-08-26 19:08:02,865 - INFO - 📡 處理源: GCR
2025-08-26 19:08:03,235 - WARNING - HTTP錯誤 404: https://globalcoinresearch.com/feed/
2025-08-26 19:08:03,236 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:08:03,236 - ERROR - ETag抓取最終失敗: https://globalcoinresearch.com/feed/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:08:03,236 - WARNING - ETag抓取失敗，回退到傳統方式: https://globalcoinresearch.com/feed/
2025-08-26 19:08:03,562 - WARNING - RSS解析警告: https://globalcoinresearch.com/feed/ - <unknown>:2:0: syntax error
2025-08-26 19:08:04,573 - INFO - 📡 處理源: Guoyu (Chinese)
2025-08-26 19:08:05,167 - WARNING - HTTP錯誤 429: http://guoyu.mirror.xyz/feed/atom
2025-08-26 19:08:05,167 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:08:05,171 - ERROR - ETag抓取最終失敗: http://guoyu.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:08:05,171 - WARNING - ETag抓取失敗，回退到傳統方式: http://guoyu.mirror.xyz/feed/atom
2025-08-26 19:08:05,707 - WARNING - RSS解析警告: http://guoyu.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 19:08:06,719 - INFO - 📡 處理源: Konrad S. Graf
2025-08-26 19:08:08,672 - INFO - 📡 處理源: Linda Xie
2025-08-26 19:08:09,041 - WARNING - HTTP錯誤 429: https://linda.mirror.xyz/feed/atom
2025-08-26 19:08:09,041 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:08:09,041 - ERROR - ETag抓取最終失敗: https://linda.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:08:09,041 - WARNING - ETag抓取失敗，回退到傳統方式: https://linda.mirror.xyz/feed/atom
2025-08-26 19:08:09,301 - WARNING - RSS解析警告: https://linda.mirror.xyz/feed/atom - <unknown>:2:39: not well-formed (invalid token)
2025-08-26 19:08:10,313 - INFO - 📡 處理源: Luyao Zhang (Chinese)
2025-08-26 19:08:10,682 - INFO - 📦 RSS源未修改 (304): https://zhangluyao.com/index.xml
2025-08-26 19:08:10,687 - INFO - 💾 RSS源 574: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:08:11,695 - INFO - 📡 處理源: Lyn Alden
2025-08-26 19:08:12,608 - INFO - 📦 RSS源未修改 (304): https://www.lynalden.com/feed/
2025-08-26 19:08:12,612 - INFO - 💾 RSS源 575: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:08:13,624 - INFO - 📡 處理源: Maven11 Research
2025-08-26 19:08:15,763 - INFO - 📡 處理源: Multicoin Capital
2025-08-26 19:08:16,405 - INFO - 📦 RSS源未修改 (304): https://multicoin.capital/rss.xml
2025-08-26 19:08:16,410 - INFO - 💾 RSS源 577: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:08:17,421 - INFO - 📡 處理源: NAKAMOTO
2025-08-26 19:08:17,945 - WARNING - HTTP錯誤 404: https://nakamoto.com/rss/
2025-08-26 19:08:17,946 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:08:17,946 - ERROR - ETag抓取最終失敗: https://nakamoto.com/rss/ - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:08:17,946 - WARNING - ETag抓取失敗，回退到傳統方式: https://nakamoto.com/rss/
2025-08-26 19:08:18,370 - WARNING - RSS解析警告: https://nakamoto.com/rss/ - <unknown>:2:718: not well-formed (invalid token)
2025-08-26 19:08:19,382 - INFO - 📡 處理源: Newcomer
2025-08-26 19:08:20,950 - INFO - 📡 處理源: Outlier Ventures
2025-08-26 19:08:22,276 - INFO - 📦 RSS源未修改 (304): https://outlierventures.io/feed/
2025-08-26 19:08:22,280 - INFO - 💾 RSS源 580: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:08:23,286 - INFO - 📡 處理源: palkeo
2025-08-26 19:08:25,963 - INFO - 📦 RSS源未修改 (304): https://www.palkeo.com/blog/atom.xml
2025-08-26 19:08:25,966 - INFO - 💾 RSS源 581: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:08:26,977 - INFO - 📡 處理源: Paradigm
2025-08-26 19:08:27,703 - WARNING - HTTP錯誤 404: https://www.paradigm.xyz/rss/feed.xml
2025-08-26 19:08:27,703 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:08:27,704 - ERROR - ETag抓取最終失敗: https://www.paradigm.xyz/rss/feed.xml - 不可重試錯誤: HTTP Error 404: Not Found
2025-08-26 19:08:27,704 - WARNING - ETag抓取失敗，回退到傳統方式: https://www.paradigm.xyz/rss/feed.xml
2025-08-26 19:08:27,979 - WARNING - RSS解析警告: https://www.paradigm.xyz/rss/feed.xml - text/html; charset=utf-8 is not an XML media type
2025-08-26 19:08:28,990 - INFO - 📡 處理源: Placeholder Blog - Placeholder
2025-08-26 19:08:30,161 - INFO - 📦 RSS源未修改 (304): https://www.placeholder.vc/blog?format=RSS
2025-08-26 19:08:30,165 - INFO - 💾 RSS源 583: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:08:31,176 - INFO - 📡 處理源: polynya
2025-08-26 19:08:31,549 - WARNING - HTTP錯誤 429: https://polynya.mirror.xyz/feed/atom
2025-08-26 19:08:31,549 - WARNING - _fetch_with_conditional_request 遇到不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:08:31,549 - ERROR - ETag抓取最終失敗: https://polynya.mirror.xyz/feed/atom - 不可重試錯誤: HTTP Error 429: Too Many Requests
2025-08-26 19:08:31,549 - WARNING - ETag抓取失敗，回退到傳統方式: https://polynya.mirror.xyz/feed/atom
2025-08-26 19:08:31,904 - WARNING - RSS解析警告: https://polynya.mirror.xyz/feed/atom - <unknown>:2:0: syntax error
2025-08-26 19:08:32,917 - INFO - 📡 處理源: Research | Outlier Ventures
2025-08-26 19:08:34,160 - INFO - 📦 RSS源未修改 (304): https://outlierventures.io/research/feed/
2025-08-26 19:08:34,165 - INFO - 💾 RSS源 585: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:08:35,177 - INFO - 📡 處理源: samczsun
2025-08-26 19:08:35,841 - INFO - 📦 RSS源未修改 (304): https://samczsun.com/rss/
2025-08-26 19:08:35,845 - INFO - 💾 RSS源 586: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:08:36,857 - INFO - 📡 處理源: Stories by Bixin Ventures on Medium
2025-08-26 19:08:38,516 - INFO - 📡 處理源: Stories by Foresight Ventures 中文 on Medium
2025-08-26 19:08:40,298 - INFO - 📡 處理源: Stories by Pantera Capital on Medium
2025-08-26 19:08:41,857 - INFO - 📡 處理源: Stories by Polynya on Medium
2025-08-26 19:08:43,439 - INFO - 📡 處理源: Taipei Ethereum Meetup - Medium
2025-08-26 19:08:46,027 - INFO - 📡 處理源: The TIE Research
2025-08-26 19:08:47,560 - INFO - 📦 RSS源未修改 (304): https://research.thetie.io/feed/
2025-08-26 19:08:47,564 - INFO - 💾 RSS源 592: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:08:48,569 - INFO - 📡 處理源: TradeBlock
2025-08-26 19:08:50,264 - INFO - 📡 處理源: Trail of Bits Blog
2025-08-26 19:08:51,050 - INFO - 📦 RSS源未修改 (304): https://blog.trailofbits.com/feed/
2025-08-26 19:08:51,055 - INFO - 💾 RSS源 594: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:08:52,067 - INFO - 📡 處理源: Unenumerated
2025-08-26 19:08:55,292 - INFO - 📡 處理源: VeradiVerdict
2025-08-26 19:08:58,198 - INFO - 📡 處理源: Vitalik Buterin
2025-08-26 19:08:58,335 - ERROR - 條件請求失敗: https://vitalik.ca//./feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:08:58,341 - WARNING - _fetch_with_conditional_request 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:08:58,341 - INFO - 等待 1.25 秒後重試...
2025-08-26 19:08:59,603 - ERROR - 條件請求失敗: https://vitalik.ca//./feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:08:59,608 - WARNING - _fetch_with_conditional_request 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:08:59,608 - INFO - 等待 1.74 秒後重試...
2025-08-26 19:09:01,360 - ERROR - 條件請求失敗: https://vitalik.ca//./feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:01,365 - WARNING - _fetch_with_conditional_request 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:01,365 - INFO - 等待 4.94 秒後重試...
2025-08-26 19:09:06,316 - ERROR - 條件請求失敗: https://vitalik.ca//./feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:06,321 - ERROR - _fetch_with_conditional_request 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:06,321 - ERROR - ETag抓取最終失敗: https://vitalik.ca//./feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:06,321 - WARNING - ETag抓取失敗，回退到傳統方式: https://vitalik.ca//./feed.xml
2025-08-26 19:09:06,352 - WARNING - RSS解析遇到網絡錯誤: https://vitalik.ca//./feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:06,352 - WARNING - _fetch_with_retry 第1次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:06,352 - INFO - 等待 1.06 秒後重試...
2025-08-26 19:09:07,456 - WARNING - RSS解析遇到網絡錯誤: https://vitalik.ca//./feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:07,456 - WARNING - _fetch_with_retry 第2次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:07,456 - INFO - 等待 2.22 秒後重試...
2025-08-26 19:09:09,716 - WARNING - RSS解析遇到網絡錯誤: https://vitalik.ca//./feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:09,716 - WARNING - _fetch_with_retry 第3次嘗試失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:09,716 - INFO - 等待 4.04 秒後重試...
2025-08-26 19:09:13,795 - WARNING - RSS解析遇到網絡錯誤: https://vitalik.ca//./feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:13,795 - ERROR - _fetch_with_retry 達到最大重試次數 3，最終失敗: <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:13,795 - ERROR - RSS抓取最終失敗: https://vitalik.ca//./feed.xml - <urlopen error [Errno 8] nodename nor servname provided, or not known>
2025-08-26 19:09:13,796 - WARNING - 源無效或無法訪問: https://vitalik.ca//./feed.xml
2025-08-26 19:09:14,807 - INFO - 📡 處理源: Woobull
2025-08-26 19:09:15,301 - INFO - 📦 RSS源未修改 (304): https://woobull.com/rss/
2025-08-26 19:09:15,305 - INFO - 💾 RSS源 598: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:09:16,317 - INFO - 📡 處理源: Wrong A Lot (Zee Prime Capital)
2025-08-26 19:09:18,212 - INFO - 📡 處理源: a16z Podcast
2025-08-26 19:09:19,008 - INFO - 📦 RSS源未修改 (304): https://feeds.simplecast.com/JGE3yC0V
2025-08-26 19:09:19,012 - INFO - 💾 RSS源 600: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:09:19,014 - INFO - 📊 進度: 600/611 (98.2%) - 新文章: 27
2025-08-26 19:09:19,016 - INFO - 📦 ETag效果: 節省 194 次請求，9.3MB 帶寬
2025-08-26 19:09:19,016 - INFO - 🔍 去重效果: 檢查 2707 篇，跳過重複 2680 篇，去重率 99.0%
2025-08-26 19:09:20,027 - INFO - 📡 處理源: Bankless
2025-08-26 19:09:31,739 - INFO - 🎯 發現潛在項目 [medium]: SELF SUFFICIENT - Will Crypto Peak in 2025 or 2026? Onchain Data Sig...
2025-08-26 19:09:31,741 - INFO - ✅ Bankless: 新增 1 篇文章
2025-08-26 19:09:32,755 - INFO - 📡 處理源: Bitcoin Magazine Podcast - Bitcoin Magazine
2025-08-26 19:09:34,979 - INFO - 📦 RSS源未修改 (304): https://bitcoinmagazine.com/.rss/full/tags/bitcoin-magazine-podcast
2025-08-26 19:09:34,983 - INFO - 💾 RSS源 602: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:09:35,994 - INFO - 📡 處理源: HODLong 后浪
2025-08-26 19:09:36,585 - INFO - 📦 RSS源未修改 (304): https://feeds.simplecast.com/lnmJvIXR
2025-08-26 19:09:36,589 - INFO - 💾 RSS源 603: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:09:37,592 - INFO - 📡 處理源: Trail of Bits
2025-08-26 19:09:38,195 - INFO - 📦 RSS源未修改 (304): https://feeds.simplecast.com/oM_1xVen
2025-08-26 19:09:38,198 - INFO - 💾 RSS源 604: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:09:39,201 - INFO - 📡 處理源: Unchained Podcast
2025-08-26 19:09:41,532 - INFO - 📦 RSS源未修改 (304): https://unchainedpodcast.com/feed/
2025-08-26 19:09:41,536 - INFO - 💾 RSS源 605: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:09:42,544 - INFO - 📡 處理源: Uncommon Core by Su Zhu and Hasu
2025-08-26 19:09:45,750 - INFO - 📡 處理源: Up Only
2025-08-26 19:09:46,884 - INFO - 📦 RSS源未修改 (304): https://uponly.tv/feed/
2025-08-26 19:09:46,889 - INFO - 💾 RSS源 607: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:09:47,900 - INFO - 📡 處理源: Web3无名说
2025-08-26 19:09:49,307 - INFO - 📡 處理源: ZK Podcast
2025-08-26 19:09:50,575 - INFO - 📦 RSS源未修改 (304): https://zeroknowledge.fm/feed/
2025-08-26 19:09:50,579 - INFO - 💾 RSS源 609: 節省請求，累計節省 1 次請求，48.8KB 帶寬
2025-08-26 19:09:51,591 - INFO - 📡 處理源: Ethereum Research - Latest posts
2025-08-26 19:09:54,479 - INFO - ✅ Ethereum Research - Latest posts: 新增 1 篇文章
2025-08-26 19:09:55,489 - INFO - 📡 處理源: Ethereum Research - Latest topics
2025-08-26 19:10:00,361 - INFO - 
🏁 抓取完成！
2025-08-26 19:10:00,361 - INFO - 📈 統計結果:
2025-08-26 19:10:00,361 - INFO -   處理源: 611/611
2025-08-26 19:10:00,361 - INFO -   總文章: 4581
2025-08-26 19:10:00,361 - INFO -   新增文章: 29
2025-08-26 19:10:00,361 - INFO -   潛在項目: 3403
2025-08-26 19:10:00,361 - INFO -   high 置信度: 1519
2025-08-26 19:10:00,361 - INFO -   medium 置信度: 1205
2025-08-26 19:10:00,361 - INFO -   low 置信度: 679
2025-08-26 19:10:00,361 - INFO - 
📦 ETag優化統計:

📊 ETag條件抓取統計報告
========================================
RSS源總數: 611
支援ETag: 65 (10.6%)

抓取狀態分佈:
  error       :   23 個源
  not_modified:  200 個源
  success     :  306 個源
  unknown     :   82 個源

節省效果:
  節省請求: 200 次
  節省帶寬: 9.54 MB
  平均每次節省: 48.8 KB

2025-08-26 19:10:00,364 - INFO - 
🔍 內容去重統計:

🔍 內容去重統計報告
========================================
文章總數: 4581
包含GUID: 4571 (99.8%)
已計算雜湊: 4581 (100.0%)
重複內容組: 2

2025-08-26 19:10:00,374 - INFO - 本次運行去重效果:
2025-08-26 19:10:00,375 - INFO -   檢查文章: 2752 篇
2025-08-26 19:10:00,375 - INFO -   URL重複: 2707 篇
2025-08-26 19:10:00,375 - INFO -   GUID重複: 16 篇
2025-08-26 19:10:00,375 - INFO -   內容重複: 0 篇
2025-08-26 19:10:00,375 - INFO -   去重率: 98.9%
2025-08-26 19:10:00,375 - INFO -   新增文章: 29 篇