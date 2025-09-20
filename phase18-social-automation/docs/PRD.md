# Phase 18 PRD：社群發文自動化系統

## 1. 專案概述

### 1.1 專案目標
基於 Phase 13 產出的高評分加密貨幣文章分析結果，開發自動化社群平台發文創作系統，將高價值內容轉化為平台優化的原創社群貼文。

### 1.2 核心價值主張
- **合規創作**：根據輸入文章內容，進行社交平台發表用的二次創作
- **平台優化**：針對 Twitter、LinkedIn、Instagram 的特性定制內容
- **自動化效率**：減少手動創作時間，提升內容產出效率

### 1.3 成功指標
- **內容產出量**：每篇文章生成3個平台的優質貼文
- **內容品質**：生成內容的適切性和原創性
- **系統效率**：單次處理時間 < 60秒
- **成本控制**：API 調用 token 消耗監控

## 2. 目標用戶與場景

### 2.1 目標用戶
- **加密貨幣內容創作者**：需要高效產出多平台內容
- **社群運營人員**：負責品牌或項目的社群媒體管理
- **個人投資者**：希望分享市場觀點和分析

### 2.2 使用場景
1. **突發新聞響應**：快速將重要新聞轉化為社群內容
2. **定期內容產出**：日常的市場分析和觀點分享
3. **教育性內容**：將複雜概念轉化為易懂的社群貼文

## 3. 功能需求

### 3.1 核心功能

#### 3.1.1 智能內容理解與二次創作
- **輸入**：Markdown 格式的加密貨幣相關主題文章
- **處理**：
  - 文章內容理解和關鍵訊息提取
  - 根據平台特性進行內容改寫和潤飾
  - 融入個人觀點和評論性視角
- **輸出**：可直接用於社群平台發布的完整貼文內容

#### 3.1.2 Web Search 資料補強
> **MVP 實作註記**：使用 LLM 內建的 Web Search 功能，透過 prompt 指導主動搜尋，無需額外程式模組。

- **使用策略**：透過 prompt 指導 LLM 主動搜尋相關資訊，豐富創作內容
- **技術實作**：
  - **Gemini**: 原生 Web Search 功能，在 prompt 中指導使用
  - **ChatGPT**: Web Search tool 配置 (`web_search_enabled: true`)
  - **實作方式**: Platform Master prompt 包含搜尋指導語句
- **搜尋重點**（由 prompt 指導）：
  - 項目最新動態和官方消息
  - 即時市場數據和價格變化
  - 相關政策法規和監管動向
  - 競品對比和行業趨勢
  - 技術發展和社群討論
- **例外情況**：純邏輯推理、數學計算、理論分析等明顯不需網路參考的內容

#### 3.1.3 平台特化內容生成
**TwitterMaster**
- 內容格式：Twitter Thread（多則串聯）
- 單則限制：280字以內，通常 3-8 則組成完整 Thread
- 特色：追求即時性、話題性、轉發價值、節奏感強
- 輸出：完整的 Thread 串文 + 每則的功能定位（開場/論述/總結等）

**LinkedInMaster**
- 字數範圍：600-1200字（長篇深度內容）
- 特色：思想領導力、教育啟發、商業洞察、挑戰性觀點
- 內容風格：
  - **思想領導**：提出獨到見解，建立專業權威
  - **教育導向**：分享知識而非硬銷，啟發讀者思考
  - **互動設計**：以問題結尾，鼓勵專業討論
  - **數據支撐**：用具體數據和案例增強說服力
- 格式要點：
  - 多圖片或文檔格式（提升互動率）
  - 3-5個精準 hashtag（品牌+行業+趨勢）
  - 原生內容優於外部連結
- 輸出：完整專業文章 + 視覺素材建議 + hashtag 策略 + 互動問題設計

