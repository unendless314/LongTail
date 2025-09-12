# Phase 10 选择器逻辑演进 - Version 1.0

**时间**：2025-09-12  
**状态**：当前生产版本  
**问题**：HackerNoon 8193 选择器误选广告区域，品质算法被欺骗

## 核心设计理念 (V1)

- HTTP请求成本低，多次请求测试不同选择器组合
- 8层选择器优先级，从具体到通用
- 品质评分基于长度、段落、链接密度、结构

## 选择器优先级分组 (V1)

```python
def _get_selector_priority_groups(self):
    return [
        ("specific_article", ['article']),
        ("content_classes", ['.post-content', '.entry-content', '.article-content']),
        ("news_content", ['.news-content', '.detail-content', '.story-content']),
        ("content_ids", ['#main-content', '#post-content', '#article-content']),
        ("cms_patterns", ['.post-body', '.entry-body', '.article-body']),
        ("content_areas", ['.content-area', '.single-content', '.page-content']),
        ("main_element", ['main']),
        ("generic_content", ['.content'])
    ]
```

## 品质评估算法 (V1)

```python
def _evaluate_content_quality(self, markdown: str) -> float:
    if not markdown or len(markdown.strip()) < 100:
        return 0.0
        
    lines = markdown.split('\n')
    total_chars = len(markdown)
    paragraph_count = len([line for line in lines if len(line.strip()) > 50])
    link_count = markdown.count('](')
    header_count = len([line for line in lines if line.startswith('#')])
    
    # 品質指標
    avg_line_length = total_chars / max(len(lines), 1)
    link_density = link_count / max(total_chars / 100, 1)
    content_ratio = paragraph_count / max(len(lines), 1)
    
    score = 0.0
    
    # 长度分数 (0-0.3)
    if total_chars > 2000: score += 0.3
    elif total_chars > 1000: score += 0.2
    elif total_chars > 500: score += 0.1
        
    # 段落分数 (0-0.3)
    if paragraph_count > 5: score += 0.3
    elif paragraph_count > 2: score += 0.2
    elif paragraph_count > 0: score += 0.1
        
    # 链接密度分数 (0-0.2)
    if link_density < 0.05: score += 0.2
    elif link_density < 0.1: score += 0.1
        
    # 内容结构分数 (0-0.2)
    if header_count > 0 and content_ratio > 0.3: score += 0.2
    elif content_ratio > 0.2: score += 0.1
        
    return min(score, 1.0)
```

## 核心流程 (V1)

1. 按优先级测试8组选择器，品质门檻 >= 0.7
2. URL策略备用，品质门檻 >= 0.6  
3. JS渲染最后手段，较宽泛选择器

## 已知问题

- ❌ **广告内容可以获得高品质评分** (如 8193 案例)
- ❌ **无标题匹配验证**
- ❌ **缺乏反广告检测机制**
- ❌ **选择器优先级对所有网站相同，缺乏网站特异性**

## 成功案例

- ✅ **CoinTelegraph 7882**: specific_article 避免重复
- ✅ **CoinDesk 7851**: main_element 成功提取
- ✅ **HackerNoon 8191**: 正常工作

## 失败案例  

- ❌ **HackerNoon 8193**: specific_article 选中广告区域而非主文章

## 技术债务

1. **品质算法过于简单**：只考虑结构指标，忽略内容语义
2. **缺乏网站特异性**：所有网站使用相同选择器优先级
3. **无内容相关性验证**：不检查抓取内容是否与预期标题匹配