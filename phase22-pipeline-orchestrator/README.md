# Phase 22: Pipeline Orchestrator

**LongTail 內容處理管道自動化編排系統**

## 📋 概述

Phase 22 是整合 Phase 16 → 17 → 15 → 13 → 18 完整工作流程的自動化腳本，將原本需要手動切換目錄執行的多步驟流程，整合為一鍵執行的 Pipeline，並提供互動式文章選擇功能。

### 核心價值
- **自動化串接**：一次執行完成 URL 收集、LLM 篩選、內容抓取、文章摘要的完整流程
- **智能搬移**：自動處理各 Phase 之間的檔案傳遞與清理
- **互動選擇**：提供友善的文章審核介面，僅發布精選內容至社交平台
- **進度可視**：清晰的步驟提示和時間統計

## 🚀 快速開始

### 前置條件

確保以下 Phase 已完成設置並可獨立運行：
- ✅ **Phase 16**: URL 收集模塊（需配置 RSS 源和資料庫）
- ✅ **Phase 17**: LLM 篩選模塊（需設置 OpenAI API key）
- ✅ **Phase 15**: ChatGPT 內容抓取（需配置 API 和資料庫路徑）
- ✅ **Phase 13**: 新聞總覽摘要（需設置 LLM API）
- ✅ **Phase 18**: 社交平台自動化（選用，用於後續發布）

### 基本使用

```bash
# 在 phase22-pipeline-orchestrator 目錄下執行
python3 main.py
```

## 📊 工作流程

### 自動化階段（無需人工介入）

```
Step 1: Phase 16 - URL 收集
        ↓ 從 600+ RSS 源抓取最新 URL

Step 2: Phase 17 - LLM 初步篩選
        ↓ AI 評估 URL 相關性和置信度

Step 3: 清理 Phase 15 輸出資料夾
        ↓ 刪除上次執行的舊文章，避免累積

Step 4: Phase 15 - 內容抓取與清洗
        ↓ ChatGPT API 抓取完整文章 markdown

Step 5: 檔案搬移
        ↓ 清空 Phase 13 輸入資料夾
        ↓ 搬移 Phase 15 產出的 markdown

Step 6: Phase 13 - 生成文章總覽
        ↓ 生成 overview.json（文章清單與摘要）
        ↓ 自動化階段完成，暫停等待使用者
```

### 互動式階段（需使用者選擇）

```
Step 7: 文章審核與選擇
        ↓ 系統展示所有文章標題和 ID
        ↓ 使用者輸入要發布的文章編號（例如: 1 3 5）
        ↓
        ✓ 清空 Phase 18 input 資料夾
        ✓ 搬移選中文章至 Phase 18 input
        ✓ 清除 Phase 13 input 中未選中的文章
        ↓
        ✅ 完成！文章已準備好於 Phase 18 發布
```

## 💡 使用範例

### 標準工作流程

```bash
# 執行完整 Pipeline
python3 main.py

# 程式會自動執行 Phase 16-17-15-13
# 完成後會暫停，顯示文章清單供審核

# 範例互動：
# ============================================================
# 請選擇要發布的文章（輸入編號，用空格分隔）：
# ============================================================
#  1. [8508] Polygon Labs Introduces Type 1 Prover
#  2. [8509] Ethereum Developers Approve EIP-7702
#  3. [8510] dForce Launches RWA Market for DeFi
# ============================================================
#
# 輸入選擇 (例如: 1 3 5)，或輸入 'q' 取消: 1 3
#
# 已選擇 2 篇文章: [1, 3]
# 確認? (y/n): y

# 系統會將選中的文章搬移至 Phase 18，準備發布
```

### 中斷與恢復

```bash
# 如果在自動化階段中斷（Ctrl+C）
# 可以查看各 Phase 的日誌確認執行到哪一步

# Phase 16 日誌
cat ../phase16-url-collection/logs/url_collection.log

# Phase 17 日誌
cat ../phase17-llm-screening/logs/screening.log

# Phase 15 日誌
cat ../phase15-chatgpt-scraping/data/output/logs/error_log_*.log

# 確認問題後重新執行
python3 main.py
```

## 🗂️ 檔案流向

