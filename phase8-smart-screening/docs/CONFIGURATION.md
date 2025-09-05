# 配置管理指南

## 🔒 安全原則

**✅ .env 配置**: 統一使用環境變數格式，安全且標準化
**✅ 完全外部化**: 所有敏感資訊和可調參數已從代碼中完全移除  
**✅ Git 安全**: .env 檔案已加入 .gitignore，不會意外提交
**✅ 註釋支持**: 支援行尾註釋，參數說明清楚易懂

## 📋 配置方式

### 1. 配置檔案 (推薦)
```bash
# 從範例複製
cp .env.sample .env

# 編輯 .env 檔案填入您的設定
nano .env
```

### 2. 自動初始化
```bash
# 自動從範例創建 .env
python3 config.py --init
```

### 3. 互動式設定
```bash
# 互動式設定 API keys
python3 config.py --setup
```

### 4. 模組布局與建議用法（Phase 8 優化後）
- `config.py`: 薄殼入口，保留原有匯出與 CLI
- `config_pkg/core.py`: 核心（解析/驗證/分組/熱重載）
- `config_pkg/cli_tools.py`: CLI 工具（setup/init/check）
- 建議透過 `utils.config_loader` 使用，以避免路徑問題：

```python
from utils.config_loader import get_config, reload_config

cfg = get_config()
llm_cfg = cfg.get_llm_config('openai')

# 修改 .env 後做原子化重載
if not reload_config():
    print('reload failed; keep previous config')
```

## 🎛️ 可配置項目

### API Keys (.env)
```bash
OPENAI_API_KEY=sk-your-openai-api-key-here
CLAUDE_API_KEY=your-claude-api-key-here
```

### LLM 設定
```bash
# OpenAI 設定
OPENAI_MODEL=gpt-5-mini                  # 與程式預設一致（見 .env.sample）
OPENAI_MAX_TOKENS=2000                     # 預設 2000（Stage1 用）
OPENAI_TEMPERATURE=1.0                    # 0.0-1.0, 越低越一致
OPENAI_RATE_LIMIT=60                        # 每分鐘請求數

# Claude 設定
CLAUDE_MODEL=claude-3-haiku-20240307        # 可選: haiku, sonnet, opus
CLAUDE_MAX_TOKENS=2000                       # 預設 2000（Stage1 用）
CLAUDE_TEMPERATURE=0.1                      # 0.0-1.0, 越低越一致
CLAUDE_RATE_LIMIT=60                        # 每分鐘請求數
```

### 處理參數
```bash
# Stage 1 - 標題級快速篩選
STAGE1_BATCH_SIZE=50                        # 每批處理文章數
STAGE1_MAX_RETRIES=1                        # 失敗重試次數
STAGE1_TIMEOUT_SECONDS=120                  # 請求超時

# Stage 2 - 深度內容分析  
STAGE2_BATCH_SIZE=10                        # 較小批次，因為使用更多tokens
STAGE2_MAX_RETRIES=2                        # 更多重試，因為分析成本較高
STAGE2_TIMEOUT_SECONDS=300                  # 更長超時，需要抓取完整內容
```

### RSS 抓取設定
```bash
RSS_REQUEST_TIMEOUT=30                      # RSS請求超時秒數
RSS_REQUEST_DELAY=1                         # 請求間隔秒數，避免被封鎖
RSS_MAX_RETRIES=3                           # RSS請求失敗重試次數
RSS_BACKOFF_BASE=2                          # 重試時的指數退避基數
RSS_MAX_ERRORS=10                           # 批次處理最大容許錯誤數
RSS_USER_AGENT=Phase8-RSS-Fetcher/1.0      # 請求時的User-Agent
RSS_PROGRESS_INTERVAL=10                    # 每處理N個源報告一次進度
RSS_UPDATE_HOURS=24                         # 多少小時後重新抓取源
RSS_TIME_ESTIMATE_FACTOR=3                  # 預估時間係數（每個源N秒）
```

### 存儲路徑
```bash
DATABASE_PATH=data/index.db                 # SQLite資料庫路徑
CONTENT_BASE_PATH=data/content               # 文章內容存放目錄
RESULTS_PATH=data/results                   # 處理結果存放目錄
BACKUP_ENABLED=true                         # 是否啟用自動JSON備份
```

### 安全設定
```bash
HIDE_API_KEYS_IN_LOGS=true                  # 在日誌中隱藏API keys
TOKEN_USAGE_ALERTS_ENABLED=true             # 啟用token使用量監控
DAILY_TOKEN_LIMIT=100000                    # 每日token使用上限
DAILY_COST_LIMIT_USD=10.0                   # 每日成本上限(美元)
```

### 性能調優
```bash
MAX_CONCURRENT_REQUESTS=5                   # 最大並發請求數，根據API等級調整
REQUEST_DELAY_MS=100                        # 請求間延遲毫秒數，避免rate limit  
MEMORY_LIMIT_MB=1024                        # 記憶體使用上限(MB)
```

### System Prompts 設定
```bash
STAGE1_SYSTEM_PROMPT_FILE=prompts/stage1_system.txt
STAGE2_SYSTEM_PROMPT_FILE=prompts/stage2_system.txt

# Prompt 撰寫指南：
# - 明確指定輸出格式 (JSON)
# - 包含具體判斷標準
# - 控制回應長度 (Stage1: 50字內, Stage2: 200字內)
# - 使用繁體中文或英文
# - 可參考 prompts/stage*_example.txt 範例
# - 檔案不存在時會使用內建預設 prompt
```

