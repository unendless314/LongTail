# Phase 10 选择器逻辑演进 - Version 2.0 设计方案

**时间**：2025-09-12  
**状态**：设计阶段  
**目标**：解决广告误判问题，提升内容匹配准确性

## 🎯 核心改进理念 (V2)

### 1. **智能反广告检测**
- 识别常见广告模式和推荐内容
- 基于关键词、结构、链接密度的综合判断

### 2. **标题相关性验证** 
- 验证抓取内容是否与预期文章标题匹配
- 防止选择器选中无关区域

### 3. **网站特异性优化**
- 针对不同网站使用不同选择器策略
- HackerNoon, CoinTelegraph, CoinDesk 等分别优化

### 4. **多层验证机制**
- 品质评分 + 反广告检测 + 标题匹配的三重验证
- 只有通过所有验证的内容才被接受

## 🔧 技术实现方案

### 反广告检测引擎

```python
def _detect_spam_content(self, markdown: str, url: str) -> dict:
    """检测广告和推荐内容"""
    spam_score = 0.0
    reasons = []
    
    # 通用广告指标
    general_spam_patterns = [
        'SPONSORED', '#SPONSORED', 'Advertisement', 'Ad ',
        'Sponsored Content', 'Promoted', 'feature image'
    ]
    
    # HackerNoon 特异性指标
    if 'hackernoon.com' in url:
        hackernoon_spam = [
            'Stories To Learn About', 'Trustless, High-speed',
            'bySpacecoin', 'byLearn Repo', 'sponsored'
        ]
        general_spam_patterns.extend(hackernoon_spam)
    
    # 计算广告指标密度
    for pattern in general_spam_patterns:
        if pattern in markdown:
            spam_score += 0.2
            reasons.append(f"发现广告关键词: {pattern}")
    
    # 推荐文章模式检测
    recommendation_patterns = [
        r'\d+ Stories To Learn About',
        r'!\[.*feature image.*\]',
        r'by.*@.*\].*tagged/',
    ]
    
    import re
    for pattern in recommendation_patterns:
        if re.search(pattern, markdown):
            spam_score += 0.3
            reasons.append(f"发现推荐内容模式: {pattern}")
    
    # 链接农场检测 (过多推荐链接)
    external_links = markdown.count('](https://')
    if external_links > 20:  # 异常多的外部链接
        spam_score += 0.4
        reasons.append(f"过多外部链接: {external_links}")
    
    return {
        'is_spam': spam_score >= 0.6,
        'score': spam_score,
        'reasons': reasons
    }
```

### 标题相关性验证

```python
def _validate_content_relevance(self, markdown: str, expected_title: str) -> dict:
    """验证内容与标题的相关性"""
    if not expected_title:
        return {'is_relevant': True, 'score': 1.0, 'reason': '无标题验证'}
    
    # 提取标题关键词 (去除常见停用词)
    import re
    stop_words = {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were'}
    title_words = [word.lower() for word in re.findall(r'\b\w+\b', expected_title) 
                   if len(word) > 2 and word.lower() not in stop_words]
    
    if not title_words:
        return {'is_relevant': True, 'score': 1.0, 'reason': '无有效关键词'}
    
    # 在内容中查找关键词匹配
    content_lower = markdown.lower()
    matched_words = [word for word in title_words if word in content_lower]
    
    # 计算相关性得分
    relevance_score = len(matched_words) / len(title_words)
    
    # 特殊处理：如果是加密货币相关，要求更严格匹配
    crypto_keywords = ['crypto', 'bitcoin', 'blockchain', 'defi', 'nft', 'ethereum']
    if any(word in expected_title.lower() for word in crypto_keywords):
        min_threshold = 0.4  # 加密货币文章要求40%关键词匹配
    else:
        min_threshold = 0.3  # 普通文章30%匹配即可
    
    return {
        'is_relevant': relevance_score >= min_threshold,
        'score': relevance_score,
        'matched_words': matched_words,
        'total_words': len(title_words),
        'reason': f"匹配 {len(matched_words)}/{len(title_words)} 关键词"
    }
```

### 网站特异性选择器

```python
def _get_website_specific_selectors(self, url: str) -> list:
    """根据网站返回特异性选择器"""
    
    if 'hackernoon.com' in url:
        return [
            ("hn_main_story", ['[data-testid="main-content"] article', '.story-body']),
            ("hn_article_content", ['article .story-content', '.post-content']),  
            ("hn_fallback", ['article']),
        ]
    
    elif 'cointelegraph.com' in url:
        return [
            ("ct_article_body", ['.post-content', '.article__content']),
            ("ct_main_article", ['article']),
        ]
    
    elif 'coindesk.com' in url:
        return [
            ("cd_article_main", ['main article', '[role="main"] article']),
            ("cd_content_area", ['main', '.content-area']),
        ]
    
    else:
        # 通用选择器 (保持 v1 逻辑)
        return [
            ("generic_article", ['article']),
            ("generic_content", ['.post-content', '.entry-content']),
            ("generic_main", ['main']),
        ]
```

## 🔄 增强版核心流程

```python
async def _enhanced_filtered_crawl(self, crawler, original_url: str, params: dict, url_record):
    """V2 增强版过滤爬取"""
    
    # 1. 获取网站特异性选择器
    selector_groups = self._get_website_specific_selectors(original_url)
    
    for group_name, selectors in selector_groups:
        try:
            result = await crawler.arun(url=original_url, target_elements=selectors)
            
            if result.success and result.markdown:
                # 2. 基础品质评估
                quality_score = self._evaluate_content_quality(result.markdown)
                
                # 3. 反广告检测
                spam_check = self._detect_spam_content(result.markdown, original_url)
                
                # 4. 标题相关性验证
                relevance_check = self._validate_content_relevance(
                    result.markdown, url_record.title
                )
                
                # 5. 综合判断
                if (quality_score >= 0.6 and 
                    not spam_check['is_spam'] and 
                    relevance_check['is_relevant']):
                    
                    self._logger.info(
                        f"✅ V2成功: {group_name} "
                        f"(品质:{quality_score:.2f}, "
                        f"反广告:{1-spam_check['score']:.2f}, "
                        f"相关性:{relevance_check['score']:.2f})"
                    )
                    return result
                
                else:
                    self._logger.debug(
                        f"❌ V2拒绝: {group_name} - "
                        f"品质:{quality_score:.2f}, "
                        f"广告得分:{spam_check['score']:.2f}, "
                        f"相关性:{relevance_check['score']:.2f}"
                    )
                    
        except Exception as e:
            self._logger.debug(f"选择器组 {group_name} 失败: {e}")
    
    # 如果所有特异性选择器都失败，回退到 v1 逻辑
    return await self._fallback_to_v1(crawler, original_url, params)
```

## 📊 预期改进效果

### 解决的问题
- ✅ **HackerNoon 8193**: 反广告检测应能识别推荐内容区域
- ✅ **标题不匹配**: 相关性验证确保抓取正确文章
- ✅ **网站特异性**: 不同网站使用优化的选择器

### 保持的优势  
- ✅ **多HTTP请求策略**: 继续利用低成本优势
- ✅ **渐进式降级**: 失败时回退到 v1 逻辑
- ✅ **详细日志**: 便于调试和优化

## 🧪 测试计划

1. **HackerNoon 8193**: 验证反广告检测
2. **CoinTelegraph 7882**: 确保不破坏现有功能  
3. **CoinDesk 7851**: 验证兼容性
4. **新的随机样本**: 整体效果评估

---

**下一步**: 实现 v2 代码并测试关键案例