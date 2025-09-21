# Crawl4AI 過濾優化指南

這是一份為 Phase 10 工程師準備的 crawl4ai 過濾參數實戰指南。本文檔旨在提供一個清晰、簡潔、可直接上手的配置與驗證工作流。

**核心工作流**：
1.  **參數速查**：快速了解各參數功能。
2.  **套用模板**：根據任務需求，選擇一個高品質的起點模板。
3.  **驗證調優**：使用標準化流程，快速 A/B 測試並微調配置。

--- 

## 第一部分：核心參數速查手冊

### 🏷️ 標籤與選擇器過濾

| 參數 | 解釋 | 常用範例 |
| --- | --- | --- |
| **target_elements** ⭐ | **推薦優先使用**。指定多個目標元素，聚焦內容同時保留上下文。 | `'target_elements': ['article', 'main', '.content']` |
| **css_selector** | 只保留命中的區域，精準但可能丟失上下文。 | `'css_selector': 'article, main, .post-content'` |
| **excluded_tags** | 移除指定的 HTML 標籤及其所有內容。 | `'excluded_tags': ['header', 'footer', 'nav', 'aside', 'form', 'script']` |
| **excluded_selector** | 使用 CSS 選擇器排除特定元素，常用於移除廣告、社交分享等。 | `'excluded_selector': '#ads, .sponsored, .share, .cookie'` |
| **remove_forms** | 專門移除 `<form>` 元素。 | `'remove_forms': True` |
| **remove_overlay_elements** | 移除彈窗、模態框等覆蓋層元素。 | `'remove_overlay_elements': True` |

### 📝 文本與內容過濾

| 參數 | 解釋 | 常用範例 |
| --- | --- | --- |
| **word_count_threshold** | 忽略少於指定字數的文本塊。⚠️ 小心誤殺標題、價格等短內容。 | `'word_count_threshold': 15` |
| **only_text** | 只保留純文本，移除所有 HTML 標籤。 | `'only_text': True` |
| **keep_data_attributes** | 是否保留 `data-*` 屬性。通常建議移除。 | `'keep_data_attributes': False` |

### 🔗 鏈接與媒體過濾

| 參數 | 解釋 | 常用範例 |
| --- | --- | --- |
| **exclude_external_links** | 移除指向外部域名的鏈接。 | `'exclude_external_links': True` |
| **exclude_social_media_links** | 移除常見社交媒體的鏈接（如 Facebook, Twitter）。 | `'exclude_social_media_links': True` |
| **exclude_domains** | 排除到特定域名的鏈接。 | `'exclude_domains': ['ads.com', 'tracker.com']` |
| **exclude_external_images** | 移除來自外部域名的圖片。 | `'exclude_external_images': True` |
| **image_score_threshold** | 過濾低相關性分數的圖片（分數越高越嚴格）。 | `'image_score_threshold': 4` |

### 🧠 進階策略

| 策略 | 解釋 | 常用範例 |
| --- | --- | --- |
| **BM25ContentFilter** | **智能降噪（推薦）**。基於 BM25 算法，保守過濾非核心內容，不易誤殺。 | `BM25ContentFilter(query=None, bm25_threshold=0.15)` |
| **PruningContentFilter** | **激進降噪**。強力移除重複和短文本塊，⚠️ 可能移除 `<a>` 等格式標籤。 | `PruningContentFilter(min_block_len=80, drop_repetitive=True)` |
| **JsonCssExtractionStrategy** | **結構化提取**。將頁面內容提取為指定的 JSON 格式。 | `JsonCssExtractionStrategy({"title": "h1", "content": "article p"})` |

--- 

## 第二部分：實戰模板 (從這裡開始)

根據您的任務目標，選擇以下一個模板作為 `filter_config.py` 的起點。

**工作流建議**：
- **日常 RAG 任務**：直接從「**平衡型模板**」開始。
- **兩階段處理**：先用「**保守型模板**」抓取高保真原文，再用「**平衡型**」或「**激進型**」配置進行二次處理，以生成用於 RAG 或摘要的最終文本。

### 模板 A: 保守型 (High-Fidelity) ⭐ **防重複推薦**
**用途**：最大程度保留原文，適用於需要高保真歸檔、或不確定過濾力度的初始測試。
**重要**：此模板專門設計避免內容重複問題。

```python
# CONSERVATIVE_FILTER - 避免重複內容的安全配置
{
    # 使用 target_elements 替代 css_selector（避免重複）
    'target_elements': ['article', 'main'],
    
    # 基本清理，移除明確無用的標籤
    'excluded_tags': ['script', 'style', 'nav', 'header', 'footer'],
    
    # 移除明確的廣告和干擾區域
    'excluded_selector': '#ads, .sponsored, .cookie, .newsletter, .sidebar',
    
    # 較低的門檻，保留更多內容
    'word_count_threshold': 10,
    
    # 保守的鏈接處理
    'exclude_external_links': False,
    'exclude_external_images': False,
}
```

