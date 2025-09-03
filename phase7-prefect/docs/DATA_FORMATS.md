# Phase 7 數據交換格式

## 概述

Phase 7 採用現代化的 JSON 格式，專為 Prefect 工作流框架優化設計，充分利用 Prefect 的原生監控和管理能力。

## 設計原則

### Prefect 原生優化
- **充分整合**：利用 Prefect UI 提供的 worker、timestamps、統計等追蹤
- **現代化設計**：基於 2024-2025 年 Prefect 最佳實踐
- **業務專注**：只保留核心業務數據，讓框架處理基礎設施層面

### 檔案傳遞策略
- **任務間傳遞**：檔案路徑，避免 Prefect 記憶體問題
- **檔案格式**：統一使用 JSON，簡潔高效
- **命名規則**：清晰的 `{step}_{timestamp}.json` 格式

## Step 1: AI 標題篩選

### 輸入
- **格式**：Phase 1 CSV 檔案路徑
- **必要欄位**：`title`, `link`, `published_date`, `description`

### 輸出格式
```json
{
  "metadata": {
    "schema_version": "7.0.0",
    "generated_at": "2025-01-03T10:00:00Z",
    "run_id": "20250103-100000-abc123",
    "input_file": "data/input/phase1_articles.csv",
    "total_input": 4000,
    "total_filtered": 485
  },
  "relevant_articles": [
    {
      "id": 1,
      "title": "New DeFi Protocol Launches on Arbitrum",
      "url": "https://example.com/defi-news",
      "publish_time": "2025-01-03T09:00:00Z",
      "source": "CryptoNews",
      "description": "A revolutionary DeFi protocol...",
      "relevance_score": 8.5,
      "confidence": "high",
      "urgency": "launch",
      "project_name": "ArbiDeFi",
      "reasoning": "High relevance due to new project launch announcement"
    }
  ]
}
```

### 檔案路徑
```
data/output/{run_id}/step1_filtered_{timestamp}.json
```

## Step 2: 內容爬取

### 輸入
- **格式**：Step 1 JSON 檔案路徑
- **處理**：讀取 `relevant_articles` 陣列

### 輸出格式
```json
{
  "metadata": {
    "schema_version": "7.0.0",
    "generated_at": "2025-01-03T10:05:00Z",
    "run_id": "20250103-100000-abc123",
    "input_file": "data/output/20250103-100000-abc123/step1_filtered_20250103-100000.json",
    "total_articles": 485,
    "successful_crawls": 462,
    "failed_crawls": 23
  },
  "crawled_articles": [
    {
      "id": 1,
      "title": "New DeFi Protocol Launches on Arbitrum",
      "url": "https://example.com/defi-news",
      "publish_time": "2025-01-03T09:00:00Z",
      "source": "CryptoNews",
      "content": "Full article content extracted here...",
      "content_length": 2847,
      "crawl_status": "success",
      "crawl_method": "crawl4ai",
      "crawl_timestamp": "2025-01-03T10:05:15Z",
      "relevance_score": 8.5,
      "confidence": "high",
      "project_name": "ArbiDeFi"
    },
    {
      "id": 2,
      "title": "Failed Article Example",
      "url": "https://example.com/blocked",
      "crawl_status": "failed",
      "crawl_method": "requests",
      "crawl_error": "HTTP 403 Forbidden",
      "content": "",
      "content_length": 0
    }
  ]
}
```

### 檔案路徑
```
data/output/{run_id}/step2_crawled_{timestamp}.json
```

## Step 3: 項目分析

### 輸入
- **格式**：Step 2 JSON 檔案路徑
- **處理**：讀取 `crawled_articles` 中成功爬取的文章

### 輸出格式
```json
{
  "metadata": {
    "schema_version": "7.0.0",
    "generated_at": "2025-01-03T10:15:00Z",
    "run_id": "20250103-100000-abc123",
    "input_file": "data/output/20250103-100000-abc123/step2_crawled_20250103-100005.json",
    "articles_analyzed": 462,
    "projects_discovered": 28,
    "high_confidence": 12,
    "medium_confidence": 16,
    "low_confidence": 0
  },
  "discovered_projects": [
    {
      "id": "proj_001",
      "name": "ArbiDeFi",
      "symbol": "ARBIDEFI",
      "category": "DeFi",
      "description": "A revolutionary DeFi protocol on Arbitrum...",
      "confidence_score": 0.92,
      "confidence_level": "high",
      "source_articles": [1, 5, 12],
      "discovered_at": "2025-01-03T10:15:00Z",
      "key_features": ["Cross-chain", "Yield farming", "Governance token"],
      "risk_level": "medium",
      "investment_thesis": "Strong technical team and innovative approach to...",
      "official_links": {
        "website": "https://arbidefi.io",
        "twitter": "https://twitter.com/arbidefi",
        "github": "https://github.com/arbidefi"
      }
    }
  ]
}
```

