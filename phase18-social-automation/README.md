# Phase 18: 社群發文自動化系統

基於 Phase 13 產出的高評分加密貨幣文章分析結果，開發自動化社群平台發文創作系統，將高價值內容轉化為平台優化的原創社群貼文。

## 快速開始

### 環境設置
```bash
# 安裝依賴
pip install -r requirements.txt

# 設置環境變數
cp .env.example .env
# 編輯 .env 並填入真實的 API key
```

### 基本使用
```bash
# 處理 data/input/ 中的所有 Markdown 文章
python3 main.py

# 抽取 JSON 格式內容（用於 API 串接）
python3 extract_json.py

# 使用開發配置（單平台測試）
python3 main.py --config config/dev.yaml

# 使用 A/B 測試配置（雙 API 對比）
python3 main.py --config config/ab-test.yaml
```

## 核心功能

- **平台特化內容生成**：支援 Twitter、LinkedIn、Instagram 的原創內容創作
- **雙 LLM API 支援**：Gemini 和 ChatGPT 並行處理，支援 A/B 測試
- **Web Search 增強**：主動搜尋相關資訊，豐富創作內容
- **配置驅動擴展**：零程式碼新增平台，僅需配置和 prompt 檔案

## 輸出範例

系統會為每篇文章生成多平台內容：

```
data/
├── output/                 # Markdown 格式輸出
│   ├── gemini/
│   │   ├── 2370_Twitter.md     # Twitter Thread 串文
│   │   ├── 2370_LinkedIn.md    # LinkedIn 專業文章
│   │   └── 2370_IG.md         # Instagram Carousel 字卡
│   └── chatgpt/
│       ├── 2370_Twitter.md
│       ├── 2370_LinkedIn.md
│       └── 2370_IG.md
└── json/                   # JSON 格式輸出（用於 API 串接）
    ├── gemini/
    │   ├── 2370_Twitter.json   # 推文陣列格式
    │   ├── 2370_LinkedIn.json  # 段落陣列格式
    │   └── 2370_IG.json       # Carousel 卡片格式
    └── chatgpt/
        ├── 2370_Twitter.json
        ├── 2370_LinkedIn.json
        └── 2370_IG.json
```

## 平台特色

### TwitterMaster
- **格式**：280字 Twitter Thread（3-8則串聯）
- **特色**：即時性、話題性、轉發價值
- **輸出**：完整 Thread + 策略建議

### LinkedInMaster
- **格式**：600-1200字專業文章
- **特色**：思想領導力、商業洞察、教育啟發
- **輸出**：深度分析 + hashtag 策略 + 互動設計

### IGMaster
- **格式**：Carousel 滑動字卡設計（2-10張）
- **特色**：視覺導向、故事性、情感共鳴
- **輸出**：完整貼文 + 字卡設計 + 視覺建議

## 開發配置

### 開發環境（節省成本）
```yaml
# config/dev.yaml
apis:
  gemini: {enabled: true}
  chatgpt: {enabled: false}
platforms:
  Twitter: {enabled: true}
  LinkedIn: {enabled: false}
  IG: {enabled: false}
```

### A/B 測試
```yaml
# config/ab-test.yaml
apis:
  gemini: {enabled: true}
  chatgpt: {enabled: true}
platforms:
  LinkedIn: {enabled: true}  # 單平台對比
```

## 文檔

- **[產品需求文檔 (PRD)](docs/PRD.md)** - 詳細功能需求和用戶場景
- **[技術規格文檔](docs/TECH_SPEC.md)** - 完整架構設計和實作規格
- **[設計筆記](docs/DESIGN_NOTES.md)** - 方案演進過程和設計決策
- **[Claude Code 指引](CLAUDE.md)** - 開發工具使用指南

## 專案架構

```
src/
├── config_manager.py      # 統一配置管理
├── platform_router.py     # 平台路由和並行處理
├── api_manager.py         # 雙 API 管理
├── platform_masters.py    # 通用平台處理器
├── output_manager.py      # 結果輸出管理
├── exceptions.py          # 統一異常處理
└── clients/               # API 客戶端封裝
```

## 技術特色

- **配置驅動設計**：所有平台和 API 行為完全由 YAML 配置控制
- **並行處理**：asyncio 最大化 API 調用效率
- **統一回應格式**：兩個 API 返回一致的資料結構
- **模塊化 Prompt**：平台行為完全由外部 prompt 檔案定義
- **零程式碼擴展**：新增平台無需修改任何程式碼

---

**開發狀態**：Phase 18 ✅ MVP 完成 - 生產就緒
**前置依賴**：Phase 16-17 資料庫架構 ✅
**最後更新**：2025-09-20

## 系統驗證

已通過完整測試驗證：
- ✅ 真實 API 和文章測試通過
- ✅ 批量處理 4 篇文章，成功率 100%
- ✅ Code Review 問題已修復
- ✅ 錯誤處理和韌性測試通過
- ✅ Token 使用追蹤正常運作