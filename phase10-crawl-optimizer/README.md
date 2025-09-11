# Phase 10 - Crawl4AI 過濾參數測試

## 🎯 極簡目標

測試 crawl4ai 過濾效果：對比 **raw data** vs **filtered data**

### 核心功能
- 從 Phase 8 隨機或指定抽樣 URLs
- 對每個 URL 執行雙重爬取：原始 + 過濾
- 手動對比結果，決定最佳過濾參數
- 支援多種測試場景和參數組合

## 📊 資料流向

```
Phase 8 URLs → 爬取 raw + filtered → 手動對比 → 確定最佳過濾參數
```

## 🏗️ 極簡架構

```
phase10-crawl-optimizer/
├── README.md
├── CRAWL4AI_FILTERING_GUIDE.md # 完整過濾參數指南
├── crawl_test.py              # 主程式
├── sqlite_reader.py           # 資料庫讀取器（從 Phase 9 複製）
├── filter_config.py           # 你的過濾參數配置
├── .env.example               # Phase 8 資料庫路徑
├── requirements.txt           # crawl4ai
└── results/
    ├── raw/                   # 原始爬取結果
    └── filtered/              # 過濾後結果
```

## 🚀 快速開始

```bash
# 1. 安裝依賴
pip install -r requirements.txt

# 2. 設定環境變數
cp .env.example .env
# 編輯 .env 設定 DB_PATH=/path/to/phase8/data/index.db

# 3. 基本測試（隨機 5 篇相關文章）
python3 crawl_test.py --sample 5

# 3.2 或者測試指定文章（精確調試）
python3 crawl_test.py --id 123

# 4. 對比結果
ls results/raw/ results/filtered/
diff results/raw/123_example.md results/filtered/123_example.md
```

## 📝 過濾參數配置

### 快速開始
在 `filter_config.py` 中調整：

```python
# 你想測試的過濾參數
FILTER_PARAMS = {
    'excluded_tags': ['header', 'footer', 'nav', 'aside'],
    'exclude_social_media_links': True,
    'word_count_threshold': 15
}
```

### 📚 完整過濾工具指南
**詳細參數說明請參考：[CRAWL4AI_FILTERING_GUIDE.md](CRAWL4AI_FILTERING_GUIDE.md)**

這份指南包含：
- 所有可用的過濾參數詳細說明
- 針對不同網站類型的優化配置
- 實驗測試順序建議
- 常見問題解決方案

### 🔗 官方文檔參考
- **Crawl4AI 官方文檔**：https://docs.crawl4ai.com/
- **內容選擇參數**：https://docs.crawl4ai.com/core/content-selection/
- **API 參數完整清單**：https://docs.crawl4ai.com/api/arun/

## 🧪 完整測試方法指南

### 📋 命令列參數

| 參數 | 說明 | 預設值 | 範例 |
|------|------|--------|------|
| `--sample` | 隨機抽樣文章數量 | 10 | `--sample 5` |
| `--id` | 指定單一文章 ID | 無 | `--id 123` |
| `--result` | 篩選文章類型（僅抽樣模式） | relevant | `--result uncertain` |

### 🎲 文章抽樣方法

**隨機抽樣（預設）**：
```bash
# 每次執行都會隨機選取不同文章
python3 crawl_test.py --sample 10
```

**指定文章 ID**：
```bash
# 測試特定文章（適合重現問題或精確調試）
python3 crawl_test.py --id 123

# 注意：--id 和 --sample 不能同時使用
```

**SQL 查詢邏輯**：

抽樣模式：
```sql
SELECT * FROM articles_index 
WHERE stage1_result = 'relevant' 
ORDER BY RANDOM() 
LIMIT 10
```

ID 指定模式：
```sql
SELECT * FROM articles_index 
WHERE id = 123
```

### 📊 測試場景組合

#### 1️⃣ 基礎測試（推薦新手）
```bash
# 小樣本快速測試
python3 crawl_test.py --sample 5 --result relevant

# 檢查結果
ls -la results/raw/ results/filtered/
```

#### 2️⃣ 文章類型測試
```bash
# 測試相關文章（通常品質較高）
python3 crawl_test.py --sample 10 --result relevant

# 測試不確定文章（可能有邊緣案例）
python3 crawl_test.py --sample 10 --result uncertain

# 測試不相關文章（過濾效果對比明顯）
python3 crawl_test.py --sample 5 --result irrelevant

# 測試錯誤文章（檢查錯誤處理）
python3 crawl_test.py --sample 3 --result error
```

#### 3️⃣ 樣本大小測試
```bash
# 小樣本（快速迭代）
python3 crawl_test.py --sample 3

# 中等樣本（平衡測試）
python3 crawl_test.py --sample 10

# 大樣本（詳細驗證）
python3 crawl_test.py --sample 30

# 極大樣本（生產環境驗證，謹慎使用）
python3 crawl_test.py --sample 100
```