## 📝 System Prompts 管理

### 目錄結構
```
prompts/
├── stage1_system.txt        # Stage1 實際提示詞
├── stage2_system.txt        # Stage2 實際提示詞
├── stage1_example.txt       # Stage1 撰寫範例和指導
└── stage2_example.txt       # Stage2 撰寫範例和指導
```

### 撰寫指南

#### Stage 1 提示詞要點
- **角色定義**: 明確 AI 的專業身份 (如: Web3 內容分析師)
- **任務描述**: 清楚說明篩選目標 (新項目發布識別)
- **判斷標準**: 具體的分類標準 (relevant/irrelevant/uncertain)
- **輸出格式**: 指定 JSON 結構和欄位要求

#### Stage 2 提示詞要點
- **提取目標**: 明確列出需要的資訊類別
- **品質要求**: 強調準確性勝過完整性
- **結構化輸出**: 詳細的 JSON 欄位定義
- **容錯處理**: 支援部分資訊缺失的情況

### 自訂範例

#### DeFi 專用 Stage1 提示詞
```
你是 DeFi 專案分析專家。請判斷文章是否描述新的去中心化金融項目發布。

重點關注：
• DEX/AMM 協議發布
• 流動性挖礦計畫啟動  
• DeFi 基礎設施項目
• 跨鏈橋和互操作性方案

JSON 回應：
{"result": "relevant|irrelevant|uncertain", "confidence": "high|medium|low", "reasoning": "判斷理由"}
```

#### GameFi 專用 Stage2 提示詞
```
你是 GameFi 項目資訊提取專家。請從文章中提取遊戲化 DeFi 項目資訊。

提取重點：
• 遊戲類型和玩法機制
• P2E (Play-to-Earn) 經濟模型
• NFT 資產和道具系統
• 公會和社群功能
• 代幣分配和獎勵機制

JSON 回應格式：
{
  "project_name": "項目名稱",
  "game_type": "遊戲類型",
  "p2e_mechanism": "P2E 機制",
  "nft_system": "NFT 系統",
  "tokenomics": "代幣經濟",
  "confidence": "high|medium|low"
}
```

### Fallback 機制
1. **檔案優先**: 從 `.env` 指定的檔案讀取
2. **自動 fallback**: 檔案不存在時使用內建預設值
3. **錯誤容錯**: 檔案損壞時依然能正常運作
4. **日誌提示**: 清楚記錄使用的提示詞來源

## 🔍 配置檢查

```bash
# 檢查配置狀態和驗證
python3 config.py --check

# 檢查系統前提條件
python3 cli.py --check

# 互動式 API key 設定
python3 config.py --setup
```

## 🛡️ 最佳實踐

1. **永不硬編碼**: 所有敏感資訊都透過 .env 管理
2. **版本控制**: 只提交 .env.sample 檔案，實際配置不上傳
3. **權限控制**: 設定 .env 檔案適當的檔案權限 (`chmod 600 .env`)
4. **定期輪換**: 定期更換 API keys
5. **監控使用**: 啟用成本和使用量警報
6. **註釋管理**: 充分利用行尾註釋來記錄參數用途

## 📁 配置檔案結構

```
.env                 # 主配置檔案 (不上傳)
.env.sample          # 配置範本 (上傳)
.gitignore           # 確保 .env 不被追蹤
config.py            # 配置管理工具
```

## ⚙️ 配置工具使用

### 初始化配置
```bash
# 從範例創建 .env
python3 config.py --init
```

### 設定 API Keys
```bash
# 互動式設定
python3 config.py --setup
```

### 驗證配置
```bash
# 檢查所有配置是否正確
python3 config.py --check
```

## 🔧 故障排除

### 配置檔案問題
```bash
# .env 格式錯誤
❌ 配置驗證失敗:
  • OPENAI_MAX_TOKENS=200# 註釋 不是有效的數值

# 解決方法：確保註釋前有空格
OPENAI_MAX_TOKENS=200                       # 註釋 ✅
```

### API Key 問題
```bash
# 未設定 API key
❌ 未設定 OPENAI_API_KEY
💡 請在 .env 中設定您的 OpenAI API key

# API key 格式錯誤
❌ OPENAI_API_KEY 格式錯誤，應該以 'sk-' 開頭
```

### 數值範圍問題
```bash
# 超出範圍
❌ OPENAI_TEMPERATURE=2.0 超出範圍 [0.0, 1.0]
💡 請修改 .env 後重試
```

## 📖 範例配置

完整的 .env 範例請參考專案根目錄的 `.env.sample` 檔案，包含：
- 所有可配置參數
- 詳細的參數說明
- 推薦的預設值
- 使用場景指導

## 🚀 快速配置檢查清單

- [ ] 複製 `.env.sample` 為 `.env`
- [ ] 設定至少一個 API key (OPENAI 或 CLAUDE)
- [ ] 根據需求調整批次大小
- [ ] 設定適當的成本限制
- [ ] 執行 `python3 config.py --check` 驗證
- [ ] 確認 `.env` 已加入 .gitignore
