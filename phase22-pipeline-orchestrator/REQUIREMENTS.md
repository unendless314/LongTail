# Phase 22 Pipeline Orchestrator - 後續步驟需求

## 當前狀態

✅ **已完成步驟 (Step 1-7)**
```
Step 1: Phase 16 - URL 收集
Step 2: Phase 17 - LLM 篩選
Step 3: 清理 Phase 15 輸出
Step 4: Phase 15 - 內容抓取
Step 5: 檔案搬移到 Phase 13
Step 6: Phase 13 - 生成文章總覽
Step 7: 互動式文章選擇 → 搬移至 Phase 18 input
```

**當前輸出狀態**：
- Phase 18 input 中有使用者選中的 markdown 文章
- 準備進入社交平台發文流程

---

## 待補充步驟 (Step 8-10)

### Step 8: Phase 18 - 社交平台內容生成

**前置動作**：
⚠️ **必須先清空 output 資料夾，避免 Step 9 抓到舊資料**
- 清空: `../phase18-social-automation/data/output/gemini/*.md`
- 清空: `../phase18-social-automation/data/output/chatgpt/*.md`

**功能描述**：
調用 Phase 18 的 `main.py`，使用 LLM API (Gemini/ChatGPT) 為選中的文章生成多平台社交內容

**輸入**：
- Phase 18 input: `../phase18-social-automation/data/input/*.md` (Step 7 選中的文章)

**輸出**：
- Markdown 格式: `../phase18-social-automation/data/output/{api}/{article_id}_{platform}.md`
  - 範例: `data/output/gemini/2370_Twitter.md`
  - 支援平台: Twitter, LinkedIn, IG

**執行命令**：
```bash
cd ../phase18-social-automation
python3 main.py
```

**相關 Phase**：Phase 18

---

### Step 9: Phase 18 - 抽取 JSON 內容

**前置動作**：
⚠️ **建議清空 json 資料夾，避免舊 JSON 檔案殘留**
- 清空: `../phase18-social-automation/data/json/gemini/*.json`
- 清空: `../phase18-social-automation/data/json/chatgpt/*.json`

**功能描述**：
調用 Phase 18 的 `extract_json.py`，從生成的 Markdown 檔案中抽取結構化 JSON 內容，供 API 串接使用

**輸入**：
- Phase 18 output: `../phase18-social-automation/data/output/{api}/*.md` (Step 8 生成的 Markdown)

**輸出**：
- JSON 格式: `../phase18-social-automation/data/json/{api}/{article_id}_{platform}.json`
  - Twitter: 推文陣列格式 `[{text: "..."}, ...]`
  - LinkedIn/IG: 段落陣列格式 `[{title: "...", paragraph: "..."}, ...]`

**執行命令**：
```bash
cd ../phase18-social-automation
python3 extract_json.py
```

**相關 Phase**：Phase 18

---

### Step 10: 互動式 Threads 發布流程

**前置動作**：
⚠️ **必須先清空 Phase 21 的 JSON 資料夾**
- 清空: `../phase21-threads-scheduler/posts/json/*.json`
- 原因：避免重複發文（Phase 21 會處理所有 JSON 檔案）

**功能描述（自動化 + 雙重確認）**：

1. **搬移 JSON 檔案**
   - 從 Phase 18 JSON 輸出中，僅選取 **LinkedIn 格式**的 JSON 檔案
   - 搬移至 Phase 21 的 `posts/json/` 資料夾

2. **第一次確認 - 審核內容** ⏸️
   ```
   JSON 檔案已準備好，請審核內容
   審核路徑: ../phase21-threads-scheduler/posts/json/

   確認審核完畢並準備添加時間戳記? (y/n):
   ```
   - 輸入 `n` 或 Ctrl+C: 安全退出，不執行後續步驟
   - 輸入 `y`: 繼續執行

3. **自動添加時間戳記**
   - 執行 `node scripts/add-timestamps.js`
   - 預設：下一個整點開始，每小時發布一篇
   - 顯示時間設定結果

4. **第二次確認 - 確認發布** ⏸️
   ```
   時間戳記已設定完成
   第一篇將於 [時間] 發布

   確認立即執行 Threads 發布? (y/n):
   ```
   - 輸入 `n`: 退出（JSON 已準備好，可稍後手動執行 npm start）
   - 輸入 `y`: 自動執行發布

5. **自動執行發布**
   - 執行 `npm start`（在 Phase 21 目錄下）
   - 顯示發布進度和結果

