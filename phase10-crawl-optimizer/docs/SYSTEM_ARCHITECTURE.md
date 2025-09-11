# Phase 10 系統架構文檔

## 🎯 專案定位

Phase 10 是 **極簡爬蟲過濾測試器**，專注對比 raw vs filtered 兩種爬取結果，找出最佳 crawl4ai 過濾參數。

### 極簡設計原則
- **單一檔案**：只有 `crawl_test.py` 一個主程式
- **雙重對比**：只對比 raw 和 filtered 兩種結果
- **手動評估**：你自己決定過濾效果好壞
- **零複雜度**：不做配置管理、自動分析、報告生成

## 🏗️ 系統架構設計

### 極簡架構模型

```
┌─────────────────────────────────────────┐
│              使用者決策層                 │
│  手動檢查 raw/ vs filtered/ 檔案效果      │
└─────────────────────────────────────────┘
┌─────────────────────────────────────────┐
│              雙重爬取層                   │
│  同一 URL → raw 爬取 + filtered 爬取     │
└─────────────────────────────────────────┘
┌─────────────────────────────────────────┐
│              資料來源層                   │
│  Phase 8 SQLite → 隨機抽樣 URL           │
└─────────────────────────────────────────┘
```

### 組件設計

**主程式** (`crawl_test.py`):
- 雙重爬取執行（raw + filtered）
- 檔案輸出管理

**資料庫讀取器** (`sqlite_reader.py`):
- **直接從 Phase 9 複製** - 確保一致性
- Phase 8 資料庫連接和 URL 抽樣
- 已驗證的查詢邏輯和錯誤處理

**配置檔案** (`filter_config.py`):
- 過濾參數定義
- 可隨時修改測試不同參數

## 📊 資料流程設計

### 核心處理流程

```mermaid
graph TD
    A[Phase 8 SQLite] -->|連接| B[SQLiteReader]
    B -->|隨機抽樣| C[URL 清單]
    C -->|同一 URL| D[Raw 爬取]
    C -->|同一 URL| E[Filtered 爬取]
    D -->|保存| F[results/raw/]
    E -->|保存| G[results/filtered/]
    F -->|手動對比| H[使用者決策]
    G -->|手動對比| H
    H -->|滿意| I[複製參數到 Phase 9]
    H -->|不滿意| J[調整 filter_config.py]
    J --> C
```

### 對比驗證模型

```
實驗控制: 同一組 URL
實驗變數: 過濾參數 (filter_config.py)
對照組: raw 爬取結果
實驗組: filtered 爬取結果
評估方式: 手動檢查檔案差異
```

## 🔧 技術實現設計

### 雙重爬取策略

**Raw 爬取**:
```python
# 無任何過濾參數
raw_result = await crawler.arun(url=url)
```

**Filtered 爬取**:
```python
# 載入 filter_config.py 的參數
filtered_result = await crawler.arun(url=url, **FILTER_PARAMS)
```

### 檔案命名規範

**統一命名格式**: `{article_id}_{safe_title}.md`

**儲存路徑**:
- Raw 版本: `results/raw/{article_id}_{safe_title}.md`
- Filtered 版本: `results/filtered/{article_id}_{safe_title}.md`

### 配置管理策略

**filter_config.py 結構**:
```python
# 你想測試的過濾參數
FILTER_PARAMS = {
    'excluded_tags': ['header', 'footer', 'nav', 'aside'],
    'exclude_social_media_links': True,
    'word_count_threshold': 15,
    # 任何 crawl4ai 支援的過濾參數
}
```

**參數調整流程**:
1. 修改 `filter_config.py`
2. 重新運行 `crawl_test.py`
3. 檢查新的 filtered 結果
4. 重複直到滿意

## ⚡ 性能設計

### 處理限制

**樣本控制**:
- 預設抽樣: 10 個 URL
- 可調整: `--sample N` 參數
- 建議範圍: 5-50 個（手動檢查上限）

**爬取限制**:
- 單 URL 超時: 30 秒
- 失敗重試: 1 次
- 處理模式: 順序執行（避免併發複雜度）

### 儲存優化

**檔案結構**:
- 每個 URL 生成兩個檔案（raw + filtered）
- 相同命名便於對比
- 內容直接保存，無額外處理

**空間估算**:
- 10 個 URL × 2 版本 × 平均 50KB = 約 1MB
- 50 個 URL × 2 版本 × 平均 50KB = 約 5MB

## 🔌 與其他 Phase 整合

### Phase 8 依賴

**SQLiteReader 複用**:
- 直接複製 `phase9-url-crawler/src/input/sqlite_reader.py`
- 使用相同的查詢邏輯和錯誤處理
- 確保與 Phase 9 的資料讀取一致性

**資料讀取**:
```python
# 使用 Phase 9 的 SQLiteReader 接口
reader = SQLiteReader(db_path)
urls = reader.query(result="relevant", limit=sample_size)
```

**連接策略**:
- 環境變數: `PHASE8_DB_PATH`
- 只讀模式，不修改資料
- 複用 Phase 9 的資料庫錯誤處理

### Phase 9 集成

**最佳參數輸出**:
手動確定最佳過濾效果後，將 `filter_config.py` 中的參數複製到 Phase 9。

**集成方式**:
```python
# Phase 9 WebCrawler 集成
if self.filter_enabled:
    params.update(OPTIMAL_FILTER_PARAMS)
```

## 🚀 部署策略

### 極簡依賴

**requirements.txt**:
```
crawl4ai>=0.7.0
```

**環境配置**:
```bash
# .env
PHASE8_DB_PATH=/path/to/phase8-smart-screening/data/index.db
```

### 使用流程

**完整實驗週期**:
```bash
# 1. 初始測試
python crawl_test.py --sample 10

# 2. 檢查效果
diff results/raw/123_example.md results/filtered/123_example.md

# 3. 調整參數
vim filter_config.py

# 4. 重新測試
python crawl_test.py --sample 10

# 5. 重複直到滿意
```

## 📚 設計決策理由

### 為什麼極簡化？

**避免過度工程**:
- 自動評分沒有客觀標準
- 複雜配置管理增加維護成本
- 報告生成不如直接看檔案

**聚焦核心價值**:
- 過濾效果好壞是主觀判斷
- 手動對比最直觀準確
- 參數調優是迭代過程

**降低使用門檻**:
- 一個檔案就能運行
- 修改配置就是編輯一個 .py 檔
- 結果檢查就是打開兩個資料夾

### 架構約束

**功能邊界**:
- ✅ 只做過濾參數測試
- ❌ 不處理 LLM 相關功能
- ❌ 不重複 Phase 9 功能
- ❌ 不做複雜的配置管理

**性能邊界**:
- 適合小規模測試（5-50 個 URL）
- 不適合大規模批量處理
- 不支援併發爬取

**維護邊界**:
- 代碼簡單，易於理解修改
- 功能穩定，不頻繁更新
- 實驗完成後可歸檔