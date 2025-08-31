# Run ID and Param Hash (Simple Spec)

本文件為規範性（normative），以簡單可落地的方式固定 `run_id` 與 `paramhash6` 的產生規則，並給出常見預設值。

## 目標
- 穩定：同一批參數產出相同 `run_id`（跨重跑一致）。
- 可追溯：`paramhash6` 來自固定參數集合的 canonical JSON。
- 簡單：缺參數時採用常見預設值，並在 `metadata.params` 明確記錄。

## 格式
- `run_id = {YYYYMMDDTHHMMSSZ}-{paramhash6}`（UTC 時間戳，Z 結尾）
- `paramhash6 = sha256(canonical_json(params))[:6]`（小寫十六進位）

## 參數集合（固定鍵與順序）
對以下鍵構造一個 JSON 物件（key 嚴格按下列順序；缺值用預設）：

1. `input_file_sha256`: string（對輸入 CSV 的檔案內容做 SHA‑256；不可得則為空字串 `""`）
2. `processing_mode`: string（env `PROCESSING_MODE`，預設 `balanced`）
3. `openai_model_step1`: string（env `OPENAI_MODEL_STEP1`，預設 `gpt-5-mini`）
4. `openai_model_step3`: string（env `OPENAI_MODEL_STEP3`，預設 `gpt-5-mini`）
5. `prompt_step1_version`: string（自模板 front‑matter；不可得→`0.0.0`）
6. `prompt_step3_version`: string（自模板 front‑matter；不可得→`0.0.0`）
7. `relevance_threshold`: number（env `LAYER1_THRESHOLD`，預設 7）
8. `dry_run`: boolean（CLI/ENV，預設 false）
9. `aggregation_policy`: string（env `AGGREGATION_POLICY`，預設 `strong_only`）
10. `concurrency`: integer（env `CONCURRENT_REQUESTS`，預設 3）
11. `crawl_timeout_s`: integer（env `CRAWL_TIMEOUT_S`，預設 30）
12. `max_content_length`: integer（env `MAX_CONTENT_LENGTH`，預設 50000）

備註：
- 型別需嚴格（整數/數值/布林），不可以字串代替。
- 其他非關鍵參數可在 `metadata.params` 記錄，但不納入 hash。

## Canonical JSON 規則
- 物件鍵順序固定為上列順序；
- 使用最緊湊序列化（無多餘空白），UTF‑8；
- 布林為小寫 `true/false`；數字不帶引號；
- 範例 Python 等價：`json.dumps(obj, separators=(",", ":"), ensure_ascii=False)`。

## 範例
參數物件（示意）：
```json
{
  "input_file_sha256": "1f40fc92da241694750979ee6cf582f2d5d7d28e18335de05abc54d0560e0f53",
  "processing_mode": "balanced",
  "openai_model_step1": "gpt-5-mini",
  "openai_model_step3": "gpt-5-mini",
  "prompt_step1_version": "1.0.0",
  "prompt_step3_version": "1.0.0",
  "relevance_threshold": 7,
  "dry_run": true,
  "aggregation_policy": "strong_only",
  "concurrency": 3,
  "crawl_timeout_s": 30,
  "max_content_length": 50000
}
```
序列化後計算 SHA‑256，取前 6 碼（例如）`ab12cd`，則：
```
run_id = 20250101T120000Z-ab12cd
```

## 缺省策略
- 無法讀取模板版本 → 設為 `0.0.0` 並在事件流中告警。
- 未提供輸入檔 → `input_file_sha256 = ""`。
- 任一鍵缺失 → 使用上表預設值，並在 `metadata.params` 回寫實際值。

## 審計
- 將上述參數完整複製到每步輸出的 `metadata.params.hash_basis` 中，便於重算與驗證。