**輸入**：
- Phase 18 json: `../phase18-social-automation/data/json/gemini/*_LinkedIn.json`
  - 僅使用 **Gemini API** 生成的結果
  - 僅使用 **LinkedIn 格式**（Twitter 有字數限制問題）

**輸出**：
- Phase 21 posts/json: 準備發布的 JSON 檔案
- Phase 21 processed: 已發布的檔案備份（帶時間戳記）
- Phase 21 logs: 發布執行日誌

**執行流程**：
```bash
# 所有步驟由 orchestrator 自動執行

1. 清空 Phase 21 posts/json
2. 搬移 gemini/*_LinkedIn.json
3. 提示審核 → 等待使用者輸入 y/n
4. 執行 add-timestamps.js
5. 提示確認發布 → 等待使用者輸入 y/n
6. 執行 npm start（自動化）
```

**相關 Phase**：Phase 21 (Threads)

**互動節點**：
- ✋ **審核節點 1**：檢查 JSON 內容是否正確
- ✋ **審核節點 2**：確認時間戳記設定並決定是否發布

**優點**：
- ✅ 完全自動化（確認後一鍵完成）
- ✅ 雙重安全確認（內容審核 + 發布確認）
- ✅ 靈活退出（任一節點可中斷）
- ✅ 節省時間（不需手動 cd 和執行命令）

**注意事項**：
- Phase 21 會備份已處理檔案到 `processed/` 資料夾（加時間戳記前綴）
- 配置為 `delete_after_post: false`，原始檔案可能保留
- 任一確認節點輸入 `n` 都會安全退出，不執行後續步驟

---

## 技術考量

### Phase 18 相關問題
- [x] **配置檔選擇**：✅ 使用預設配置 `config/settings.yaml`
- [x] **API 選擇**：✅ 僅使用 Gemini API
- [x] **錯誤處理**：Phase 18 main.py 執行失敗時立即停止 Pipeline
- [x] **output 清理**：✅ Step 8 執行前必須清空 Phase 18 output 資料夾
- [x] **json 清理**：✅ Step 9 執行前建議清空 Phase 18 json 資料夾

### Step 10 需要確認的問題
- [x] **發布平台選擇**：✅ 僅使用 Threads (Phase 21)
- [x] **人工審核節點**：✅ 雙重確認（內容審核 + 發布確認）
- [x] **自動執行 npm start**：✅ 確認後自動執行（選項 A: 兩次確認）
- [x] **時間戳記設定**：✅ 自動執行 `add-timestamps.js`（預設參數）
- [x] **API 限制處理**：✅ Phase 21 已內建 retry 機制

### 檔案清理策略
- [x] **Step 8 前**：✅ 必須清空 Phase 18 output 資料夾 (`gemini/*.md`, `chatgpt/*.md`)
  - 原因：避免 Step 9 的 JSON 抽取混入舊資料
- [x] **Step 9 前**：✅ 建議清空 Phase 18 json 資料夾 (`gemini/*.json`, `chatgpt/*.json`)
  - 原因：避免舊 JSON 檔案殘留
- [x] **Step 10 前**：✅ 必須清空 Phase 21 posts/json 資料夾 (`*.json`)
  - 原因：避免重複發文（Phase 21 處理所有 JSON 檔案）

### 日誌與監控
- [ ] Phase 18 執行日誌記錄
- [ ] JSON 抽取成功/失敗統計
- [ ] Token 使用追蹤（Phase 18 已內建）
- [ ] 發文成功/失敗記錄（如果執行 Step 10）

---

## 參考資料

### 相關 Phase 文檔
- Phase 18: `/phase18-social-automation/README.md`
- Phase 19: `/phase19-twitter-scheduler/README.md`
- Phase 20: `/phase20-threads-api/README.md`
- Phase 21: `/phase21-threads-scheduler/README.md`

### 當前架構
```
Phase 18: 社交平台內容生成（Gemini/ChatGPT API）
          ↓ 產出 markdown 和 JSON 格式

Phase 19: Twitter 排程發文
          ↓ 使用 Phase 18 的 JSON 產出

Phase 21: Threads 排程發文
          ↓ 使用 Phase 18 的 JSON 產出
```

---

## 討論記錄

### [日期] - 初始需求討論
**決策**：先建立需求文檔，確認流程後再實作

**待確認**：後續 3 步的具體內容

---

## 下一步行動

1. [ ] 定義 Step 8-10 的具體功能
2. [ ] 確認技術考量中的問題
3. [ ] 設計錯誤處理和回滾機制
4. [ ] 更新 main.py 實作
5. [ ] 更新 README.md 文檔