#### 4️⃣ 過濾參數測試循環
```bash
# 1. 基礎過濾測試
vim filter_config.py  # 調整基礎參數
python3 crawl_test.py --sample 5

# 2. 檢查效果
diff results/raw/123_example.md results/filtered/123_example.md

# 3. 調整參數
vim filter_config.py  # 根據結果調整
python3 crawl_test.py --sample 5  # 重新測試

# 4. 重複直到滿意
```

#### 5️⃣ 精確調試模式（NEW！）
```bash
# 發現某個特定文章有問題時，反覆測試該文章
python3 crawl_test.py --id 123

# 調整過濾參數
vim filter_config.py

# 重新測試同一篇文章
python3 crawl_test.py --id 123

# 重複調整直到該文章過濾效果滿意
```

**使用時機**：
- 🎯 特定文章過濾效果不佳需要調試
- 🔄 反覆測試同一內容確保參數穩定
- 🐛 重現和修復特定問題
- ⚡ 快速迭代不需要每次等待隨機抽樣

### 🔧 過濾參數調整指南

#### 可調整的 filter_config.py 參數

**基礎標籤過濾**：
```python
'excluded_tags': ['header', 'footer', 'nav', 'aside', 'form']
# 移除頁面結構元素，保留主要內容
```

**鏈接過濾**：
```python
'exclude_social_media_links': True,    # 排除社交媒體鏈接
'exclude_external_links': False,       # 是否排除外部鏈接
```

**內容品質過濾**：
```python
'word_count_threshold': 15,            # 最少單詞數門檻
```

**進階選項**（謹慎使用）：
```python
'css_selector': 'article, main, .content',  # CSS 選擇器聚焦
'exclude_external_images': True,            # 排除外部圖片
'wait_for': 2000,                          # 等待動態內容加載
```

### 📈 建議的測試順序

**階段 1：基礎驗證**
```bash
# 使用預設參數，小樣本測試
python3 crawl_test.py --sample 3 --result relevant
```

**階段 2：參數調優**
```bash
# 調整 word_count_threshold
vim filter_config.py  # 修改為 10, 20, 30 測試
python3 crawl_test.py --sample 5
```

**階段 3：標籤優化**
```bash
# 調整 excluded_tags 清單
vim filter_config.py  # 添加或移除標籤
python3 crawl_test.py --sample 5
```

**階段 4：全面驗證**
```bash
# 確定最佳參數後，大樣本驗證
python3 crawl_test.py --sample 20 --result relevant
```

**階段 5：邊緣案例**
```bash
# 測試困難案例
python3 crawl_test.py --sample 10 --result uncertain
```

### 🔍 結果分析方法

#### 檔案對比指令
```bash
# 基本對比
diff results/raw/123_example.md results/filtered/123_example.md

# 視覺化對比（需要支援的編輯器）
code --diff results/raw/123_example.md results/filtered/123_example.md

# 檔案大小對比
ls -lah results/raw/ | head -5
ls -lah results/filtered/ | head -5

# 內容統計
wc -w results/raw/*.md | tail -1      # 總單詞數
wc -w results/filtered/*.md | tail -1  # 過濾後總單詞數
```

#### 評估標準
✅ **好的過濾效果**：
- 移除了導航、廣告、評論區
- 保留了文章主要內容
- 文字更乾淨、結構更清晰
- 檔案大小適當減少（30-50%）

❌ **過度過濾跡象**：
- 重要內容被誤刪
- 文章變得不完整
- 檔案過小（減少 >70%）
- 關鍵資訊遺失

❌ **過濾不足跡象**：
- 仍有大量廣告或導航內容
- 檔案大小幾乎沒變化
- 噪音內容依然存在

### 🎯 核心邏輯

1. **隨機抽樣** - 從 Phase 8 資料庫隨機選取指定數量的 URL
2. **雙重爬取** - 對每個 URL 執行 raw + filtered 兩種爬取
3. **結果輸出** - 保存到 `results/raw/` 和 `results/filtered/`
4. **手動對比** - 使用 diff 等工具比較過濾效果
5. **參數調整** - 修改 `filter_config.py` 重新測試
6. **迭代優化** - 重複步驟 1-5 直到滿意

## 📖 進階資源

### 開發工程師必讀
- **[CRAWL4AI_FILTERING_GUIDE.md](CRAWL4AI_FILTERING_GUIDE.md)** - 完整過濾參數工具箱
- **[Crawl4AI 官方文檔](https://docs.crawl4ai.com/)** - 最新 API 參考和進階功能

### 未來擴展方向
當基礎過濾無法滿足需求時，可參考官方文檔實現：
- 結構化數據提取（JsonCssExtractionStrategy）
- LLM 輔助提取策略
- 自定義提取規則
- 動態內容處理

## ⚠️ 極簡原則

- ✅ 主程式 + 複用 Phase 9 資料庫讀取器
- ✅ 只對比 raw vs filtered 兩種結果  
- ✅ 你手動檢查決定參數好壞
- ✅ 直接複用 Phase 9 已驗證的代碼
- ❌ 不做複雜配置管理
- ❌ 不做自動評分分析
- ❌ 不生成報告