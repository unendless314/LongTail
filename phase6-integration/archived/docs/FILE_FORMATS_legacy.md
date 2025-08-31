# Phase 6 - 檔案格式規範

註記：步驟間交換契約已以 JSON Schema 形式固定，詳見 `docs/API_CONTRACTS.md` 與 `docs/api/*.schema.json`。CSV 僅作人類友好邊界輸入/輸出，非中間格式。

## 📂 輸入格式

### Phase 1 輸出（CSV）
依據目前實例（如 `all_projects_2025-08-28.csv`），信任欄位：`ID, 文章標題, 文章URL, 發布時間, 來源`；其餘（項目名稱/關鍵詞/信心度）僅供除錯參考，Step 1 由 AI 重估。對應 Step 1 輸入契約請見 `docs/api/STEP1_TITLE_FILTER.schema.json` 中每筆 `relevant_articles` 的必要欄位。

### 中間格式（Step 1–3）
中間資料一律使用 JSON/JSONL：
- Step 1 → Step 2：`docs/api/STEP1_TITLE_FILTER.schema.json`
- Step 2 → Step 3：`docs/api/STEP2_CONTENT_CRAWL.schema.json`
- Step 3 Output：`docs/api/STEP3_PROJECTS.schema.json`
並包含 `metadata.schema_version/producer/generated_at/run_id/input_file/params`。

### JSONL 格式（生產建議）
Step 2 建議使用 JSONL（串流處理）；大內容不嵌入，改以 `content_path + checksum_sha256 + text_length (+ preview)` 外掛（見 `docs/STORAGE_STRATEGY.md`）。

## 📊 輸出格式

### 項目發現結果格式
詳見 `docs/api/STEP3_PROJECTS.schema.json` 與 `docs/API_CONTRACTS.md`。包含核心欄位（`id,name,description,confidence_score,discovered_at`）及可選分類、階段、血緣 `source_refs` 等。

#### JSONL 格式（生產階段）
```jsonl
{"id":"proj_001","name":"DefiProtocol","category":"defi","stage":"testnet","description":"New DeFi protocol for lending","official_website":"https://example.com","token_symbol":"DEFI","discovered_at":"2024-01-15T10:30:00Z","confidence_score":0.85,"timing_sensitivity":"hot","source_refs":[{"article_id":123,"url":"https://example.com/defi-protocol-launch","title":"New DeFi Protocol Launches on Ethereum"}],"tags":["lending","yield-farming"],"analysis":{"innovation_level":"high","market_potential":"medium","technical_complexity":"high"}}

{"id":"proj_002","name":"GameFiPlatform","category":"gaming","stage":"mainnet","description":"Blockchain gaming platform","official_website":"https://gamefi.com","token_symbol":"GAME","discovered_at":"2024-01-16T14:20:00Z","confidence_score":0.72,"timing_sensitivity":"normal","source_refs":[{"article_id":456,"url":"https://example.com/gamefi-funding","title":"GameFi Platform Raises $10M Series A"}],"tags":["gaming","nft"],"analysis": {"innovation_level":"medium","market_potential":"high","technical_complexity":"medium"}}
```
完整範例請參考：[`data/output/examples/step2.jsonl`](../data/output/examples/step2.jsonl)

#### JSON 格式（完整結構化）
{
  "metadata": {
    "schema_version": "1.0.0",
    "producer": "phase6:project_analysis_task",
    "generated_at": "2024-01-17T09:00:00Z",
    "run_id": "20240117T090000Z-abc123",
    "input_file": "data/input/articles.csv",
    "params": {
      "processing_mode": "balanced",
      "budget": 50.0,
      "dry_run": false
    }
  },
  "projects": [
    {
      "id": "proj_001",
      "name": "DeFiProtocol",
      "category": "defi",
      "stage": "testnet",
      "description": "New DeFi protocol for lending",
      "official_website": "https://example.com",
      "token_symbol": "DEFI",
      "discovered_at": "2024-01-15T10:30:00Z",
      "confidence_score": 0.85,
      "timing_sensitivity": "hot",
      "source_refs": [
        {
          "article_id": 123,
          "url": "https://example.com/defi-protocol-launch",
          "title": "New DeFi Protocol Launches on Ethereum"
        }
      ],
      "tags": ["lending", "yield-farming"],
      "analysis": {
        "innovation_level": "high",
        "market_potential": "medium",
        "technical_complexity": "high",
        "competitive_analysis": "Few direct competitors in this niche",
        "action_recommendation": "Monitor for mainnet launch timeline"
      }
    }
  ]
}
完整範例請參考：[`data/output/examples/step3.json`](../data/output/examples/step3.json)

## 🐛 除錯和日誌格式

### 處理日誌（JSONL格式）
完整日誌範例請參考：[`data/output/examples/processing_logs.jsonl`](../data/output/examples/processing_logs.jsonl)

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

### 建議格式（標準化）
**正式格式**：`{task}_{timestamp}_{param_hash}_v{schema_version}.{ext}`

**範例**：
- `step1_20240115T103000Z_7f3a2c_v1.0.0.json` 
- `step2_20240115T103000Z_7f3a2c_v1.0.0.jsonl`
- `step3_20240115T103000Z_7f3a2c_v1.0.0.json`

**格式說明**：
- `{task}`：step1, step2, step3 或 projects
- `{timestamp}`：UTC 緊湊格式 `YYYYMMDDTHHMMSSZ`
- `{param_hash}`：關鍵參數 SHA256 前 6 位（保證唯一性）
- `{schema_version}`：如 v1.0.0（追蹤資料契約版本）
- `{ext}`：json（小批）或 jsonl（生產推薦）

### 輸入檔案
```
data/input/
├── articles_20240115.csv          # 日期格式的輸入檔案
├── articles_20240115.jsonl        # JSONL 版本
└── articles_latest.csv            # 最新版本連結
```

### 輸出檔案（建議遷移到標準格式）
```
data/output/
├── step1_20240115T103000Z_7f3a2c_v1.0.0.json        # Step 1 標準格式
├── step2_20240115T103000Z_7f3a2c_v1.0.0.jsonl       # Step 2 JSONL（推薦，逐行記錄）
├── step2_20240115T103000Z_7f3a2c_v1.0.0.meta.json   # Step 2 sidecar metadata（僅含 metadata）
├── step3_20240115T103000Z_7f3a2c_v1.0.0.json        # Step 3 結果
└── projects_20240115_140530.csv                 # 舊格式（向後相容）
```

### 格式選擇規則
**Step 2 預設 JSONL**：
- **生產環境**：JSONL 為預設（串流處理、外掛內容）
- **小批測試**：JSON 可接受（<50 篇文章或除錯模式）
- **決策點**：batch_size ≥ 100 強制 JSONL；<50 允許 JSON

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