### 檔案路徑
```
data/output/{run_id}/step3_projects_{timestamp}.json
```

## 預算報告

### 格式
```json
{
  "run_id": "20250103-100000-abc123",
  "max_budget": 50.0,
  "total_spent": 23.45,
  "remaining_budget": 26.55,
  "utilization_pct": 46.9,
  "transactions": [
    {
      "timestamp": "2025-01-03T10:00:30Z",
      "step": "step1",
      "description": "Title filtering batch 1-500",
      "model": "gpt-4o-mini",
      "tokens_in": 12000,
      "tokens_out": 800,
      "cost_usd": 0.65
    },
    {
      "timestamp": "2025-01-03T10:15:45Z",
      "step": "step3",
      "description": "Project analysis batch 1-100",
      "model": "gpt-4o-mini", 
      "tokens_in": 45000,
      "tokens_out": 3200,
      "cost_usd": 2.30
    }
  ],
  "generated_at": "2025-01-03T10:20:00Z"
}
```

### 檔案路徑
```
data/output/{run_id}/budget_report.json
```

## 運行元數據

### 格式
```json
{
  "run_id": "20250103-100000-abc123",
  "started_at": "2025-01-03T10:00:00Z",
  "completed_at": "2025-01-03T10:20:00Z",
  "duration_seconds": 1200,
  "status": "completed",
  "input_file": "data/input/phase1_articles.csv",
  "dry_run": false,
  "config": {
    "max_budget": 50.0,
    "openai_model": "gpt-4o-mini",
    "enable_crawl4ai": true
  },
  "summary": {
    "articles_processed": 4000,
    "articles_filtered": 485,
    "articles_crawled": 462,
    "projects_discovered": 28,
    "budget_used": 23.45
  }
}
```

### 檔案路徑
```
data/output/{run_id}/run_metadata.json
```

## Prefect 任務介面

### 任務簽名範例
```python
@task(name="AI Title Filtering")
def filter_articles_by_title(input_csv_path: str, run_id: str, config: dict) -> str:
    """
    AI 標題篩選任務
    
    Args:
        input_csv_path: Phase 1 CSV 檔案路徑
        run_id: 運行 ID
        config: 配置參數
        
    Returns:
        str: Step 1 JSON 輸出檔案路徑
    """
    pass

@task(name="Content Crawling")
def crawl_articles(step1_output_path: str, config: dict) -> str:
    """
    內容爬取任務
    
    Args:
        step1_output_path: Step 1 JSON 檔案路徑
        config: 配置參數
        
    Returns:
        str: Step 2 JSON 輸出檔案路徑
    """
    pass

@task(name="Project Analysis")
def analyze_projects(step2_output_path: str, config: dict) -> str:
    """
    項目分析任務
    
    Args:
        step2_output_path: Step 2 JSON 檔案路徑
        config: 配置參數
        
    Returns:
        str: Step 3 JSON 輸出檔案路徑
    """
    pass
```

## 與 Phase 6 差異

### 簡化項目
- ❌ **複雜 producer 標識**：Prefect UI 已提供
- ❌ **JSONL + Sidecar**：統一使用 JSON
- ❌ **外掛存儲三元組**：內容直接存於 JSON
- ❌ **跨運行索引**：MVP 階段暫不需要
- ❌ **詳細 params 追蹤**：Prefect 監控已覆蓋
- ❌ **複雜檔名規則**：簡化為可讀格式

### 保持相容
- ✅ **核心欄位名稱**：`metadata`, `relevant_articles`, `discovered_projects`
- ✅ **必要屬性**：`id`, `title`, `url`, `relevance_score` 等  
- ✅ **時區規範**：所有時間戳含時區（UTC）
- ✅ **Schema 版本**：支援版本追蹤（7.0.0）

## 驗證和測試

### 格式驗證
```bash
# 驗證 JSON 格式
cat data/output/{run_id}/step1_filtered_{timestamp}.json | jq empty

# 檢查必要欄位
cat data/output/{run_id}/step1_filtered_{timestamp}.json | jq '.metadata.run_id'
```

### 檔案檢查
```bash
# 檢查輸出目錄結構
ls -la data/output/{run_id}/

# 驗證檔案完整性
find data/output/{run_id}/ -name "*.json" -exec jq empty {} \;