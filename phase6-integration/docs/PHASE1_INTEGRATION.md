# Phase 1 → Phase 6 整合指南

本文檔說明 Phase 1 RSS 監控系統與 Phase 6 智能分析系統之間的 CSV 資料介面與驗證流程。

## 快速開始

### 驗證 CSV 檔案

```bash
# 基本驗證
python run.py tools csv-validate -i path/to/export.csv

# 生成 JSON 報告供 CI 使用
python run.py tools csv-validate -i path/to/export.csv --summary-json report.json

# 嚴格模式（將警告視為錯誤）
python run.py tools csv-validate -i path/to/export.csv --strict --fail-under 0.8
```

### 標準化 CSV 檔案

```bash
# 標準化到檔案
python run.py tools csv-normalize -i export.csv -o clean.csv --timezone-fallback "+00:00"

# 管線處理模式
python run.py tools csv-normalize -i export.csv --stdout | head -5

# 允許覆寫現有檔案
python run.py tools csv-normalize -i export.csv -o clean.csv --overwrite
```

## 輸入契約

### 必需欄位

Phase 6 期望的標準欄位集合（詳細規格見 [INPUT_CSV.md](INPUT_CSV.md)）：

| 欄位名 | 類型 | 描述 | 範例 |
|--------|------|------|------|
| `id` | string | 唯一識別碼 | `"rss_001"` |
| `title` | string | 文章標題 | `"New DeFi Protocol Launch"` |
| `url` | URL | 文章連結 | `"https://example.com/article"` |
| `publish_time` | ISO8601 | 發布時間 | `"2024-01-01T10:00:00Z"` |
| `source` | string | 資料來源 | `"crypto_news_feed"` |
| `project_name` | string | 專案名稱（可選） | `"UniSwap"` |
| `relevance_score` | float | 關聯性分數（可選） | `0.85` |
| `urgency` | string | 緊急程度（可選） | `"high"` |
| `confidence` | float | 信心度（可選） | `0.9` |

### 欄位別名支援

系統支援多語言和變體欄位名稱，將自動映射到標準名稱：

```
title: ["title", "標題", "headline", "subject"]
url: ["url", "link", "連結", "href"]
publish_time: ["publish_time", "published_at", "date", "時間"]
source: ["source", "來源", "feed", "rss_source"]
project_name: ["project_name", "project", "專案名稱", "token_name"]
```

### 時間格式與時區

**建議格式**：ISO8601 with UTC (`2024-01-01T10:00:00Z`)

**支援的時區處理**：
- 無時區資訊的時間會使用 `--timezone-fallback` 參數正規化
- 常見時區：`+00:00` (UTC), `+08:00` (Asia/Taipei), `-05:00` (US/Eastern)
- 系統會自動正規化為 UTC 格式

## Phase 1 導出腳本模板

### 方案 A：SQLite CLI 模板

```bash
#!/bin/bash
# Phase 1 → CSV 導出腳本（需根據 Phase 1 實際 schema 調整）

sqlite3 path/to/rss.db <<EOF
.mode csv
.headers on
.output export_$(date +%Y%m%d).csv
SELECT 
    id,
    title,
    url,
    datetime(published_at, 'utc') || 'Z' as publish_time,
    source,
    COALESCE(project_name, '') as project_name,
    COALESCE(relevance_score, 0.0) as relevance_score,
    COALESCE(urgency, '') as urgency,
    COALESCE(confidence, 0.0) as confidence
FROM articles 
WHERE created_at >= datetime('now', '-24 hours');
EOF

echo "Export completed: export_$(date +%Y%m%d).csv"
```

### 方案 B：Python 腳本模板

```python
#!/usr/bin/env python3
"""
Phase 1 → Phase 6 CSV 導出腳本
需根據 Phase 1 實際資料庫 schema 調整
"""
import sqlite3
import csv
from datetime import datetime, timezone
from pathlib import Path

def export_to_csv(db_path: str, output_path: str):
    """從 Phase 1 SQLite 導出為 Phase 6 標準 CSV"""
    
    # 連接資料庫
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    
    # 查詢資料（需根據實際 schema 調整）
    query = """
    SELECT 
        id,
        title,
        url,
        published_at,
        source,
        project_name,
        relevance_score,
        urgency,
        confidence
    FROM articles 
    WHERE created_at >= datetime('now', '-24 hours')
    ORDER BY published_at DESC
    """
    
    cursor = conn.execute(query)
    rows = cursor.fetchall()
    
    # 標準欄位順序
    fieldnames = [
        'id', 'title', 'url', 'publish_time', 'source', 
        'project_name', 'relevance_score', 'urgency', 'confidence'
    ]
    
    # 寫入 CSV
    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for row in rows:
            # 正規化時間格式
            publish_time = row['published_at']
            if publish_time and not publish_time.endswith('Z'):
                # 假設無時區資訊，加上 UTC 後綴
                if '+' not in publish_time:
                    publish_time += 'Z'
            
            # 構造輸出記錄
            record = {
                'id': row['id'],
                'title': row['title'],
                'url': row['url'],
                'publish_time': publish_time,
                'source': row['source'] or '',
                'project_name': row['project_name'] or '',
                'relevance_score': row.get('relevance_score', ''),
                'urgency': row.get('urgency', ''),
                'confidence': row.get('confidence', '')
            }
            
            writer.writerow(record)
    
    conn.close()
    print(f"導出完成：{len(rows)} 條記錄 → {output_path}")

if __name__ == '__main__':
    # 使用範例
    db_path = 'path/to/phase1/rss.db'  # 需調整為實際路徑
    output_path = f'export_{datetime.now().strftime("%Y%m%d")}.csv'
    
    export_to_csv(db_path, output_path)
    
    # 立即驗證
    import subprocess
    result = subprocess.run([
        'python', 'run.py', 'tools', 'csv-validate',
        '-i', output_path, '--summary-json', 'validation_report.json'
    ])
    
    if result.returncode == 0:
        print("✅ CSV 驗證成功")
    else:
        print("❌ CSV 驗證失敗，請檢查 validation_report.json")
```

