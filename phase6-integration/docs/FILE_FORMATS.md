# Phase 6 - 檔案格式規範

## 📂 輸入格式

### ⚠️ 待定義：Phase 1 輸出格式

**當前狀況**：Phase 1 的實際 CSV 匯出格式尚未確認，需要實際開發時根據以下步驟確定：

1. **檢查 Phase 1 Web 介面**：查看實際的 CSV 匯出功能
2. **分析真實資料結構**：了解實際包含哪些欄位
3. **確認資料品質**：檢查編碼、格式、完整性
4. **更新本文檔**：根據真實格式更新 DataSource 實現

### 預期包含的資訊（待驗證）
- 文章標題
- 文章 URL  
- 發布時間
- 來源媒體
- 內容摘要或全文
- 其他元資料（RSS 來源、分類等）

**TODO**：開發開始時，先從 Phase 1 匯出實際 CSV 檔案，再回來更新此部分。

### JSONL 格式（生產階段 - 待確認）

**同樣待定義**，JSONL 格式會根據 Phase 1 的實際輸出調整，但預期會包含更完整的結構化資訊。

## 📊 輸出格式

### ⚠️ 待設計：項目發現結果格式

**當前狀況**：Phase 6 的輸出格式還在設計階段，需要根據以下因素確定：

1. **使用者需求**：實際需要哪些項目資訊？
2. **AI 分析能力**：模型能穩定提取哪些欄位？
3. **後續處理**：如何與其他系統整合？
4. **存儲需求**：本地存儲 vs 匯出 vs API？

### 可能的輸出欄位（待確認）
- 項目基本資訊：名稱、官網、簡介
- 分類標籤：DeFi、NFT、Gaming 等
- 項目階段：概念、測試、主網等
- 技術資訊：區塊鏈、代幣符號等
- 分析結果：信心度、時效性等
- 來源追蹤：發現來源、時間等

**TODO**：MVP 開發時根據實際 AI 分析效果，確定最終輸出格式。

#### JSONL 格式（生產階段）
```jsonl
{"id":"proj_001","name":"DeFiProtocol","category":"DeFi","stage":"TestNet","description":"New DeFi protocol for lending","official_website":"https://example.com","token_symbol":"DEFI","blockchain":"Ethereum","discovered_at":"2024-01-15T10:30:00Z","confidence_score":0.85,"timing_sensitivity":"High","source_articles":["https://article1.com","https://article2.com"],"tags":["lending","yield-farming"],"analysis":{"innovation_level":"High","market_potential":"Medium","technical_complexity":"High"}}
{"id":"proj_002","name":"GameFi","category":"Gaming","stage":"MainNet","description":"Blockchain gaming platform","official_website":"https://gamefi.com","token_symbol":"GAME","blockchain":"Polygon","discovered_at":"2024-01-16T14:20:00Z","confidence_score":0.72,"timing_sensitivity":"Medium","source_articles":["https://article3.com"],"tags":["gaming","nft"],"analysis":{"innovation_level":"Medium","market_potential":"High","technical_complexity":"Medium"}}
```

#### JSON 格式（完整結構化）
```json
{
  "metadata": {
    "generated_at": "2024-01-17T09:00:00Z",
    "phase6_version": "1.0.0",
    "total_projects": 2,
    "processing_summary": {
      "articles_analyzed": 4000,
      "projects_discovered": 2,
      "cost_consumed": 23.45,
      "processing_time": "02:34:12"
    }
  },
  "projects": [
    {
      "id": "proj_001",
      "name": "DeFiProtocol",
      "category": "DeFi",
      "stage": "TestNet",
      "description": "New DeFi protocol for lending",
      "official_website": "https://example.com",
      "token_symbol": "DEFI",
      "blockchain": "Ethereum",
      "discovered_at": "2024-01-15T10:30:00Z",
      "confidence_score": 0.85,
      "timing_sensitivity": "High",
      "source_articles": [
        {
          "url": "https://article1.com",
          "title": "New DeFi Protocol Launches",
          "published_at": "2024-01-15T10:30:00Z",
          "relevance_score": 0.9
        }
      ],
      "tags": ["lending", "yield-farming"],
      "analysis": {
        "innovation_level": "High",
        "market_potential": "Medium", 
        "technical_complexity": "High",
        "competitive_analysis": "Few direct competitors in this niche",
        "action_recommendation": "Monitor for mainnet launch timeline"
      }
    }
  ]
}
```

