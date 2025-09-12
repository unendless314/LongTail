# BENCH_GUIDE — 離線快照與實驗流程

## 目的
在無網路/無渲染波動的情況下，快速對比 Profile/Variant 的抽取效果。若需資料來源，使用現有 `sqlite_reader.py` 匯出 URL 清單。

## 產生快照（一次性）
```bash
# 線上抓取並保存 HTML/DOM 快照（由 crawler 模組提供）
bench snapshot --urls ids.txt --out snapshots/ --profile site-profiles/medium.yaml
```

輸出結構：
```
snapshots/
  123/ raw.html
  124/ raw.html
  ...
```

## 離線回放（高頻實驗）
```bash
# 以不同 Variant/Profiles 重放快照，僅做 Extract/Select/Postprocess
bench replay --snapshots snapshots/ \
  --profile site-profiles/medium.yaml \
  --variant variants/v1.yaml \
  --out bench-results/v1/

# 對比多個變體
bench matrix --snapshots snapshots/ --profiles site-profiles/*.yaml --variants variants/*.yaml --out bench-results/
```

## 產出
- Markdown 檔案 + sidecar JSON（策略、特徵、回退、耗時、版本）
- 匯總報表（CSV/JSON）：成功率、重複率、平均長度、各回退層命中率

## 取得 URL 清單（從 SQLite）
```bash
export DB_PATH=/path/to/phase8/data/index.db
python3 scripts/export_urls.py --result relevant --limit 100 --out phase11-data/urls/relevant.txt
# 或使用自訂 ID 檔
python3 scripts/export_urls.py --ids ids.txt --out phase11-data/urls/custom.txt
```

## 驗收建議
- 對固定 50–100 篇樣本，確保 replay 結果可重現（hash/行數一致）。
- 比對 v0 → v1 的成功率與重複率變化，符合 PRD 指標即通過。