**⚠️ 重要提醒**：
- **只使用 `target_elements`**，避免與 `css_selector` 混用
- **簡化選擇器**：只選擇 `['article', 'main']` 避免重疊
- **測試原則**：先用此保守配置確認無重複，再逐步調整

### 模板 B: 平衡型 (RAG-Optimized) ⭐ 推薦
**用途**：為 RAG 優化，有效去除噪音，同時保留核心內容、格式和上下文，是**最常用**的配置。

```python
from crawl4ai.content_filter_strategy import BM25ContentFilter

# BALANCED_FILTER
{
    'target_elements': ['main', 'article', '.post-content'],
    'excluded_tags': ['nav', 'footer', 'script', 'style', 'aside'],
    'excluded_selector': '#ads, .promo, .sidebar, .share, .newsletter',
    'word_count_threshold': 20,
    'exclude_external_links': True,
    'exclude_external_images': True,
    'image_score_threshold': 4,
    'content_filter': BM25ContentFilter(
        query=None,
        bm25_threshold=0.15
    )
}
```

### 模板 C: 激進型 (Summary-Focused)
**用途**：為摘要、比對等任務設計，極力壓縮內容，獲取最核心的文本。⚠️ 風險較高，可能移除重要格式或短句。

```python
from crawl4ai.content_filter_strategy import PruningContentFilter

# AGGRESSIVE_FILTER
{
    'css_selector': 'main, article, #content',
    'excluded_tags': ['nav', 'footer', 'form', 'script', 'style', 'figure'],
    'word_count_threshold': 30,
    'exclude_external_links': True,
    'exclude_external_images': True,
    'content_filter': PruningContentFilter(
        min_block_len=80,
        drop_repetitive=True
    )
}
```

--- 

## 第三部分：標準驗證與調優流程

採用以下 A/B 測試流程，快速驗證您的配置效果。

### 驗證四步法

1.  **準備配置**：
    - 在下方腳本中，將 `cfg_A` 設為「保守型」或當前的最佳配置。
    - 將 `cfg_B` 設為您想測試的新配置（例如，從「平衡型」模板開始）。
    - 修改 `URL` 為您要測試的網址。

2.  **執行腳本**：
    - 運行 Python 腳本，它將生成 `A_*.html/md` 和 `B_*.html/md` 四個文件。

3.  **比對差異**：
    - 使用 `diff` 命令或 VSCode 的文件比較功能，檢查 `A_conservative.md` 和 `B_balanced.md` 的差異。
    - **重點檢查**：
        - 關鍵欄位是否被誤刪（標題、作者、價格）？
        - 核心段落、列表、表格是否完整？
        - 錨文本（鏈接文字）和 `<strong>` 等格式是否符合預期？

4.  **迭代調優**：
    - 如果 `cfg_B` 的效果不理想，**一次只修改一個參數**（例如，將 `word_count_threshold`從 `20` 降到 `15`），然後重新運行腳本進行比對。
    - 重複此過程，直到找到最佳配置。將最終配置更新到 `filter_config.py`。

### 最小可執行驗證腳本

將此腳本保存為 `quick_test.py`，用於快速 A/B 測試。

```python
import asyncio
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.content_filter_strategy import BM25ContentFilter, PruningContentFilter

# --- 在此處修改 ---
URL = "https://example.com"  # 替換為你的目標測試 URL

# A組：對照組 (例如，保守配置)
cfg_A = CrawlerRunConfig(
    target_elements=["article", "main"],
    excluded_tags=["script", "style"],
    excluded_selector="#ads, .sponsored",
    word_count_threshold=10,
)

# B組：實驗組 (例如，平衡配置)
cfg_B = CrawlerRunConfig(
    target_elements=["article", "main"],
    excluded_tags=["nav", "footer", "script", "style"],
    excluded_selector="#ads, .promo, .share",
    word_count_threshold=20,
    content_filter=BM25ContentFilter(
        query=None,
        bm25_threshold=0.15
    ),
)
# --- 修改結束 ---

async def compare_configs():
    print(f"正在測試 URL: {URL}")
    async with AsyncWebCrawler() as crawler:
        # 爬取兩種配置
        result_A = await crawler.arun(url=URL, config=cfg_A)
        result_B = await crawler.arun(url=URL, config=cfg_B)
        
        # 保存對比文件
        with open("A_conservative.html", "w", encoding="utf-8") as f:
            f.write(result_A.cleaned_html or "")
        with open("A_conservative.md", "w", encoding="utf-8") as f:
            f.write(result_A.markdown or "")
            
        with open("B_balanced.html", "w", encoding="utf-8") as f:
            f.write(result_B.cleaned_html or "")
        with open("B_balanced.md", "w", encoding="utf-8") as f:
            f.write(result_B.markdown or "")
        
        print(f"配置 A (保守) Markdown 字元數: {len(result_A.markdown or '')}")
        print(f"配置 B (平衡) Markdown 字元數: {len(result_B.markdown or '')}")
        print("\n✅ 測試完成！請使用 diff 或 VSCode 比較 A_* 和 B_* 文件的差異。\n")

if __name__ == "__main__":
    asyncio.run(compare_configs())
```