## 🐛 除錯和日誌格式

### 處理日誌（JSONL格式）
```jsonl
{"timestamp":"2024-01-15T10:30:00Z","article_url":"https://article1.com","processing_stage":"title_filter","status":"success","api_cost":0.002,"processing_time":1.2,"batch_id":"batch_001"}
{"timestamp":"2024-01-15T10:31:00Z","article_url":"https://article2.com","processing_stage":"content_crawl","status":"success","crawler_used":"crawl4ai","content_length":1024,"processing_time":3.5,"batch_id":"batch_001"}
{"timestamp":"2024-01-15T10:32:00Z","article_url":"https://article3.com","processing_stage":"content_analysis","status":"success","api_cost":0.015,"tokens_used":1024,"processing_time":2.8,"batch_id":"batch_001"}
{"timestamp":"2024-01-15T10:33:00Z","article_url":"https://article4.com","processing_stage":"content_crawl","status":"failed","error":"timeout","retry_count":3,"processing_time":30.0,"batch_id":"batch_001"}
```

### 成本分析報告（CSV格式）
```csv
batch_id,article_count,title_filter_cost,content_analysis_cost,total_cost,processing_time,success_rate,projects_discovered
batch_001,50,0.10,2.30,2.40,45,96%,3
batch_002,50,0.12,2.45,2.57,52,94%,2
batch_003,47,0.11,2.20,2.31,48,100%,4
```

### 失敗案例分析（CSV格式）
```csv
article_url,error_type,error_message,retry_count,final_status,processing_stage
https://article1.com,timeout,"Request timeout after 30s",3,failed,content_crawl
https://article2.com,encoding,"UnicodeDecodeError in content",1,skipped,content_analysis
https://article3.com,rate_limit,"API rate limit exceeded",2,success,content_analysis
```

## 📁 檔案命名規範

### 輸入檔案
```
data/input/
├── articles_20240115.csv          # 日期格式的輸入檔案
├── articles_20240115.jsonl        # JSONL 版本
└── articles_latest.csv            # 最新版本連結
```

### 輸出檔案
```
data/output/
├── projects_20240115_140530.csv   # 時間戳格式：YYYYMMDD_HHMMSS
├── projects_20240115_140530.json  # 相同時間戳的不同格式
└── projects_20240115_140530.jsonl
```

### 除錯檔案
```
debug/
├── batch_0_50_20240115.csv        # 批次檔案：batch_{offset}_{size}_{date}
├── batch_50_50_20240115.csv
├── processing_log_20240115.jsonl  # 處理日誌
├── cost_analysis_20240115.csv     # 成本分析
└── failed_cases_20240115.csv      # 失敗案例
```

### 日誌檔案
```
logs/
├── phase6_20240115.log            # 應用程式日誌
├── error_20240115.log             # 錯誤日誌
└── performance_20240115.log       # 性能日誌
```

## 🔄 檔案輪轉策略

### 自動清理規則
- **除錯檔案**：保留最近 7 天
- **處理日誌**：保留最近 30 天  
- **輸出結果**：永久保留（使用者手動管理）
- **應用程式日誌**：保留最近 14 天，超過 10MB 自動輪轉

### 備份策略
```
backups/
├── 2024-01/                       # 按月份組織
│   ├── projects_20240115.csv
│   └── processing_logs_20240115.jsonl
└── 2024-02/
```

## ⚠️ 檔案格式注意事項

### CSV 格式限制
1. **編碼問題**：包含特殊字符的內容可能顯示異常
2. **逗號衝突**：內容中的逗號需要用引號包圍
3. **換行處理**：內容中的換行符會影響格式
4. **大小限制**：Excel 最多支援 1,048,576 行

### JSONL 格式優勢
1. **串流處理**：可以逐行讀取，記憶體效率高
2. **結構完整**：支援複雜的嵌套資料結構
3. **工具相容**：可用 jq、grep 等工具處理
4. **Unicode 安全**：完美支援各種語言字符

### 檔案大小估算
- **CSV 輸入**：4000 篇文章約 50-100MB
- **JSONL 輸入**：相同內容約 80-150MB（包含更多結構資訊）
- **輸出結果**：發現的項目通常 <1MB
- **除錯檔案**：可能達到輸入檔案的 2-3 倍