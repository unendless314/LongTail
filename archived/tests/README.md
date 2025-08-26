# 測試計畫（MVP）

## 架構
- 測試資料：`tests/fixtures/<source>/`（輸入），`tests/golden/`（期望輸出）。
- 命名：`<component>__<case>.json`；對應輸出 `*.out.json`。

## 紅隊情境（收斂噪音）
- MirrorRepost：內容平台轉貼。
- EmptyRelease：Tag 差異為 0。
- CI-NoOps：Workflow 只有 echo。
- Vendor-Bloat：第三方 SDK 雜訊。
- Short-Liquidity：短期流動性事件。
- StalePosts：舊文觸發。

## 執行
- 以 schema 檢驗卡片格式，驗證分類、標籤與冷卻規則達標。

