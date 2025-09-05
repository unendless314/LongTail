# Phase 8 系統改善路線圖

## 概述
本文檔記錄 Phase 8 智能篩選系統的各項改善計劃，包括性能優化、功能擴展、穩定性提升等多個方向。

---

## 改善項目 #0: 配置系統演進（已啟動）

### 當前狀態（完成）
- 薄殼化 `config.py`，核心移至 `config_pkg/`（`core.py`/`cli_tools.py`）
- 原子化熱重載：驗證通過才套用，失敗不污染現況
- 常數中心化：`ENV_KEYS/DEFAULTS`，消除預設值漂移
- `.env.sample` 與程式預設對齊
- 新增 `utils.config_loader.reload_config()` 便利函數

### 下一步（低風險、可分段）
- 模組細分（內部）：
  - `parsers.py`（.env 解析）
  - `validators.py`（跨領域驗證，含數值範圍）
  - `constants.py`（依領域拆分 ENV/DEFAULTS 並合併）
  - `domains/`（`llm.py`, `processing.py`, `rss.py`, `storage.py`, `security.py`, `logging.py`, 未來 `stage2.py`）
- 輸出結構型別：以 `TypedDict`/`dataclass` 強化 `get_*_config` 的可讀性
- 測試：為解析/驗證/重載建立黃金用例與快照輸出

### 驗收標準
- 對外介面與 CLI 不變；現有測試全通過
- 內聚清晰：單檔 < 300 行、職責明確、無重複預設
- 新增 Stage 2 配置不需修改既有模組（以 registry/接口擴展）

### 風險與緩解
- 風險：拆分導致行為漂移 → 緩解：先加測試再搬運、逐步小步提交
- 風險：路徑導入異常 → 緩解：持續以 `utils.config_loader` 為建議入口

## 改善項目 #1: 並行處理升級

## 當前狀態 (MVP)
- **單線程處理**：階段1和階段2都是序列處理
- **批次大小**：階段1(50篇)，階段2(10篇)
- **處理速度**：階段2約 5-8 分鐘/10篇

## 升級目標
- **3-5倍加速**：階段2從 50-80分鐘/10篇 → 15-25分鐘/10篇
- **成本優化**：通過並行請求降低單篇 API 成本
- **穩定性**：保持錯誤處理和恢復機制

## 階段性升級路徑

### 第一階段：API 並行化 (Phase 8.1)
**目標**：在現有架構下實現 LLM API 並行調用

```python
import asyncio
import aiohttp
from typing import List, Dict
import concurrent.futures

class ParallelStage2Processor:
    def __init__(self, max_concurrent: int = 3):
        self.max_concurrent = max_concurrent
        self.semaphore = asyncio.Semaphore(max_concurrent)
    
    async def process_batch_parallel(self, articles: List[Dict]) -> List[Dict]:
        """並行處理文章批次"""
        tasks = []
        for article in articles:
            task = self.process_single_article(article)
            tasks.append(task)
        
        # 等待所有任務完成
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return self._handle_parallel_results(results, articles)
    
    async def process_single_article(self, article: Dict) -> Dict:
        """單篇文章異步處理"""
        async with self.semaphore:  # 限制並發數
            try:
                # 載入內容（可能需要 WebFetch）
                content = await self._load_content_async(article)
                
                # LLM API 並行調用
                result = await self._llm_analyze_async(content, article)
                
                return result
            except Exception as e:
                return {'article_id': article['id'], 'status': 'error', 'error': str(e)}
```

**升級重點**：
- 限制並發數（避免 API 限速）
- 保留錯誤處理機制
- WebFetch 並行化

**預期效果**：階段2處理時間減少 50-60%

### 第二階段：架構重構 (Phase 8.2)
**目標**：生產級並行架構

```python
from celery import Celery
import redis

# 使用 Celery 分布式任務隊列
app = Celery('phase8', broker='redis://localhost:6379')

@app.task(bind=True, max_retries=3)
def analyze_article_task(self, article_data: Dict) -> Dict:
    """Celery 任務：分析單篇文章"""
    try:
        analyzer = Stage2Analyzer(llm_client, content_loader, webfetch_client)
        result = analyzer.analyze_article(article_data['id'], 'data/index.db')
        return result
    except Exception as e:
        # 自動重試機制
        raise self.retry(countdown=60, exc=e)

class DistributedProcessor:
    def submit_batch(self, articles: List[Dict]) -> str:
        """提交批次到分布式隊列"""
        batch_id = str(uuid.uuid4())
        
        # 創建任務組
        job_group = group(
            analyze_article_task.s(article) 
            for article in articles
        )
        
        # 異步執行
        result = job_group.apply_async()
        
        # 保存批次追蹤資訊
        self._save_batch_tracking(batch_id, result.id)
        
        return batch_id
```

