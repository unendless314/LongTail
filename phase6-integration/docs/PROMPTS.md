# Prompt Templates

本文件定義 AI 提示詞模板的外部化規範。模板必須放在版本庫中並由程式在執行時動態載入；嚴禁在程式碼中硬編碼任何實際提示詞內容。

## 目錄與命名

- 目錄（建議）：`config/prompts/`
- 環境變數：
  - `PROMPTS_DIR`（預設 `config/prompts`）
  - `PROMPT_STEP1_TEMPLATE`（預設 `step1_title_filter.prompt.j2`）
  - `PROMPT_STEP3_TEMPLATE`（預設 `step3_project_analysis.prompt.j2`）

## 模型設定

- 預設模型：`gpt-5-mini`
- 依步驟覆寫（.env）：
  - `OPENAI_MODEL_STEP1=gpt-5-mini`
  - `OPENAI_MODEL_STEP3=gpt-5-mini`
- 執行時將實際使用的 `model` 記錄到輸出 `metadata.params.model`（建議）。

## 模板格式與變數

- 檔案格式：自由文本，建議使用 Jinja2 風格佔位符（`.j2`），但不限制渲染引擎。
- 共同變數（建議）：
  - `run_id`：本次處理的 run id
  - `now_utc`：執行時間（ISO 8601）
  - `processing_mode`：economy/balanced/precision（選擇策略）
  - `relevance_threshold`（Step 1）：0–10 門檻
  - `urgency_list`（Step 1/2）：來自受控清單檔案的內容或其路徑
  - `input_tz_fallback`：輸入時間預設時區
  - `max_tokens`/`budget_hint`：成本控制提示
  - 其他：`language`, `source_context`, `batch_size` 等

## 版本與審計

- 每個模板檔頭 MUST 含有一個版本欄位（可用 YAML front‑matter 或首行註解）。
- 程式在載入模板後，應將版本寫入輸出 `metadata.params.prompt_version`；可選擇同時記錄 `prompt_name`。
- 失敗策略：找不到模板或解析不到 `prompt_version` 時應 fail‑fast，不得回退到硬編碼字串。

### 範例（Jinja2 + Front‑Matter）

```
---
prompt_name: step1_title_filter
prompt_version: 1.0.0
---
You are an assistant that scores crypto news titles for new project discovery.
Scoring policy:
- relevance_score: 0..10 (threshold: {{ relevance_threshold }})
- urgency: free-form label from the provided list
- confidence: high|medium|low

Urgency list:
{{ urgency_list }}

Now analyze the following titles...
```

## 步驟特定要求

### Step 1（Title Filter）

- 請模型回傳 JSON 物件：`{"results": [...]}`。
- `results[]` 每筆必含以下鍵：
  - `id`（int）：回傳「我們提交的 id」；不得創造或修改。用於穩健對齊與補呼叫。
  - `relevance_score`（0–10）
  - `urgency`（自由字串，值來自外部清單）
  - `confidence`（high|medium|low）
  - `project_name`（string|null）
- 提示詞應清楚定義評分標準與門檻（`relevance_threshold`），並提供負例/邊界案例。
- 合併策略：執行端優先以 `id` 對齊覆寫分數與欄位；若無 `id` 才退回順序對齊。

### Step 3（Project Analysis）

- 產出必須識別結構化的專案資訊（符合 Step 3 schema）。
- 建議在提示中顯式要求：
  - 來源引用對應 Step 2 的 `article_id`（填入 `projects[].source_refs[]`）。
  - `category`、`stage` 為自由字串並參考外部清單（非固定枚舉）。

## 清單整合

- 受控清單文件位於 `docs/lists/`（例如 `urgency_levels.example.txt`、`categories.example.txt`、`stages.example.txt`）。
- 模板載入時可以直接注入清單內容（最佳）或僅注入清單路徑，讓模型在回答中遵循。

## 安全與合規

- 不在模板中硬編碼任何 API key 或敏感資訊。
- 模板屬於版本控制的一部分，修改需經 Code Review。

## 執行時行為（簡述）

- API 端點：預設使用 Chat Completions；可透過 `USE_RESPONSES_API=true` 切換到 Responses API（新版模型）。
- 參數：新模型（Responses）使用 `max_completion_tokens`；Chat 路徑對 `gpt-5-mini` 也使用 `max_completion_tokens`，其餘模型使用 `max_tokens`；JSON 格式以 `response_format={type:json_object}` 強化，若不支援會自動回退。
- AI 開關：
  - `ENABLE_STEP1_AI=0|1` 控制是否啟用 AI；
  - `STEP1_AI_MODE=stub|live` 控制是否連網（stub 模式不觸網，供開發/CI 測試）。
