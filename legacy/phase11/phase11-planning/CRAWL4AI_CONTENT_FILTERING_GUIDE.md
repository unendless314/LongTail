# Crawl4AI 內容過濾操作手冊

> **重要提醒**：本手冊基於 Phase 11 系統的實戰經驗編寫，記錄了正確和錯誤的做法，避免後續工程師重複犯錯。

## 📋 概述

Crawl4AI 提供多種內容過濾機制，但**不同機制適用於不同場景**。本手冊詳細說明如何正確使用這些機制進行內容提取和過濾。

## ⚠️ 關鍵原則與常見錯誤

### ✅ 正確做法：使用 CrawlerRunConfig 內建參數進行內容過濾

```python
# 正確：使用內建參數進行內容過濾
config = CrawlerRunConfig(
    target_elements=['article', '.post-content', '.entry-content'],  # 主要內容選擇器
    excluded_selector='[data-testid="recommendation"], .sidebar',    # 排除元素
    excluded_tags=['script', 'style', 'nav', 'header', 'footer'],   # 排除標籤
    word_count_threshold=50,                                         # 最小字數
    remove_overlay_elements=True                                     # 移除覆蓋元素
)
```

### ❌ 錯誤做法：誤用 JsonCssExtractionStrategy 進行內容過濾

```python
# 錯誤：JsonCssExtractionStrategy 是為結構化數據提取設計的，不是內容過濾！
extraction_strategy = JsonCssExtractionStrategy(
    schema={"baseSelector": "article", "fields": [...]}  # 這不會有效過濾內容
)
config = CrawlerRunConfig(extraction_strategy=extraction_strategy)   # 錯誤方法
```

**為什麼錯誤**：
- JsonCssExtractionStrategy 輸出結構化 JSON，最終仍會轉換為完整 markdown
- 不會真正減少內容量，只是改變了數據格式
- 增加不必要的複雜度和處理開銷

## 🔧 CrawlerRunConfig 內容過濾參數詳解

### 1. 主要內容選擇參數

#### `target_elements: List[str]`
指定要提取的主要內容元素，這是最重要的過濾參數。

```python
# 示例配置
target_elements = [
    'article',              # HTML5 語義標籤
    '.post-content',        # 通用內容類別
    '.entry-content',       # WordPress 標準
    '[role="article"]',     # ARIA 語義
    '.article-body'         # 自定義內容區域
]
```

**注意事項**：
- 按優先級排序，Crawl4AI 會選擇第一個匹配的元素
- 避免過於寬泛的選擇器（如 `body`, `.container`）
- 建議使用語義化選擇器

#### `css_selector: str` 
單一 CSS 選擇器，適用於簡單場景。

```python
css_selector = "article"  # 簡單情況使用
```

### 2. 內容排除參數

#### `excluded_selector: str`
排除不需要的元素，支持複雜選擇器。

```python
excluded_selector = """
    [data-testid="recommendation"], 
    [data-testid="related-stories"],
    .related-posts, 
    .sidebar, 
    .footer, 
    .post-recirc-item,
    [aria-label*="Related"], 
    [aria-label*="More from"],
    .advertisement,
    .social-sharing
"""
```

#### `excluded_tags: List[str]`
排除指定的 HTML 標籤。

```python
excluded_tags = [
    'script',    # JavaScript 代碼
    'style',     # CSS 樣式
    'nav',       # 導航元素
    'header',    # 頁面頭部
    'footer',    # 頁面底部
    'aside',     # 側邊內容
    'form'       # 表單元素
]
```

### 3. 內容質量控制參數

#### `word_count_threshold: int`
最小字數門檻，低於此值的內容會被忽略。

```python
word_count_threshold = 50  # 建議值：50-100
```

#### `remove_overlay_elements: bool`
移除覆蓋元素（彈窗、廣告等）。

```python
remove_overlay_elements = True  # 建議開啟
```

### 4. 處理控制參數

#### `process_iframes: bool`
是否處理 iframe 內容。

