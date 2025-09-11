"""
Phase 10 過濾參數配置 - 保守型防重複配置
修改此檔案來測試不同的 crawl4ai 過濾效果

⚠️ 重要提醒：
- 此配置採用保守型策略，避免內容重複問題
- 基於官方文檔研究和實際測試經驗設計
- 詳細參數說明請參考：CRAWL4AI_FILTERING_GUIDE.md
"""

# 保守型過濾參數 - 避免重複內容的安全配置
# 詳細參數說明請參考：CRAWL4AI_FILTERING_GUIDE.md
FILTER_PARAMS = {
    # ============================================================================
    # 內容區域選擇 - 精準策略 (避免巢狀匹配)
    # ============================================================================
    # 基於實測發現的重複問題，採用精準但保守的選擇器策略
    # 避免父子元素同時匹配導致的篇章重複
    'target_elements': [
        # 優先級1：最具體的內容標籤（避免巢狀）
        'article',  # 最常用的文章容器，但避免與 main 同時使用
        
        # 優先級2：具體的內容容器 class
        '.post-content', '.entry-content', '.article-content',
        '.news-content', '.detail-content',
        
        # 優先級3：具體的內容容器 id（避免通用選擇器）
        '#main-content', '#post-content', '#article-content',
        
        # 優先級4：CMS 特定模式（非通用標籤）
        '.post-body', '.entry-body', '.article-body',
        '.content-area', '.single-content'
    ],
    # 移除的選擇器（避免巢狀匹配）：
    # - 'main': 容易包含 'article'，導致重複  
    # - 'section': 太通用，容易與其他元素重疊
    # - '.content': 太通用，容易匹配多個區域
    
    # ============================================================================
    # 基本標籤過濾 - 移除明確無用的標籤
    # ============================================================================
    'excluded_tags': [
        'script',      # JavaScript 代碼
        'style',       # CSS 樣式  
        'nav',         # 導航選單
        'header',      # 頁面頭部
        'footer',      # 頁面底部
        'aside',       # 側邊欄（可能包含相關內容，但通常是廣告）
        'form',        # 表單（搜尋框、訂閱等）
    ],
    
    # ============================================================================
    # 區域過濾 - 移除廣告和重複內容區域
    # ============================================================================
    'excluded_selector': (
        # Medium 推薦閱讀區塊（全面覆蓋）
        '[data-source*="read_next_recirc"], [data-source*="author_recirc"],'
        '[data-source*="collection_recirc"], [data-source*="topic_recirc"],'
        '[href*="---read_next_recirc"], [href*="---author_recirc"],'
        '[href*="source=post_page"], [src*="---read_next_recirc"],'
        '.post-recirc-item, [aria-label*="Related"], [aria-label*="More from"],'
        
        # Medium 推薦內容容器
        '[data-testid="recommendation"], [data-testid="related-stories"],'
        '.recommendation-item, .related-story, .more-from-author-item,'
        
        # 摘要區塊（避免與正文重複）
        '.summary, .summary-box, .overview, .highlights,'
        '.what-to-know, .key-points, .tldr, .executive-summary,'
        '[data-testid="what-to-know"], [data-testid="summary"],'
        
        # 廣告相關
        '#ads, .sponsored, .advertisement, .ad-banner, .promo,'
        
        # 側邊欄和導航
        '.sidebar, .navigation, .menu, .nav-menu, #sidebar, #navigation,'
        
        # 頁尾和工具欄  
        '.footer, .site-footer, .cookie, .newsletter,'
        
        # 社交分享和評論
        '.social-share, .comments, .comment-form, .share-buttons,'
        
        # 通用推薦和相關內容（跨平台）
        '.related-posts, .recommended, .popular-posts, .widget,'
        '.author-bio, .about-author, .more-from-author,'
        '.read-next, .related-articles, .suggestions, .up-next,'
        
        # 其他新聞/博客平台常見模式
        '.you-might-like, .also-read, .dont-miss, .trending,'
        '.recommended-for-you, .similar-articles, .continue-reading,'
        '[class*="recommend"], [id*="recommend"], [class*="related"],'
        '[class*="suggestion"], [class*="more-stories"]'
    ),
    
    # ============================================================================
    # 保守的鏈接和內容過濾
    # ============================================================================
    'exclude_social_media_links': True,    # 排除社交媒體鏈接（安全）
    'exclude_external_links': False,       # 保留外部鏈接（保守）
    
    # ============================================================================
    # 平衡的內容品質門檻 - 保留重要短內容，過濾無意義文字
    # ============================================================================
    'word_count_threshold': 15,            # 15 個單詞平衡門檻（中等保守）
    
    # ============================================================================
    # 圖片和媒體處理 - 保守策略
    # ============================================================================
    'exclude_external_images': False,      # 保留外部圖片（保守）
    # 'only_text': False,                  # 保留 HTML 格式（註解掉避免意外啟用）
    
    # ============================================================================
    # 進階選項 - 網站特定配置
    # ============================================================================
    # 以下是網站特定的配置選項，通常不需要修改
    # 動態內容處理參數已移至 .env 文件中管理
    
    # 等待特定元素出現（針對特定網站結構）
    # 'wait_for': 'css:.article-loaded', # 等待特定CSS元素出現
    # 'wait_for': 'js:() => document.readyState === "complete"',  # 等待JS條件
    
    # 其他進階選項（謹慎使用）：
    # 'remove_overlay_elements': True,   # 移除彈出視窗等覆蓋元素
    # 'bypass_cache': True,              # 繞過快取，確保取得最新內容
}

# ============================================================================
# 配置說明和測試建議
# ============================================================================
"""
此保守型配置的設計原則：

1. **精準過濾策略（重複問題修復版）**：
   - 基於實測重複問題分析，採用精準但保守的選擇器
   - 避免巢狀匹配：移除 'main', 'section' 等容易包含其他元素的選擇器
   - 優先使用具體的 class/id，避免通用標籤

2. **三重防污染機制**：
   - target_elements：精簡選擇器，避免父子元素同時匹配
   - excluded_selector (推薦內容)：全面排除各平台推薦、相關文章區塊
   - excluded_selector (摘要區塊)：避免摘要與正文重複

3. **驗證標準（更新）**：
   - **篇章重複檢查**：確保文章不會完整重複出現
   - **片段重複檢查**：確保關鍵句子不會多次出現  
   - **檔案大小**：filtered < raw，但減少幅度合理（30-60%）
   - **內容完整性**：核心文章內容完整保留

4. **問題排查流程**：
   a) 先檢查是否有 cssselect 錯誤訊息
   b) 測試當前精準配置，檢查重複情況
   c) 如發現片段重複：添加特定摘要區塊到 excluded_selector
   d) 如發現篇章重複：進一步精簡 target_elements
   e) 最後微調 word_count_threshold 優化內容品質
"""

