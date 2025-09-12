# DEVELOPER_GUIDE — Phase 11 開發指引（可執行任務）

## 目錄與資料
- `phase11-profiles/`：站點 Profiles 與 Variants（YAML）。
- `phase11-data/`：URL 清單、快照、輸出與報表。
- `scripts/export_urls.py`：從 Phase 8 DB 匯出 URL 清單（需 `.env` 的 `DB_PATH`）。

## 取得測試資料
```bash
export DB_PATH=/path/to/phase8/data/index.db
python3 scripts/export_urls.py --result relevant --limit 100 --out phase11-data/urls/relevant.txt
```

檔案格式：`id\turl`（一行一筆）。

## 核心模組（需實作）
- ProfileLoader
  - 載入 `phase11-profiles/site-profiles/*.yaml` 與 `variants/*.yaml`，依 domain 選擇 profile。
- Crawler
  - `fetch(url, profile) -> Snapshot{html, timings}`；支援 snapshot 輸出與快取。
- Extractor
  - `extract(snapshot, profile) -> List[Block]`；加入反巢狀與輕量去重。
- Selector
  - `select(blocks, profile, variant) -> Selection{markdown, reasons, features, strategy_path}`；依 fallback_chain 回退。
- Bench CLI（原型）
  - `bench snapshot --urls file --out dir --profile file`
  - `bench replay --snapshots dir --profile file --variant file --out dir`

## Sidecar JSON（輸出）
- `<id>.json`：`url, profile, variant, strategy_path, features{}, fallback, timings_ms{}`。

## 驗收標準（MVP）
- 成功抽取率 ≥ 80%；重複句段比 ≤ 5%；快照重放決定性。

