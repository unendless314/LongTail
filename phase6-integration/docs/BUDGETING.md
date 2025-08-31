# Budgeting and Accounting

本文件規範 AI 成本的「精算、控管與記帳」。原則是以官方 usage 回報為準，不做預估；達到軟上限即停止排程新請求。

## 目標
- 精準：以 API 回傳的 tokens 與用量為唯一準據。
- 簡潔：不做複雜降級策略；僅在接近上限時降低併發以避免瞬間超額。
- 可審計：全量逐筆記帳與彙總，與產出一同保存在 `data/output/{run_id}/`。

## 參數（.env）
- `MAX_BUDGET_USD`：總預算上限（預設 50.0）。
- `BUDGET_SOFT_CAP_PCT`：軟上限百分比（預設 0.90）。達到後不再排程新請求。
- `BUDGET_CONCURRENCY_THROTTLE_PCT`：當成本達到此比例（建議 0.85）時，將併發收斂為 1，降低一次性超額風險。
- `PRICE_CONFIG_PATH`：定價檔路徑（建議 `config/pricing/openai.json`）。用於將 tokens 轉換為 cost_usd；保留版本欄位以便重算。

## 流程
1. 每次 API 呼叫完成後，讀取官方回傳的 `usage`（prompt/completion tokens）。
2. 依當前模型對應的單價換算 `cost_usd`，立即：
   - 逐筆寫入 `data/output/{run_id}/billing.jsonl`：
     - 欄位：`ts, step, model, prompt_tokens, completion_tokens, cost_usd, request_id, input_sha256`。
   - 更新步驟彙總，寫入各步輸出 `metadata.params.cost_summary`：
     - `total_tokens_in`, `total_tokens_out`, `total_cost_usd`, `pricing_version`。
3. 檢查已用金額：
   - 達 `BUDGET_CONCURRENCY_THROTTLE_PCT`：併發收斂為 1。
   - 達 `BUDGET_SOFT_CAP_PCT` × `MAX_BUDGET_USD`：停止排程新請求（允許在途請求完成），並在該步輸出 `metadata.params.budget_status = "soft_cap_reached"`。

## 邊界處理
- 缺失 usage 回報：
  - 將該筆標記 `cost_unknown=true`，`cost_usd` 以 0 記錄並在彙總中單獨計數；待人工或回放補齊。
- 超額：
  - 若在途請求使最終成本超過上限，正常完成當前步驟並在報告中標註 `budget_status = "exceeded_posthoc"`。

## 檔案與欄位約定
- `data/output/{run_id}/billing.jsonl`：逐筆流水帳，供審計與重算。
- 各步輸出 `metadata.params.cost_summary`（建議）：
  - `total_tokens_in`: number
  - `total_tokens_out`: number
  - `total_cost_usd`: number
  - `pricing_version`: string
  - `budget_status`: string（可為 `ok`/`soft_cap_reached`/`exceeded_posthoc`）

## 定價檔（建議結構）
```json
{
  "version": "2025-01-01",
  "currency": "USD",
  "models": {
    "gpt-5-mini": { "input_per_1k": 0.00, "output_per_1k": 0.00 }
  }
}
```
注意：上例單價僅為佔位，實際值請依官方公佈更新；保留 `version` 以便將來重算歷史成本。

