# Phase 7 - Prefect 智能分析系統

基於 Prefect 框架的加密項目智能發現系統，從 Phase 1 RSS 監控數據中自動篩選和發現未知項目。

## 核心特性
- **Prefect 原生工作流** - 現代化任務編排和監控
- **三步驟 AI 分析** - 標題篩選 → 內容爬取 → 智能分析
- **成本透明控制** - 內建預算管理和軟上限
- **多層爬蟲策略** - Crawl4AI + 備援方案

## 快速開始

### 環境設置
```bash
cd phase7-prefect
pip install -r requirements.txt
cp .env.example .env
# 編輯 .env 配置 OPENAI_API_KEY 等
```

### 運行工作流
```bash
python -m phase7.flows.main
```

## 目錄結構
```
phase7-prefect/
├── src/phase7/          # 核心代碼
│   ├── flows/           # Prefect 流程定義
│   ├── tasks/           # 個別任務實作
│   ├── core/            # 核心業務邏輯
│   └── utils/           # 工具函數
├── docs/                # 文檔
│   ├── DATA_FORMATS.md  # 數據交換格式規範
│   ├── ARCHITECTURE.md  # 系統架構設計
│   └── PRD.md           # 產品需求文檔
├── config/              # 配置文件
├── tests/               # 測試
└── data/                # 數據目錄
    ├── input/           # 輸入數據 (Phase 1 CSV)
    ├── output/{run_id}/ # 輸出結果（按 run_id 分組）
    └── temp/            # 臨時文件
```

## 數據格式特點
- **現代化設計**：專為 Prefect 優化的數據格式
- **檔案路徑傳遞**：符合 Prefect 大數據處理最佳實踐
- **統一 JSON 格式**：不使用 JSONL+Sidecar，降低複雜度
- **Prefect 整合**：讓框架處理 worker、timestamp 等基礎追蹤

## 開發狀態
- [ ] MVP 框架搭建
- [ ] Step 1: AI 標題篩選
- [ ] Step 2: 內容爬取
- [ ] Step 3: 項目分析
- [ ] 預算控制系統
- [ ] 測試覆蓋