**IGMaster**
- 字數範圍：125-2200字（考慮截斷效果，重點前置）
- 特色：視覺導向、故事性、情感共鳴、生活化表達
- 內容格式：Carousel 滑動字卡設計（2-10張圖卡）
- 格式要點：
  - 前125字必須吸引人（避免被截斷）
  - 每張字卡的標題和重點內容規劃
  - 支援 emoji 和視覺元素描述
  - 3-5個精準 hashtag
  - 互動性設計（提問、投票等）
- 輸出：完整 IG 貼文 + Carousel 字卡設計 + 視覺建議 + hashtag 策略

### 3.2 輔助功能

#### 3.2.1 動態平台配置
- **零程式碼擴展**：新增平台無需修改任何程式碼
- **配置驅動**：平台資訊完全由 YAML 配置檔案控制
- **通用處理器**：使用統一的 UniversalPlatformMaster 處理所有平台
- **檔名自動化**：根據配置的平台鍵值自動生成輸出檔名
- **簡單兩步驟**：
  1. 在 `config/settings.yaml` 添加平台配置
  2. 創建對應的 prompt 檔案

**新增平台範例**：
```yaml
platforms:
  YT:
    system_prompt_file: "prompts/youtube_master.txt"
    enabled: true
```

#### 3.2.2 內容品質控制
> **MVP 實作註記**：透過 Platform Master prompt 設計實現，包含品質控制指導語句，無需獨立程式模組。

- **實作方式**：在各平台 prompt 中內建品質控制指導
- **控制項目**：
  - 敏感詞過濾（prompt 指導避免爭議內容）
  - 事實查核提醒（prompt 指導標註不確定資訊）
  - 版權風險評估（prompt 指導二次創作和引用規範）

#### 3.2.3 發布策略建議
> **MVP 實作註記**：整合到各平台內容輸出中，作為 Platform Master 的標準輸出格式組成部分。

- **實作方式**：Platform Master 標準輸出包含策略建議區塊
- **包含內容**：
  - 最佳發布時機
  - hashtag 策略
  - 互動促進建議

## 4. 技術架構

### 4.1 系統架構設計

```
輸入層：Markdown 文章
    ↓
分析層：內容分析 + Web Search 補強
    ↓
生成層：三個 PlatformMaster 並行處理
    ↓
輸出層：結構化的多平台內容 + 策略建議
```

### 4.2 核心技術選型

#### 4.2.1 LLM API 雙軌配置
- **多 API 支援**：同時支援 Gemini 和 ChatGPT API
- **A/B 測試機制**：可開啟單一或雙軌並行處理進行效果對比
- **配置開關**：
  ```yaml
  apis:
    gemini:
      enabled: true     # true/false
      model: "gemini-2.5-flash"
    chatgpt:
      enabled: true     # true/false
      model: "gpt-5-mini"
  ```
- **執行邏輯**：
  - 兩個都 `true`：並行處理，產出兩套結果用於對比
  - 單一 `true`：使用該 API 處理
  - 兩個都 `false`：報錯拒絕執行

**Token 計數技術備註**：
- **Gemini API**：回應中 `usage_metadata` 包含 `prompt_token_count` 和 `candidates_token_count`
- **ChatGPT API**：回應中 `usage` 包含 `prompt_tokens` 和 `completion_tokens`
- **顯示格式**：輸入 token / 輸出 token（例：1,247 / 2,893）

#### 4.2.2 Web Search 整合
- **技術方案**：
  - **Gemini**：原生 Web Search 功能
  - **ChatGPT**：Web Search tool 功能
- **搜尋策略**：關鍵詞提取 + 限制搜尋範圍
- **結果處理**：篩選相關性高的資料進行整合
- **公平比較**：確保兩個 API 都具備 Web Search 能力，維持 A/B 測試的公正性

### 4.3 數據流設計

#### 4.3.1 輸入處理
1. **接收文章**：用戶提供 Markdown 格式的加密貨幣文章
2. **長度檢查**：確認文章長度在合理範圍內（避免 API 成本浪費或超限）

#### 4.3.2 並行處理
```
主流程：文章分析
    ↓
並行分支：
├── TwitterMaster 處理
├── LinkedInMaster 處理
└── IGMaster 處理
    ↓
結果整合：統一輸出格式
```

