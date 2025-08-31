# Logging and Observability (MVP)

目的：用最少設定提供可追溯事件流與關鍵指標，支援本地除錯與事後審計。

## 輸出位置（建議）
- 人讀彙總：`logs/phase6.log`
- 機器事件：`logs/{run_id}.events.jsonl`（每行一事件，便於 grep/jq）

## 事件格式（每行 JSON，最小集）
必備鍵：
- `ts`（ISO 8601，含時區）、`level`（info|warn|error）、`run_id`、`step`（step1|step2|step3）、`event`（關鍵事件名）
推薦鍵：
- `message`、`counts`（processed/succeeded/failed/skipped）、`durations_ms`（step_total/op）
- `cost`（tokens_in/tokens_out/cost_usd 累計或增量）、`file`（input_path/output_path）

示例（片段）：
```jsonl
{"ts":"2025-01-30T10:00:00Z","level":"info","run_id":"20250130T100000Z-ab12cd","step":"step2","event":"crawl_batch_start","counts":{"processed":0}}
{"ts":"2025-01-30T10:05:00Z","level":"info","run_id":"20250130T100000Z-ab12cd","step":"step2","event":"crawl_result","counts":{"processed":1,"succeeded":1},"file":{"output_path":"data/output/.../step2_...jsonl"}}
```

## 等級與格式
- `.env` 已提供：`LOG_LEVEL=INFO`, `LOG_FORMAT=json`。
- MVP 採每行 JSON，避免複雜輪替；每個 run 的事件輸出獨立檔案。

## 與產出對齊
- 各步輸出 `metadata.params` 應附摘要：成功率、耗時、`cost_summary`（詳見 BUDGETING）。