## 常見問題排除

### 欄位問題
- **缺少必需欄位**：檢查欄位別名映射，使用 `--summary-json` 查看 `field_mapping` 詳情
- **空值處理**：系統會將 `None`/`null` 轉為空字串，避免字面量 "None" 出現

### 時間問題  
- **非標準時間格式**：使用 `--timezone-fallback "+08:00"` 指定預設時區
- **時區缺失**：建議 Phase 1 導出時加上 `Z` 後綴或明確時區資訊

### URL 問題
- **協定缺失**：系統會自動加上 `https://` 前綴
- **URL 無效**：檢查 CSV 內容，修正格式問題

### 編碼問題
- **亂碼或解析錯誤**：確保 CSV 使用 UTF-8 編碼
- **分隔符問題**：系統預期標準逗號分隔符

### 品質門檻
- **成功率過低**：使用 `--fail-under 0.6` 調整門檻，或改進資料品質
- **嚴格模式失敗**：檢查警告訊息，解決時區、URL 等格式問題

## 最佳實務

### 單向資料流
- **Phase 1**：只負責產生 CSV，不需瞭解 Phase 6 內部格式
- **Phase 6**：驗證/正規化後再進入處理管線，不修改原始檔

### 環境管控
- 避免提交 `data/` 和 `logs/` 到版控系統
- 使用環境變數控制敏感配置
- 建議在 Phase 1 中設置定期導出任務

### 錯誤回饋循環
```bash
# 完整驗證工作流程
python run.py tools csv-validate \
  -i export.csv \
  --summary-json validation_report.json \
  --strict \
  --verbose

# 檢查報告
cat validation_report.json | jq '.validation_summary'

# 修正問題後重新標準化
python run.py tools csv-normalize \
  -i export.csv \
  -o clean_export.csv \
  --timezone-fallback "+08:00"
```

### 大檔處理
對於大型 CSV 檔案（> 50MB）：

```bash
# 使用管線處理避免記憶體問題
python run.py tools csv-normalize -i large_file.csv --stdout > normalized.csv

# 分批處理
split -l 10000 large_file.csv batch_
for file in batch_*; do
    python run.py tools csv-normalize -i "$file" --stdout >> combined_normalized.csv
done
```

## 參考連結

- **詳細契約規格**：[docs/INPUT_CSV.md](INPUT_CSV.md)
- **測試狀態**：[docs/TESTING_STATUS.md](TESTING_STATUS.md)
- **驗證工具原始碼**：[tools/csv_validator.py](../tools/csv_validator.py)
- **系統約定**：[docs/CONVENTIONS.md](CONVENTIONS.md)
- **檔案格式說明**：[docs/FILE_FORMATS.md](FILE_FORMATS.md)

## CLI 命令參考

### csv-validate

驗證 CSV 檔案格式和資料品質。

```
python run.py tools csv-validate [OPTIONS]

Options:
  -i, --input PATH              輸入 CSV 檔案路徑（必填）
  --summary-json PATH           JSON 摘要報告輸出路徑
  --timezone-fallback TEXT      無時區時間的預設時區（預設：+00:00）
  --strict                      嚴格模式：警告視為錯誤
  --fail-under FLOAT            成功率門檻，低於即失敗（預設：0.5）
  -v, --verbose                 顯示詳細訊息
  --help                        顯示此說明訊息
```

### csv-normalize

正規化 CSV 檔案為標準格式。

```
python run.py tools csv-normalize [OPTIONS]

Options:
  -i, --input PATH              輸入 CSV 檔案路徑（必填）
  -o, --output PATH             輸出 CSV 檔案路徑
  --timezone-fallback TEXT      無時區時間的預設時區（預設：+00:00）
  --overwrite                   允許覆寫現有檔案
  --stdout                      輸出到標準輸出（管線模式）
  --all-fields                  輸出所有 9 個規範欄位，即使輸入缺失（CI 友好）
  -v, --verbose                 顯示詳細訊息
  --help                        顯示此說明訊息
```

**輸出格式**：規範欄位順序（僅輸出輸入中存在的欄位子集）
```
id,title,url,publish_time,source,project_name,relevance_score,urgency,confidence
```

**注意**：標準化輸出預設只包含輸入 CSV 中實際存在的欄位，按固定順序排列。如需穩定的完整 schema（CI 友好），請使用 `--all-fields` 選項強制輸出所有 9 個欄位。