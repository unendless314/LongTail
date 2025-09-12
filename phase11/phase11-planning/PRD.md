# Phase 11 PRD — Profile 配置對比與抽取品質提升

## 背景與問題
- 現有流程缺少站點化策略，無法針對不同網站優化抽取效果
- 內容重複、抓不到主體、無法快速測試不同配置的效果差異

## 目標（MVP）
- 以 80/20 原則落地 3 項改造：
  1) **站點化 Selector Profiles**（YAML 驅動、fallback 策略）
  2) **Extractor 反巢狀與去重**（降低篇章/段落重複）
  3) **渲染就緒模板**（wait_for/滾動策略可配置）
- **Profile 配置對比**：同時輸出不同配置的 markdown，供手動對比分析

## 非目標
- 不引入 DAG 編排、不引入 ML 評分器、不構建複雜實驗平台
- 不做自動化品質評估，專注於提供對比材料

## 使用者與情境
- **內容工程師**: 針對特定站點調整 selectors，快速看到不同配置的抽取效果
- **研究人員**: 在固定樣本上測試不同 profile，手動評估品質差異

## 成功指標（驗收門檻）
- **成功抽取率**: ≥ 80%（主體內容非空且達基本門檻）
- **重複度降低**: ≤ 5% 重複句段比例（去重效果）
- **配置對比**: 能產生多個 profile 的 markdown 檔案供對比
- **處理效率**: 靜態≤1s，選擇器≤2s，JS≤5s（90 百分位）

## 交付項
- **YAML Profiles**: site-profiles（medium, hackernoon, generic）和 variants
- **核心模組**: ProfileLoader, Crawler, ContentEngine
- **對比工具**: `crawl_compare.py` 主程式
- **終端統計**: 處理摘要信息，含策略路徑和品質指標