```python
process_iframes = False  # 建議關閉以提升性能
```

#### `only_text: bool`
只提取純文本，不包含 markdown 格式。

```python
only_text = False  # 建議保持 False 以保留格式
```

## 📚 配置模式與最佳實踐

### 1. Raw 模式（最小過濾）
適用於需要完整頁面內容的場景。

```python
def build_raw_config():
    return CrawlerRunConfig(
        # 最小過濾，只移除明顯無用元素
        excluded_tags=['script', 'style', 'nav', 'header', 'footer'],
        remove_overlay_elements=True,
        word_count_threshold=50,
        process_iframes=False
    )
```

### 2. Content Filtering 模式（精確提取）
適用於需要精確內容的場景。

```python
def build_content_filtering_config(profile):
    config_params = {
        'word_count_threshold': 50,
        'remove_overlay_elements': True,
        'process_iframes': False,
    }
    
    # 主要內容選擇
    if profile.target_elements:
        config_params['target_elements'] = profile.target_elements
    
    # 元素排除
    if profile.excluded_selector:
        config_params['excluded_selector'] = profile.excluded_selector
    
    # 標籤排除
    if profile.excluded_tags:
        config_params['excluded_tags'] = profile.excluded_tags
    else:
        # 默認排除基本無用標籤
        config_params['excluded_tags'] = ['script', 'style', 'nav', 'header', 'footer']
    
    return CrawlerRunConfig(**config_params)
```

### 3. 網站特定模式
針對特定網站的優化配置。

```python
# Medium.com 專用配置
def build_medium_config():
    return CrawlerRunConfig(
        target_elements=['article', '.post-content', '.entry-content'],
        excluded_selector="""
            [data-testid="recommendation"], 
            [data-testid="related-stories"],
            .related-posts, 
            .sidebar, 
            .footer, 
            .post-recirc-item,
            [aria-label*="Related"], 
            [aria-label*="More from"]
        """,
        excluded_tags=['script', 'style', 'nav', 'header', 'footer', 'aside', 'form'],
        word_count_threshold=50,
        remove_overlay_elements=True,
        process_iframes=False
    )

# HackerNoon 專用配置  
def build_hackernoon_config():
    return CrawlerRunConfig(
        target_elements=['.post-content', 'article', '.story-content'],
        excluded_selector='.recommended-stories, .social-share, .author-bio',
        excluded_tags=['script', 'style', 'nav', 'header', 'footer', 'aside'],
        word_count_threshold=100,  # 技術文章通常較長
        remove_overlay_elements=True
    )
```

## 🧪 測試與驗證方法

### 1. 快速驗證過濾效果

```python
async def test_filtering_effectiveness():
    raw_config = build_raw_config()
    filtered_config = build_content_filtering_config(profile)
    
    async with AsyncWebCrawler() as crawler:
        # 提取 raw 版本
        raw_result = await crawler.arun(url=test_url, config=raw_config)
        raw_content = raw_result.markdown
        
        # 提取過濾版本  
        filtered_result = await crawler.arun(url=test_url, config=filtered_config)
        filtered_content = filtered_result.markdown
        
        # 比較結果
        print(f"Raw content length: {len(raw_content)}")
        print(f"Filtered content length: {len(filtered_content)}")
        print(f"Reduction ratio: {(len(raw_content) - len(filtered_content)) / len(raw_content) * 100:.1f}%")
        
        # 期望：過濾版本應該明顯更短
        assert len(filtered_content) < len(raw_content) * 0.8, "過濾效果不明顯！"
```

### 2. 內容質量評估

```python
def evaluate_content_quality(content):
    """評估提取內容的質量"""
    metrics = {
        'length': len(content),
        'paragraphs': len([p for p in content.split('\n\n') if p.strip()]),
        'links': content.count('[') + content.count(']('),
        'headers': content.count('#'),
        'link_density': content.count('[') / max(len(content) / 100, 1)
    }
    
    # 質量指標
    quality_score = 0
    if metrics['length'] > 500: quality_score += 1      # 足夠內容
    if metrics['paragraphs'] > 3: quality_score += 1    # 良好結構  
    if metrics['link_density'] < 0.1: quality_score += 1 # 低鏈接密度
    if metrics['headers'] > 0: quality_score += 1       # 有標題結構
    
    return metrics, quality_score
```

