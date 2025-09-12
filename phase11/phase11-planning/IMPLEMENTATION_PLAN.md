# IMPLEMENTATION_PLAN — 落地計畫與驗收標準

## MVP 實作（2–3 天）— Profile 配置對比

### 核心模組
- **Profile Loader**: 載入 `phase11-profiles/` 的 YAML 配置（medium、hackernoon、generic）
- **Content Engine**: 實作反巢狀與輕量去重，依據 profile 的 fallback_chain、excluded_selector 
- **Crawler**: Crawl4AI wrapper，支援 wait_for 條件和 JS 渲染
- **Compare Tool**: 主程式 `crawl_compare.py`，讀 DB → 套用不同配置 → 輸出 markdown

### 輸出格式
- Markdown 檔案：`{profile}_{variant}_{id}_{title}.md` 
- 終端統計：成功率、字數、處理時間、使用的策略路徑

### 驗收標準
- 成功抽取率 ≥ 80% (在樣本 URLs 上)
- 重複句段比 ≤ 5% (去重效果)
- 能產生不同 profile 的 markdown 檔案供手動對比
- 終端顯示清楚的處理摘要信息

## 風險與緩解
- **站點差異大**: 以 YAML 覆寫策略，先支援主要網域 (medium, hackernoon)
- **性能瓶頸**: 限制並發數量，重用 crawler 實例
- **配置調整慢**: 直接修改 YAML 檔案，重跑程式即可看到效果差異