### 附錄 A: 常見陷阱與解決方案

#### ❌ **嚴重問題：內容重複（兩種類型）**

**類型一：內容片段重複**
- **現象**：同一句話或段落出現多次
- **原因**：網站結構中摘要區塊和正文區塊重複相同內容
- **範例**：CoinDesk 的 "What to know" 摘要 + 正文第一段
- **識別方法**：句子級別的重複，通常是關鍵信息
  ```html
  <!-- 摘要區塊 -->
  <div class="summary-box">Ondo Finance launched Wednesday...</div>
  <!-- 正文區塊 -->  
  <article>Ondo Finance launched Wednesday...</article>
  ```

**類型二：篇章完整重複**
- **現象**：整篇文章被完整復製兩遍或多遍
- **原因**：巢狀 HTML 結構中父子元素都被 `target_elements` 匹配
- **範例**：`<main><article>內容</article></main>` - 兩者都在選擇器列表中
- **識別方法**：檔案大小顯著增大，完整段落重複出現

**類型三：推薦內容導致檔案變大**
- **現象**：過濾後檔案比原始檔案更大
- **原因**：成功移除頁首頁尾，但保留了推薦閱讀區塊
- **範例**：Medium 的 "Read Next"、"More from Author" 區塊內容比被移除的噪音更多
- **識別方法**：檔案末尾出現其他文章的標題、作者、摘要
  ```html
  <!-- Medium 推薦區塊特徵 -->
  <div data-source="post_page---read_next_recirc">其他文章推薦...</div>
  <div data-source="post_page---author_recirc">作者其他文章...</div>
  ```

**解決方案對比**：
- **片段重複**：使用 `excluded_selector` 排除摘要區塊
- **篇章重複**：精簡 `target_elements`，避免巢狀匹配  
- **推薦內容變大**：添加平台特定的推薦區塊選擇器

**錯誤配置示例**：
```python
# 危險：容易產生巢狀匹配
'target_elements': ['main', 'article', 'section', '.content']
```

#### ⚠️ **選擇器衝突問題**
- **問題**：`css_selector` 與 `target_elements` 衝突導致意外結果
- **官方確認**：`css_selector` 在某些情況下會被忽略（GitHub Issue #1257）
- **最佳實踐**：
  - 優先使用 `target_elements`（更靈活）
  - `css_selector` 僅用於簡單的單一區域選擇
  - **永遠不要同時使用多個重疊的內容選擇策略**
  - **保持動態載入功能**：通過強化 `excluded_selector` 而非減少等待時間來解決問題

#### 🔧 **其他常見問題**
- **問題：`excluded_*` 參數無效**
  - **解決**：確保 Crawl4AI 版本 ≥ 0.7.x。若無效，嘗試用更強的 `css_selector` 或 `target_elements` 來限定範圍。
- **問題：重要內容（如標題、價格）被誤殺**
  - **解決**：降低 `word_count_threshold` 的值，或檢查 `css_selector` / `target_elements` 是否圈選了正確的父容器。
- **問題：`PruningContentFilter` 移除了不想移除的格式（如鏈接）**
  - **解決**：這是 `PruningContentFilter` 的特性。若需保留格式，請改用 `BM25ContentFilter`。
- **問題：表格或列表被破壞**
  - **解決**：避免使用 `only_text: True`。檢查 `excluded_tags` 是否移除了 `table`, `tr`, `td`, `ul`, `li` 等標籤。

### 附錄 B: 版本相容性

- **推薦版本**：`Crawl4AI ≥ 0.7.x`。此版本修復了 `excluded_*` 參數的 bug 並改進了 `target_elements` 邏輯。
- **檢查版本**：
  ```python
  import crawl4ai
  print(f"Crawl4AI version: {crawl4ai.__version__}")
  ```