### 輸入來源
- **Phase 16 資料庫**: `../phase16-url-collection/db/rss.db`
- **Phase 17 輸出**: 更新 Phase 16 資料庫的評估結果
- **Phase 15 輸出**: `../phase15-chatgpt-scraping/data/output/markdown/*.md`

### 中間傳遞
- **Phase 13 輸入**: `../phase13-news-overview/data/input/*.md`
  - 由 Phase 15 產出的 markdown 自動搬移而來
  - 每次執行前會清空此資料夾

### 最終產出
- **Phase 13 輸出**: `../phase13-news-overview/data/output/`
  - `YYYYMMDD_overview.json` - 文章總覽（供審核選擇）
  - `YYYYMMDD_report.md` - LLM 分析報告

- **Phase 18 輸入**: `../phase18-social-automation/data/input/*.md`
  - 使用者選中的文章會搬移至此
  - 可接續執行 Phase 18 進行社交平台發布

## ⚙️ 系統設計

### 路徑配置

所有路徑基於專案根目錄（`phase22` 的上層目錄）：

```python
# Phase 執行路徑
Phase 16: ../phase16-url-collection/
Phase 17: ../phase17-llm-screening/
Phase 15: ../phase15-chatgpt-scraping/
Phase 13: ../phase13-news-overview/

# 檔案清理與搬移路徑
Phase 15 輸出: ../phase15-chatgpt-scraping/data/output/markdown/  # Step 3 清空，Step 4 產出
Phase 13 輸入: ../phase13-news-overview/data/input/              # Step 5 清空並搬入
Phase 18 輸入: ../phase18-social-automation/data/input/          # 互動階段搬入
```

### 通用工具函數

**`utils.py`** 提供跨 Phase 通用的清理功能：

```python
from utils import clean_directory

# 清空單一資料夾
clean_directory("data/output", patterns=["*.md"])

# 清空多種檔案類型
clean_directory("data/temp", patterns=["*.md", "*.json", "*.csv"])

# 靜默模式
clean_directory("data/cache", verbose=False)
```

這個 sidecar 工具函數設計用於：
- **避免檔案累積**：每次執行前清理上次的產出
- **保持工作區乾淨**：確保各 Phase 只處理當前批次資料
- **可重複使用**：未來其他 orchestrator 也能使用此工具

### 錯誤處理

- **Phase 執行失敗**: 立即停止 Pipeline，顯示錯誤訊息和 exit code
- **檔案搬移失敗**: 顯示警告但繼續執行（可能是無產出檔案）
- **使用者中斷**: 友善退出，不影響已執行的步驟
- **文章選擇取消**: 安全退出，不執行後續搬移

### 檔案 ID 格式

系統假設 markdown 檔名遵循以下格式：
```
{article_id}_{title}.md

範例：
8508_Polygon_Labs_Introduces_Type_1_Prover.md
```

**ID 解析邏輯**：
- 提取檔名中第一個 `_` 之前的數字作為 article_id
- 用於匹配 overview.json 中的文章記錄
- 如果檔名格式不符，會顯示警告並跳過

## 🔧 故障排除

### 問題 1: Phase 執行失敗

**症狀**：
```
❌ 錯誤: Phase 16 執行失敗 (exit code: 1)
```

**排查步驟**：
1. 單獨測試該 Phase：
   ```bash
   cd ../phase16-url-collection
   python3 main.py
   ```
2. 檢查該 Phase 的 README 確認環境配置
3. 查看日誌檔案確認具體錯誤

### 問題 2: 沒有文章產出

**症狀**：
```
⚠️ 警告: Phase 15 沒有產出任何 markdown 檔案
```

**可能原因**：
- Phase 17 篩選後沒有「relevant」+ "high confidence" 的 URL
- Phase 15 的資料庫查詢條件過於嚴格
- 網路問題導致內容抓取失敗

**解決方案**：
```bash
# 檢查 Phase 17 的篩選結果
cd ../phase17-llm-screening
python3 -c "
from lib.db import DatabaseManager
import asyncio
async def check():
    db = DatabaseManager('../phase16-url-collection/db/rss.db')
    stats = await db.get_evaluation_statistics()
    print(stats)
asyncio.run(check())
"

# 調整 Phase 15 的查詢配置
cd ../phase15-chatgpt-scraping
# 編輯 config/settings.yaml 放寬條件
```

### 問題 3: 找不到文章檔案

