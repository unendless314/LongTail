# Dry-Run Policy (MVP)

目標：在無外網/無 API 的情況下，仍能產生符合契約的最小輸出，讓 CI/本地驗證可運行。

## 模式
- `--dry-run` + `DRY_RUN_MODE=synthetic`（預設）：
  - Step 1：對 CSV 逐筆輸出基本欄位與固定合理值（`relevance_score/urgency/confidence/project_name`）。
  - Step 2：不訪問外網，全部寫出 `crawl_success=false` 的失敗行，三元組指向空內容占位檔（見 CONTRACT_ADDENDA A2）。
  - Step 3：僅消費 `crawl_success=true` 記錄；若皆為 false，輸出空 `projects[]`（仍符合 schema）。
- `DRY_RUN_MODE=fixtures`：若存在本地 `data/fixtures/`，可用其內容模擬成功抓取；不存在時退回 synthetic。

## 網路與安全
- 建議在 dry-run 時設 `NO_NETWORK=true` 以避免任何外部呼叫（或使用 runner 阻斷）。

## 與 CI 的關係
- CI 僅檢查產出是否符合 schema、時區、sidecar 與 Step 2 逐行格式；不要求實抓內容。

