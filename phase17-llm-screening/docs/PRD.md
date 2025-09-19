# Phase 17 LLM初步篩選模塊 - 產品需求文檔 (PRD)

## 產品概述

### 核心功能
建立純處理層的 LLM 篩選模塊，從 Phase 16 收集的 URL 數據中快速識別符合用戶自定義標準的相關文章。**當前示例**：篩選「新加密貨幣項目發布」相關內容。

### 業務目標
- **模塊化重構：** 取代 Phase 8 的 LLM 篩選功能，實現獨立可替換的架構
- **準確率提升：** 基於標題+摘要的語意判斷，目標準確率 >85%
- **無縫整合：** 與 Phase 16 數據層完美對接，為後續深度分析提供高質量候選

## 系統架構

### 核心設計理念
```
純處理層設計：Phase 16 SQLite → LLM篩選 → 結果標記
批次處理優化：50篇/批次，統一API調用
復用成熟架構：Phase 15 ChatGPT + Phase 8 篩選邏輯
```

### 處理流程
```
數據讀取：從 Phase 16 讀取 result=NULL 的 URL
批次處理：50篇文章/批次，ChatGPT API 語意分析
結果標記：三級分類 + 信心度評估
數據回寫：更新 Phase 16 數據庫篩選結果
```

### 技術資源
- **數據源：** Phase 16 SQLite 數據庫 (urls 表)
- **AI 引擎：** ChatGPT API (GPT-5-mini) 進行語意分析
- **架構復用：** Phase 15 ChatGPT 客戶端 + Phase 8 批次策略

## 效能指標

### 處理效能目標
- **批次大小：** 50 篇/批次
- **處理速度：** 2-3 分鐘/批次
- **零數處理：** 自動處理不滿批次的零數文章

### 品質目標
- **篩選準確率：** >85% (語意判斷準確性)
- **成本控制：** <$0.10/1000篇文章
- **API 穩定性：** max_completion_tokens=8000 避免輸出截斷

### 分類標準 (加密項目示例)
- **relevant：** 明確的新項目/代幣發布、IDO/ICO 公告、項目啟動
- **irrelevant：** 技術討論、市場分析、教育內容、舊項目更新
- **uncertain：** 可能相關但資訊不足

**注意**：實際分類標準由 `config/prompts/system.txt` 定義，可根據不同應用場景自定義。

## 技術實現

### API 參數配置
```yaml
chatgpt:
  model: "gpt-5-mini"              # 成本效益最佳選擇
  max_completion_tokens: 8000      # 實測安全值 (50篇批次)
  temperature: 1.0                 # 新模型固定值，保留變數供未來調整
  timeout: 120                     # API 超時控制

processing:
  batch_size: 50                   # 統一批次大小
  max_retries: 3                   # 重試次數
```

### 數據接口設計
```sql
-- 讀取待篩選 URL
SELECT id, title, url, summary, published
FROM urls
WHERE result IS NULL
  AND summary IS NOT NULL
  AND summary != ''
ORDER BY published DESC

-- 更新篩選結果
UPDATE urls
SET result = ?, confidence = ?, evaluated_at = ?
WHERE id = ?
```

### 輸出格式
```json
{
  "id": 782,
  "result": "relevant|irrelevant|uncertain",
  "confidence": "high|medium|low"
}
```

## 模塊設計

### 目錄結構
```
phase17-llm-screening/
├── src/
│   ├── config_manager.py     # 配置管理 (復用 Phase 15)
│   ├── database_adapter.py   # Phase 16 數據庫接口
│   ├── chatgpt_screener.py   # ChatGPT API 篩選客戶端
│   ├── batch_processor.py    # 批次處理邏輯
│   └── logging_utils.py      # 日誌系統 (復用 Phase 15)
├── config/
│   ├── settings.yaml         # 篩選配置
│   └── prompts/
│       ├── system.txt        # System prompt (角色定義和規則)
│       └── user.txt          # User message 模板 (文章清單)
├── main.py                   # 主程序入口
└── requirements.txt          # 依賴管理
```

### 核心組件
- **DatabaseAdapter：** 與 Phase 16 SQLite 數據庫的接口層
- **ChatGPTScreener：** ChatGPT API 調用和結果解析
- **BatchProcessor：** 批次處理邏輯和進度管理
- **ConfigManager：** 統一配置管理 (.env + YAML)

## 商業價值

### 解決的核心問題
- **架構解耦：** 消除對 Phase 8 的單點依賴，實現模塊化架構
- **成本優化：** 批次處理大幅降低 API 調用成本
- **準確性提升：** 專用的加密項目篩選提示詞，提高識別準確度

### 預期成果
- **獨立篩選引擎：** 可替換的 LLM 篩選模塊
- **高質量候選清單：** 為深度分析階段提供精準的項目候選
- **可擴展平台：** 支援未來不同 LLM 提供商和篩選邏輯

## 部署需求

### 環境需求
- Python 3.11+
- OpenAI API 訪問權限
- 對 Phase 16 SQLite 數據庫的讀寫權限

### 外部依賴
- OpenAI ChatGPT API (GPT-5-mini)
- Phase 16 SQLite 數據庫

### 執行方式
```bash
# 完整處理
python main.py

# 限制處理數量 (測試用)
python main.py --limit 100

# 乾燥運行 (預覽不執行)
python main.py --dry-run

# 僅顯示統計 (不處理)
python main.py --stats-only
```

## 驗收標準 (2025-09-19 更新)

### MVP 核心功能 (5-7 天開發目標)
- [ ] 成功讀取 Phase 16 數據庫中的 URL 數據
- [ ] 完成 50-100 篇文章的批次篩選測試
- [ ] 篩選準確率達 85% 以上 (基於 20-30 篇人工標註樣本)
- [ ] API 調用穩定，無輸出截斷問題
- [ ] 支援基本 CLI 參數 (--limit, --dry-run, --stats-only)
- [ ] 基本日誌記錄和錯誤處理功能

### 可選功能 (後續迭代優化)
- [ ] 處理完整數據集 (Phase 16 所有未篩選 URL)
- [ ] 月度日誌輪轉和原始響應保存
- [ ] 並發請求處理和 rate limit 優化
- [ ] CSV 結果匯出和詳細效能監控
- [ ] 進階錯誤分類和恢復機制

### MVP 成功定義
1. **技術成功：** 核心處理流程穩定，基本功能完整可用
2. **業務成功：** 準確識別相關項目，成本控制在合理範圍
3. **架構成功：** 完全獨立於 Phase 8，可替換的模塊化設計
4. **時程成功：** 5-7 個工作日內完成 MVP 功能驗收

---
**Phase 17：從 Phase 8 拆分出的純 LLM 篩選層，實現模塊化架構的關鍵組件**