**基礎設施需求**：
- Redis/RabbitMQ 消息隊列
- 多個 Worker 程序
- 監控和重試機制

**預期效果**：支援大規模並行處理，線性擴展能力

### 第三階段：智能優化 (Phase 8.3)
**目標**：自適應並行策略

```python
class AdaptiveParallelProcessor:
    def __init__(self):
        self.performance_history = []
        self.current_concurrency = 3
        self.api_rate_limits = {}
    
    def optimize_concurrency(self):
        """基於歷史表現調整並發數"""
        recent_perf = self.performance_history[-10:]
        
        if self._is_rate_limited():
            self.current_concurrency = max(1, self.current_concurrency - 1)
        elif self._is_underutilized():
            self.current_concurrency = min(10, self.current_concurrency + 1)
    
    def smart_batch_splitting(self, articles: List[Dict]) -> List[List[Dict]]:
        """智能批次分割"""
        # 基於文章複雜度分組
        simple_articles = []
        complex_articles = []
        
        for article in articles:
            content_length = len(article.get('lead', ''))
            if content_length > 500:
                complex_articles.append(article)
            else:
                simple_articles.append(article)
        
        # 複雜文章小批次，簡單文章大批次
        batches = []
        batches.extend(self._split_into_batches(simple_articles, batch_size=8))
        batches.extend(self._split_into_batches(complex_articles, batch_size=3))
        
        return batches
```

## 性能指標對比

| 處理方式 | 階段2時間/10篇 | 並發數 | API成本 | 穩定性 |
|---------|-------------|--------|---------|---------|
| MVP (單線程) | 50-80分鐘 | 1 | 基準 | 高 |
| Phase 8.1 | 20-30分鐘 | 3-5 | -10% | 中 |
| Phase 8.2 | 10-15分鐘 | 10+ | -20% | 高 |
| Phase 8.3 | 8-12分鐘 | 自適應 | -30% | 高 |

## 升級實施建議

### MVP → Phase 8.1 (優先級：高)
**觸發條件**：文章數量 >1000 篇或用戶反饋處理速度慢
**實施時間**：1-2週
**風險**：API 限速風險（可控）

### Phase 8.1 → Phase 8.2 (優先級：中)
**觸發條件**：需要處理 >10K 篇文章或多用戶場景
**實施時間**：3-4週
**風險**：架構複雜度增加

### Phase 8.2 → Phase 8.3 (優先級：低)
**觸發條件**：成本優化需求或極大規模處理
**實施時間**：2-3週
**風險**：過度優化可能影響穩定性

## 向前相容性保證

所有升級階段都將：
1. **保持現有 API**：不破壞現有代碼接口
2. **支援降級**：可以回退到單線程模式
3. **保留配置**：通過配置文件控制並行度
4. **兼容錯誤處理**：維持現有的錯誤處理策略

## 監控和調試

### 關鍵監控指標
```python
class ParallelProcessingMonitor:
    def track_performance(self):
        return {
            'concurrent_tasks': self.get_active_tasks(),
            'avg_processing_time': self.calculate_avg_time(),
            'api_rate_limit_hits': self.count_rate_limits(),
            'error_rate': self.calculate_error_rate(),
            'cost_per_article': self.calculate_cost_efficiency()
        }
```

### 調試工具
- 並行任務可視化面板
- API 調用速率監控
- 錯誤聚合分析
- 性能瓶頸識別

---

**建議**：先完成 MVP 驗證核心功能，再根據實際需求選擇合適的並行化階段。

---

## 未來改善項目預留

### 改善項目 #2: [待規劃]
_預留空間給未來的改善需求_

### 改善項目 #3: [待規劃] 
_預留空間給未來的改善需求_

---

## 改善項目管理

### 優先級評估準則
- **P0 (緊急)**：影響系統基本功能，必須立即處理
- **P1 (高)**：顯著提升用戶體驗或處理效率  
- **P2 (中)**：優化成本或維護性
- **P3 (低)**：功能增強或未來準備

### 實施時機
- **MVP 階段**：只處理 P0 問題
- **穩定運行後**：根據實際使用情況決定 P1/P2 項目
- **規模化需求**：觸發 P1 性能改善項目

### 版本規劃
- **Phase 8.0**：MVP 基礎功能
- **Phase 8.1**：第一輪改善（通常是性能優化）
- **Phase 8.2**：第二輪改善（通常是功能擴展）
- **Phase 8.x**：持續改善和優化
