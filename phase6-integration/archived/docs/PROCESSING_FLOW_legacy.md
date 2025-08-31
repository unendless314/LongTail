# Phase 6 - 處理流程設計

## 🔄 整體流程概覽

Phase 6 智能分析系統採用三階段處理流程，通過批量優化和智能爬蟲組合，實現高效且經濟的項目發現。

```
Step 1: 標題篩選 → Step 2: 內容獲取 → Step 3: 項目分析 → 結果輸出
   (批量50篇)      (多層爬蟲策略)    (深度AI分析)     (多格式)
```

契約與格式：
- 步驟間一律採用 JSON/JSONL，並以 JSON Schema 驗證（見 `docs/API_CONTRACTS.md`、`docs/api/*.schema.json`）。
- Step 2 大內容以檔案外掛，不嵌入 JSON（見 `docs/STORAGE_STRATEGY.md`）。

## 📊 Step 1: 智能標題篩選

### 處理目標
從 4000+ 篇文章標題中，快速篩選出可能包含項目資訊的候選文章。

### 批量處理策略
批量讀取最多50篇標題，一次 API 呼叫分析整批，大幅降低處理成本。

詳細實作參考：[`references/CRAWLER_RECIPES.md`](../references/CRAWLER_RECIPES.md#批量處理策略)

### 輸出範例
完整範例請參考：[`data/output/examples/step1_title_filter.jsonl`](../data/output/examples/step1_title_filter.jsonl)

### 篩選標準
- **進入 Step 2 條件**：relevance_score ≥ 7 分 OR urgency = "launch"/"breaking"
- **預期篩選率**：從 50 篇縮減到 5-10 篇高價值候選

### 成本效益
- **單篇處理成本**：~$0.001 × 50 = $0.05
- **批量處理成本**：~$0.01 (節省 80%)
- **每日處理 4000 篇**：~$0.80 vs $4.00 (節省 $3.20)

## 🕷️ Step 2: 智能內容獲取

### 🤖 合規性和效率優化

#### robots.txt 檢查
智能快取 robots.txt 內容，避免重複請求同一域名的合規性檢查。

詳細實作：[`references/CRAWLER_RECIPES.md`](../references/CRAWLER_RECIPES.md#robotstxt-合規性檢查)

#### 智能快取機制
智能快取機制支援 ETag 和 Last-Modified，避免重複爬取相同內容，包含過期檢查和 canonical URL 去重。

實作細節參考：[`references/CRAWLER_RECIPES.md#智能快取機制`](../references/CRAWLER_RECIPES.md#智能快取機制)

#### 快取生命週期管理
定期清理快取系統，按時間和容量大小進行管理，確保儲存空間高效利用。

實作細節參考：[`references/CRAWLER_RECIPES.md#快取生命週期管理`](../references/CRAWLER_RECIPES.md#快取生命週期管理)

#### 快取策略建議
針對不同內容類型制定差異化快取策略：新聞媒體短期快取、技術文檔長期快取，平衡儲存成本和爬取效率。

配置參考：[`references/CRAWLER_RECIPES.md#快取策略配置`](../references/CRAWLER_RECIPES.md#快取策略配置)

#### 域名級速率限制
針對不同域名設置個別的延遲和併發限制，確保爬蟲行為符合各網站的使用條款。

實作細節參考：[`references/CRAWLER_RECIPES.md#域名速率限制`](../references/CRAWLER_RECIPES.md#域名速率限制)

## 🕷️ Step 2: 多層爬蟲策略

### MVP 階段：雙層策略（簡化）
**降低複雜度，專注核心功能**

MVP 階段採用 Crawl4AI 主力爬蟲配合 requests + BeautifulSoup 備用策略，在簡化架構的同時確保高可用性。

實作細節參考：[`references/CRAWLER_RECIPES.md#雙層爬蟲策略`](../references/CRAWLER_RECIPES.md#雙層爬蟲策略)

### 生產階段：雙層策略（簡化）
**高成功率，Crawl4AI 內建 Playwright 支援**

生產階段利用 Crawl4AI 的內建 Playwright 支援處理動態內容，配合傳統爬蟲作為備用，達到 >95% 成功率。

實作細節參考：[`references/CRAWLER_RECIPES.md#生產級爬蟲策略`](../references/CRAWLER_RECIPES.md#生產級爬蟲策略)

#### Layer 1: Crawl4AI (主力)
Crawl4AI 提供 LLM 友好的 Markdown 輸出，自動移除廣告內容和清理 HTML 標籤，支援 JavaScript 渲染。

**優勢**：
- 輸出格式對 LLM 友好
- 自動清理廣告和無關內容
- 支援 JavaScript 渲染

#### Layer 2: Traditional Crawler (備用)
傳統爬蟲使用 requests + BeautifulSoup 處理靜態 HTML 頁面，作為 Crawl4AI 失敗時的降級選項。

**適用場景**：
- Crawl4AI 失敗時的降級選項
- 靜態 HTML 頁面
- 低延遲需求


### 內容處理流程
1. **URL 驗證**：檢查 URL 有效性
2. **主力嘗試**：Crawl4AI 獲取內容
3. **品質檢查**：內容長度 > 100 字符
4. **降級處理**：失敗則依序嘗試 Layer 2/3
5. **內容清理**：移除廣告、導航等無關內容
6. **長度限制**：截斷至 50k 字符以內

### 成功率目標
- **Crawl4AI**: ~90% 成功率（內建 Playwright 支援）
- **Traditional**: ~5% 補充
- **總成功率**: >95%

## 🧠 Step 3: 深度項目分析

### AI 分析流程
對 Step 2 成功獲取內容的文章進行深度分析。

#### 分析提示詞設計
AI 分析使用結構化提示詞，要求提取項目名稱、類型、階段、官網等 10 項關鍵資訊，並以 JSON 格式輸出。

完整提示詞範本參考：[`references/CRAWLER_RECIPES.md#AI分析提示詞`](../references/CRAWLER_RECIPES.md#AI分析提示詞)

#### 輸出結構化資料
分析結果以標準化 JSON 格式輸出，包含項目基本資訊、分析結果和來源引用。

完整輸出格式範例：[`data/output/examples/step3_project_analysis.json`](../data/output/examples/step3_project_analysis.json)

### 品質控制機制

#### 自動驗證
自動驗證機制檢查項目資料的完整性，包含名稱存在、分類有效、信心度門檻和描述長度等品質指標。

實作細節參考：[`references/CRAWLER_RECIPES.md#資料驗證機制`](../references/CRAWLER_RECIPES.md#資料驗證機制)

#### 去重邏輯
基於項目名稱和官網 URL 進行智能去重，使用標準化比對避免重複項目。

實作細節參考：[`references/CRAWLER_RECIPES.md#項目去重邏輯`](../references/CRAWLER_RECIPES.md#項目去重邏輯)

## 🔄 Luigi 工作流編排

### 任務依賴圖
Luigi 工作流定義三個主要任務：TitleFilterTask → ContentCrawlTask → ProjectAnalysisTask，透過 requires() 方法建立依賴關係。

完整任務定義參考：[`references/CRAWLER_RECIPES.md#Luigi任務編排`](../references/CRAWLER_RECIPES.md#Luigi任務編排)

### Luigi 核心特性

#### 🔄 自動狀態管理
Luigi 透過檢查 output() 檔案是否存在來自動判斷任務完成狀態，無需手動管理任務狀態。

#### ⚡ 冪等性保證
**核心概念**：重複執行同一任務，結果不變，不會浪費資源。第一次執行處理並生成輸出，第二次執行檢查到輸出已存在則自動跳過，節省 API 成本。

#### 🎯 斷點續傳機制
流程中斷後重新啟動時，已完成的任務自動跳過，未完成的任務從頭開始，待執行的任務等待前置條件完成。

#### 🔒 原子性操作
任務執行採用「寫入臨時檔案 → 原子性重命名」模式，確保任務要麼完全成功，要麼完全失敗，避免部分完成狀態。

實作細節參考：[`references/CRAWLER_RECIPES.md#原子性任務操作`](../references/CRAWLER_RECIPES.md#原子性任務操作)

#### 📊 狀態持久化
Luigi 將所有任務狀態存儲在：
```
data/checkpoints/
├── title_filter_batch_1.json    # Step 1 結果
├── content_crawl_batch_1.json   # Step 2 結果  
├── project_analysis_final.json  # Step 3 結果
└── luigi_state/                 # Luigi 內部狀態
    ├── task_history
    └── worker_state
```

## 📊 性能指標和監控

### 處理效率指標
系統監控指標包括：Step 1 處理吞吐量、Step 2 爬取成功率、Step 3 分析準確率、完整流程耗時和每項目發現成本。

### 品質指標
```python
QUALITY_METRICS = {
    'projects_discovered': '發現項目數',
    'high_confidence_ratio': '高信心度比例',
    'duplicate_rate': '重複項目比例', 
    'false_positive_estimate': '假陽性估計',
    'coverage_completeness': '覆蓋完整度',
}
```

### 成本追蹤
```python
COST_TRACKING = {
    'api_calls_total': 'API 呼叫總數',
    'tokens_consumed': 'Token 消耗量',
    'cost_breakdown': {
        'step1_cost': 'Step 1 成本',
        'step3_cost': 'Step 3 成本', 
        'crawler_cost': '爬蟲成本',
    },
    'budget_utilization': '預算使用率',
}
```

## 🎯 處理模式配置

### Economy 模式（最低成本）
```python
ECONOMY_MODE = {
    'batch_size': 50,           # 最大批量處理
    'step1_threshold': 8,       # 較高門檻，減少後續處理量
    'crawler_timeout': 15,      # 較短超時，快速失敗
    'step3_batch_size': 10,     # 較大批量分析
    'expected_cost': '$20-30',
    'expected_discoveries': '15-25 projects'
}
```

### Balanced 模式（平衡性價比）
```python
BALANCED_MODE = {
    'batch_size': 20,           # 中等批量處理
    'step1_threshold': 7,       # 標準門檻
    'crawler_timeout': 30,      # 標準超時
    'step3_batch_size': 5,      # 中等批量分析
    'expected_cost': '$40-60',
    'expected_discoveries': '25-35 projects'
}
```

### Precision 模式（最高精度）
逐篇處理（批量 1）、較低篩選門檻（長6分）、長超時設定（60秒），預期成本 $80-120，發現 35-50 個項目。

## 🚨 錯誤處理和恢復

### 常見錯誤類型
1. **API 限流**：OpenAI API 呼叫過於頻繁
2. **網路超時**：爬蟲請求超時
3. **內容解析失敗**：網頁結構異常
4. **預算耗盡**：API 成本超過設定上限

### 自動恢復策略
錯誤恢復策略包括：API 限流採用指數退缩重試、爬蟲超時使用備用鏈、解析錯誤跳過並記錄（最多5%）、預算超支優雅停止並儲存檢查點。

完整配置參考：[`references/CRAWLER_RECIPES.md#錯誤處理策略`](../references/CRAWLER_RECIPES.md#錯誤處理策略)