**症狀**：
```
⚠️ 找不到文章 ID 8508 的檔案
```

**可能原因**：
- Phase 13 input 中的檔案被手動移除
- 檔名格式不符合 `{id}_*.md` 規則

**解決方案**：
```bash
# 檢查 Phase 13 input 資料夾
ls -la ../phase13-news-overview/data/input/

# 確認檔名格式
# 正確: 8508_Article_Title.md
# 錯誤: Article_Title_8508.md
```

### 問題 4: 無法讀取 overview.json

**症狀**：
```
❌ 找不到 overview JSON 檔案於 .../phase13-news-overview/data/output
```

**原因**：Phase 13 執行失敗或未產出檔案

**解決方案**：
```bash
# 檢查 Phase 13 output 目錄
ls -la ../phase13-news-overview/data/output/

# 手動執行 Phase 13 確認問題
cd ../phase13-news-overview
python3 main.py --verbose
```

## 📈 效能考量

### 執行時間估算

根據典型數據量：
- **Phase 16 (600 源)**: 8-10 分鐘
- **Phase 17 (100 URL)**: 3-5 分鐘
- **Phase 15 (10-20 URL)**: 2-3 分鐘
- **Phase 13 (10-20 文章)**: 1-2 分鐘
- **互動選擇**: 取決於使用者

**總計**：約 15-20 分鐘 + 人工審核時間

### 成本估算

主要 API 呼叫：
- **Phase 17**: ~100 次 LLM 呼叫（URL 評估）
- **Phase 15**: ~20 次 ChatGPT API（含 Web Search）
- **Phase 13**: 1 次 LLM 呼叫（文章總覽）

建議使用 `gpt-5-mini` 等成本效益模型。

## 🔄 與其他 Phase 整合

### 後續步驟：Phase 18 發布

```bash
# Pipeline 執行完畢後
# 選中的文章已在 ../phase18-social-automation/data/input/

# 執行社交平台內容生成
cd ../phase18-social-automation
python3 main.py

# 提取 JSON 格式用於 API 串接
python3 extract_json.py
```

### 與 Phase 19/20/21 整合

Phase 18 產出可接續：
- **Phase 19**: Twitter 自動化排程發文
- **Phase 20**: Threads Token 認證
- **Phase 21**: Threads 自動化排程發文

## 🛠️ 維護建議

### 定期檢查

```bash
# 每週檢查各 Phase 的健康狀態
cd ../phase16-url-collection
python3 main.py --health-report logs/health.json

# 清理過期資料（Phase 16 資料庫）
python3 -c "
import asyncio
from lib.db import DatabaseManager
async def cleanup():
    db = DatabaseManager('db/rss.db')
    deleted = await db.cleanup_old_urls(days_old=90)
    print(f'清理了 {deleted} 個舊 URL')
asyncio.run(cleanup())
"
```

### 日誌輪轉

```bash
# 備份舊日誌
cd ../phase22-pipeline-orchestrator
mkdir -p logs/archive
find ../ -name "*.log" -mtime +30 -exec mv {} logs/archive/ \;
```

## 📚 相關文檔

- **Phase 16**: [URL 收集模塊](../phase16-url-collection/README.md)
- **Phase 17**: [LLM 篩選模塊](../phase17-llm-screening/README.md) *(如有)*
- **Phase 15**: [ChatGPT 內容抓取](../phase15-chatgpt-scraping/README.md)
- **Phase 13**: [新聞總覽摘要](../phase13-news-overview/README.md)
- **Phase 18**: [社交平台自動化](../phase18-social-automation/README.md)
- **根目錄**: [專案總覽](../CLAUDE.md)

## 🎯 設計原則

1. **專注編排，不重複實現**：各 Phase 功能保持獨立，本腳本僅負責串接
2. **路徑硬編碼合理**：基於固定的專案結構，避免過度配置化
3. **失敗即停止**：確保資料完整性，不容忍部分失敗
4. **人工審核節點**：內容品質控管點，避免自動發布低質內容

## 📝 版本資訊

- **Phase**: 22
- **狀態**: ✅ 生產就緒
- **最後更新**: 2025-10-06
- **依賴**: Phase 16, 17, 15, 13 (必需) + Phase 18 (選用)

---

**Phase 22 Pipeline Orchestrator** - 讓複雜的多階段工作流程變得簡單 🚀