#### 4.3.3 輸出結構和路徑分離
**檔案路徑分離**：
```
data/output/
├── gemini/                     # Gemini API 結果
│   ├── 2370_Twitter.md
│   ├── 2370_LinkedIn.md
│   ├── 2370_IG.md
│   ├── 2371_Twitter.md
│   └── ...
└── chatgpt/                    # ChatGPT API 結果
    ├── 2370_Twitter.md
    ├── 2370_LinkedIn.md
    ├── 2370_IG.md
    ├── 2371_Twitter.md
    └── ...
```

**檔名規則**：`{原文ID}_{平台鍵值}.md`

**平台配置範例**：
```yaml
platforms:
  Twitter:
    system_prompt_file: "prompts/twitter_master.txt"
    enabled: true
  LinkedIn:
    system_prompt_file: "prompts/linkedin_master.txt"
    enabled: true
  IG:
    system_prompt_file: "prompts/ig_master.txt"
    enabled: true
  # 未來擴展：
  # YT:
  #   system_prompt_file: "prompts/youtube_master.txt"
  #   enabled: true
```

**Markdown 輸出格式**：
```markdown
# 社群內容生成結果
> 生成模型：Gemini 2.5 Flash / GPT-5 Mini
> Token 使用：輸入 1,247 / 輸出 2,893

## Twitter Thread
[完整 Thread 串文]

## LinkedIn 文章
[專業深度分析]

## Instagram Carousel
[視覺化字卡設計]

## 使用建議
- 發布時機建議
- Hashtag 策略
- 互動促進方法
```

## 5. 實施計劃

### 5.1 Phase 1：MVP 開發（Week 1-2）
- [ ] 開發三個 PlatformMaster 的 System Prompt（含 Web Search 指令）
- [ ] 實現雙 API 架構（Gemini + ChatGPT）和配置開關
- [ ] 建立輸入處理和多路徑輸出格式化
- [ ] 完成單平台功能測試和 API 切換驗證

### 5.2 Phase 2：多平台整合（Week 3）
- [ ] 實現三個 PlatformMaster 並行處理
- [ ] 建立統一的 Markdown 輸出格式
- [ ] 實現錯誤處理和重試機制
- [ ] 完成端到端功能測試

### 5.3 Phase 3：品質優化（Week 4）
- [ ] 根據測試結果調整各平台 Prompt
- [ ] 優化 Web Search 使用策略（在 prompt 中指導）
- [ ] 實現內容品質控制機制
- [ ] 建立 Token 消耗監控機制

### 5.4 Phase 4：A/B 測試驗證（Week 5-6）
- [ ] 使用 Phase 13 的高評分文章進行雙 API 對比測試
- [ ] 開啟雙軌並行模式，生成兩套結果進行人工比較
- [ ] 人工評估 Gemini vs ChatGPT 在不同平台的表現差異
- [ ] 根據測試結果決定生產環境使用的最佳 API

## 6. 風險與挑戰

### 6.1 技術風險
- **API 穩定性**：Gemini API 的可用性和響應時間
- **成本控制**：Web Search 功能增加 API 成本
- **內容品質**：生成內容的一致性和準確性

### 6.2 業務風險
- **版權合規**：確保生成內容為合法的二次創作
- **市場適應**：社群平台算法和政策變化
- **用戶接受度**：AI 生成內容的市場認可度

### 6.3 緩解策略
- 建立多重 API fallback 機制
- 實施嚴格的內容審核流程
- 持續監控和優化系統表現
- 保持人工審核的介入能力

## 7. 後續發展

### 7.1 短期優化
- 增加更多 Persona 支援
- 實現用戶偏好學習
- 建立成效追蹤機制

### 7.2 長期擴展
- 支援 YouTube 短視頻腳本生成
- 整合更多數據源（市場數據、技術指標）
- 建立多語言內容生成能力

---

**文檔版本**：v1.0
**最後更新**：2025-09-19
**負責人**：Phase 18 開發團隊