# Phase 16 設計討論筆記

**日期**: 2024-09-17
**目標**: 設計 URL 收集與存儲模塊，替代 Phase 8 的數據層功能

## 架構決策

### 1. 數據源處理策略
- **原始資料**: ChainFeeds RAW.opml (600+ Web3 RSS 源)
- **提取方式**: 轉換為結構化 YAML 配置文件
- **價值評估**: 80% 是數據源，20% 是程式邏輯

### 2. RSS vs HTML 概念釐清
- **HTML**: 所有網站都有，給人類瀏覽的網頁
- **RSS/XML**: 不是所有網站都有，給程式自動化處理的數據格式
- **關係**: RSS 是特定格式的 XML，專門用於內容更新通知
- **策略**: Phase 16 專注處理已知有 RSS 的源（約 70% 的網站）

### 3. 配置文件設計哲學

#### 3.1 ID 欄位設計
**決策**: 使用 `int` 而非 `string`
```yaml
# ✅ 採用
- id: 1
  title: "0x Blog - Medium"

# ❌ 放棄
- id: "0x_blog"
  title: "0x Blog - Medium"
```
**理由**:
- 資料庫索引效率更高
- 記憶體佔用更少
- 程式比較和排序更高效

#### 3.2 欄位來源對照

| YAML 欄位 | 來源 | 必要性 |
|-----------|------|--------|
| `id` | 新增 | 程式索引用 |
| `title` | OPML `text` | 必要 |
| `xml_url` | OPML `xmlUrl` | 必要 |
| `html_url` | OPML `htmlUrl` | 可選 |
| `category_id` | OPML 結構提取 | 必要 |
| `enabled` | 新增 | 管理用途 |

#### 3.3 簡化設計原則
**決策**: 移除冗餘欄位，專注核心功能
**移除欄位**:
- ❌ `priority`: 功能與 `category_id` 重複，`category_id` 已可實現並行分組
- ❌ `description`: 好的命名本身就具備可解釋性，避免維護冗餘
- ❌ `tags`: 暫時不實作，遵循 YAGNI 原則

**保留欄位邏輯**:
- **YAGNI**: 避免過度設計
- **KISS**: 保持簡單
- **自文檔化**: 好的變數名勝過額外註釋
- **漸進式改進**: 先用原始 7 個分類，需要時再拆分

### 4. 並行處理策略

#### 4.1 簡化並行設計
**方案**: 基於 `category_id` 實現並行分組
- **7 個並行線程**: 對應 7 個 category
- **組內串行處理**: 每個 category 內的源按順序抓取
- **總並行度**: 適中（7），容易調試和維護

#### 4.2 複雜度對比
**工業級方案**（被否決）:
- 消息隊列 + Redis + PostgreSQL + 監控 + Bloom Filter
- 實作成本: 數週到數月
- 適用場景: 6000+ 源，24/7 商業運行

**我們的簡化方案**（採用）:
```python
# 按 category 並行，組內串行
async def fetch_by_category():
    tasks = []
    for category_id in [1, 2, 3, 4, 5, 6, 7]:
        sources = get_sources_by_category(category_id)
        task = fetch_category_sources(sources)  # 組內串行
        tasks.append(task)

    await asyncio.gather(*tasks)  # 7 個 category 並行
```
- 實作成本: 數天
- 適用場景: 600 源，30 分鐘遍歷

### 5. 實務考量
- **enabled 欄位**: 約 50% 的源可能無法抓取或已過時，需要快速停用機制
- **分類系統**: 沿用 ChainFeeds 的 7 個主分類，避免引入複雜度
- **擴展策略**: 基於實際使用經驗進行迭代改進

## 最終配置結構

### categories.yaml（最終簡化版）
```yaml
categories:
  1:
    name: "Project Updates"
    enabled: true
  2:
    name: "Media & Aggregator"
    enabled: true
  3:
    name: "Newsletter"
    enabled: true
  4:
    name: "GitHub Code Updates"
    enabled: true
  5:
    name: "Research & VC"
    enabled: true
  6:
    name: "Podcasts"
    enabled: true
  7:
    name: "Others"
    enabled: true
```

### rss-sources.yaml（最終簡化版）
```yaml
sources:
  - id: 1
    title: "0x Blog - Medium"
    xml_url: "https://blog.0xproject.com/feed"
    html_url: "https://blog.0xproject.com?source=rss----86e37ca8e375---4/"
    category_id: 1
    enabled: true

  - id: 2
    title: "過時的網站"
    xml_url: "https://outdated.com/feed"
    category_id: 1
    enabled: false  # 發現無法抓取，停用
```

## 技術債務避免
- **避免**: 複製 raw-base/ 全部內容到版本控制
- **採用**: 提取精華配置，移除原始檔案
- **策略**: 專注實作邏輯，而非管理參考資料

## 設計決策總結

### 最終欄位設計
**categories.yaml**: `id` + `name` + `enabled`
**rss-sources.yaml**: `id` + `title` + `xml_url` + `html_url` + `category_id` + `enabled`

### 移除的冗餘設計
- ❌ `priority`: `category_id` 已可實現並行分組
- ❌ `description`: 自文檔化命名勝過額外註釋
- ❌ `tags`: 遵循 YAGNI，避免過度設計

### 並行處理方案
- **7 個並行線程**: 基於 category_id 分組
- **組內串行**: 簡單穩定，易於調試
- **實作複雜度**: 數天（vs 工業級的數週）

## 下一步實作任務
1. 創建最終版 categories.yaml 和 rss-sources.yaml
2. 實作 OPML → YAML 轉換腳本
3. 設計簡化的資料庫 Schema（SQLite）
4. 實作基於 category_id 的並行抓取邏輯
5. 清理 raw-base/ 目錄

---
**設計團隊**: User + Claude
**設計哲學**: MVP 優先，簡化至核心功能，避免過度設計
**實作責任**: 待分配給其他工程師