## 🚨 常見問題與解決方案

### 問題 1：過濾後內容為空或很少

**症狀**：filtered 版本內容太少或為空
**原因**：選擇器過於嚴格，找不到匹配元素
**解決**：
```python
# 添加回退選擇器
target_elements = [
    'article',           # 主要選擇器
    '.post-content',     # 第一回退
    '.content',          # 第二回退
    'main'               # 最後回退（保守）
]
```

### 問題 2：過濾效果不明顯

**症狀**：raw 和 filtered 版本大小相似
**原因**：選擇器過於寬泛，或排除規則不夠
**解決**：
```python
# 檢查是否使用了過於寬泛的選擇器
bad_selectors = ['body', '.container', '#main']  # 避免使用

# 增加更多排除規則
excluded_selector = """
    .sidebar, .related, .recommended, .advertisement, 
    .social, .share, .comments, .footer, .header,
    [class*="ad-"], [id*="ad-"], [class*="promo"]
"""
```

### 問題 3：重要內容被誤刪

**症狀**：主要內容部分缺失
**原因**：排除規則過於激進
**解決**：
```python
# 使用更精確的排除選擇器
excluded_selector = """
    .sidebar:not(.main-content .sidebar),  # 避免誤刪主內容中的側邊欄
    .related-posts:not(.post-body .related-posts)
"""
```

## 🎯 策略迭代指導原則

### 1. 迭代測試流程

```bash
# 1. 建立基準測試
python crawl_compare.py --sample 10 --profiles raw,new_strategy

# 2. 檢查過濾效果
ls -la phase11-data/results/markdown/*new_strategy* | head -5
wc -c phase11-data/results/markdown/*new_strategy* | tail -1

# 3. 質量評估
python validate_strategy.py --profile new_strategy --sample 10

# 4. 調整配置並重複
```

### 2. 配置調優順序

1. **先設定主要選擇器** (`target_elements`)
2. **測試基本效果**，確保能提取到主要內容
3. **添加排除規則** (`excluded_selector`, `excluded_tags`)
4. **微調質量參數** (`word_count_threshold`)
5. **針對特定網站優化**

### 3. A/B 測試最佳實踐

```python
# 配置版本控制
STRATEGY_VERSIONS = {
    'v1_conservative': {
        'target_elements': ['article'],
        'excluded_tags': ['script', 'style']
    },
    'v2_aggressive': {
        'target_elements': ['article', '.post-content'],
        'excluded_selector': '.sidebar, .related, .ads',
        'excluded_tags': ['script', 'style', 'nav', 'header', 'footer']
    },
    'v3_balanced': {
        'target_elements': ['article', '.post-content', '.entry-content'],
        'excluded_selector': '.sidebar, .related',
        'excluded_tags': ['script', 'style', 'nav', 'footer']
    }
}
```

## 📖 參考資料與進階閱讀

### Crawl4AI 官方文檔
- [AsyncWebCrawler API](https://docs.crawl4ai.com/basic-usage)
- [CrawlerRunConfig 參數](https://docs.crawl4ai.com/configuration)  
- [Content Filtering Strategies](https://docs.crawl4ai.com/content-filtering)

### 內容提取最佳實踐
- [Web Scraping Best Practices](https://docs.crawl4ai.com/best-practices)
- [CSS Selectors Guide](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_Selectors)

## 🔄 版本更新紀錄

- **v1.0** (2025-09-12): 初版，基於 Phase 11 實戰經驗
- **v1.1** (待更新): 增加更多網站特定配置範例

---

**維護提醒**：本手冊應隨著 Crawl4AI 版本更新和實戰經驗積累持續更新。每次重大策略調整後，請更新對應章節。