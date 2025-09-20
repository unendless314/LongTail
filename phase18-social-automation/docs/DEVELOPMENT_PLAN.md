# Phase 18 開發計畫與時程表

## 專案概述

**專案名稱**: 社群發文自動化系統
**開發週期**: 5週 (25個工作天)
**開發模式**: 迭代式 MVP 開發
**團隊規模**: 1 個 Full-stack Developer

## 開發策略

### 核心原則
- **模組化優先**: 按功能模組獨立開發和測試
- **配置驅動**: 所有行為通過配置檔案控制，減少程式變更
- **成本控制**: 開發階段使用單 API + 單平台降低費用
- **迭代驗證**: 每階段都有可運行的功能進行驗證

### 技術債務管理
- **避免過度工程**: MVP 階段專注核心功能
- **預留重構空間**: 架構設計支援後續擴展
- **文檔同步更新**: 程式碼和文檔保持一致

## 開發階段分解

### Phase 1: 基礎架構 (Week 1)

**目標**: 建立核心框架和配置系統

| 任務 | 檔案 | 預估時間 | 優先級 |
|------|------|----------|---------|
| 資料結構定義 | `src/data_models.py` | 1天 | P0 |
| 異常處理框架 | `src/exceptions.py` | 0.5天 | P0 |
| 日誌和監控工具 | `src/logging_utils.py` | 0.5天 | P0 |
| 配置管理器實作 | `src/config_manager.py` | 1.5天 | P0 |
| 配置系統單元測試 | `tests/test_config_manager.py` | 0.5天 | P0 |
| 日誌系統測試 | `tests/test_logging_utils.py` | 0.5天 | P0 |
| Milestone 驗證 | 配置載入和多環境切換 | 0.5天 | P0 |

**可交付成果**:
- ✅ 完整的配置管理系統
- ✅ 支援 dev/test/prod 環境切換
- ✅ 配置驗證和錯誤處理
- ✅ 日誌系統和 Token 追蹤
- ✅ 基礎測試框架

**驗收標準**:
```bash
python -c "from src.config_manager import ConfigManager; ConfigManager('config/dev.yaml')"
python -c "from src.logging_utils import setup_logging, TokenTracker; print('Logging ready')"
pytest tests/test_config_manager.py tests/test_logging_utils.py -v
```

---

### Phase 2: API 客戶端 (Week 2)

**目標**: 實現雙 API 封裝和統一介面

| 任務 | 檔案 | 預估時間 | 優先級 |
|------|------|----------|---------|
| Gemini API 封裝 | `src/clients/gemini_client.py` | 2天 | P0 |
| ChatGPT API 封裝 | `src/clients/chatgpt_client.py` | 2天 | P0 |
| API 管理器實作 | `src/api_manager.py` | 1天 | P0 |
| API 客戶端測試 | `tests/test_api_clients.py` | 2天 | P0 |
| Milestone 驗證 | 雙 API 調用和 token 統計 | 1天 | P0 |

**可交付成果**:
- ✅ 統一的 API 調用介面
- ✅ 重試機制和錯誤處理
- ✅ Token 使用統計
- ✅ Web Search 功能整合

**驗收標準**:
```bash
# 測試 API 調用（需要真實 API key）
python -c "from src.api_manager import APIManager; print('API clients ready')"
pytest tests/test_api_clients.py -v
```

---

### Phase 3: 平台處理器 (Week 3)

**目標**: 實現通用平台處理和 prompt 系統

| 任務 | 檔案 | 預估時間 | 優先級 |
|------|------|----------|---------|
| Twitter 平台提示詞 | `prompts/twitter_master.txt` | 1天 | P0 |
| LinkedIn 平台提示詞 | `prompts/linkedin_master.txt` | 1天 | P0 |
| Instagram 平台提示詞 | `prompts/ig_master.txt` | 1天 | P0 |
| 通用平台處理器 | `src/platform_masters.py` | 1.5天 | P0 |
| 平台處理器測試 | `tests/test_platform_masters.py` | 1.5天 | P0 |
| Milestone 驗證 | 單一平台內容生成 | 1天 | P0 |

**可交付成果**:
- ✅ 配置驅動的平台處理
- ✅ 專業級 prompt 設計
- ✅ 零程式碼平台擴展能力
- ✅ Prompt 載入和驗證

**驗收標準**:
```bash
# 測試平台內容生成
python -c "from src.platform_masters import UniversalPlatformMaster; print('Platform processing ready')"
pytest tests/test_platform_masters.py -v
```

---

### Phase 4: 路由和輸出 (Week 4)

**目標**: 實現並行處理和結果管理

| 任務 | 檔案 | 預估時間 | 優先級 |
|------|------|----------|---------|
| 平台路由器實作 | `src/platform_router.py` | 2天 | P0 |
| 輸出管理器實作 | `src/output_manager.py` | 1.5天 | P0 |
| 主程式進入點 | `main.py` | 1天 | P0 |
| 端到端測試 | `tests/test_integration.py` | 2天 | P0 |
| Milestone 驗證 | 完整系統運行 | 1.5天 | P0 |

**可交付成果**:
- ✅ MVP 完整系統
- ✅ 批量處理能力
- ✅ 並行 API 調用
- ✅ 結構化結果輸出

**驗收標準**:
```bash
# 端到端測試
python main.py --config config/dev.yaml
ls data/output/gemini/  # 應該有生成的檔案
```

---

### Phase 5: 測試與優化 (Week 5)

**目標**: 系統穩定性和品質驗證

| 任務 | 檔案 | 預估時間 | 優先級 |
|------|------|----------|---------|
| 集成測試完善 | `tests/test_integration.py` | 2天 | P0 |
| 異常情況測試 | `tests/test_error_handling.py` | 1天 | P1 |
| 效能測試和優化 | `tests/test_performance.py` | 1天 | P1 |
| 文檔和範例完善 | `docs/API_REFERENCE.md` | 2天 | P1 |
| 最終驗證 | 生產就緒檢查 | 1天 | P0 |

**可交付成果**:
- ✅ 生產就緒的系統
- ✅ 完整的測試覆蓋
- ✅ 效能優化
- ✅ 完整的使用文檔

**驗收標準**:
```bash
# 完整測試套件
pytest tests/ -v --cov=src
python main.py --config config/settings.yaml  # 生產配置測試
```

## 關鍵里程碑

| Week | Milestone | 驗收標準 | 交付物 |
|------|-----------|----------|---------|
| W1 | 配置系統可用 | 多環境配置載入正常 | ConfigManager + 測試 |
| W2 | API 客戶端完成 | 雙 API 可正常調用 | API clients + 統一介面 |
| W3 | 平台處理完成 | 單平台內容生成成功 | Platform masters + prompts |
| W4 | MVP 系統完成 | 端到端批量處理成功 | 完整可運行系統 |
| W5 | 生產就緒 | 所有測試通過 | 生產級系統 + 文檔 |

## 風險管理

### 技術風險

| 風險 | 影響 | 緩解措施 |
|------|------|----------|
| API 配額超限 | 高 | 開發環境使用單 API，小批量測試 |
| prompt 效果不佳 | 中 | prompt 可獨立調整，不影響程式開發 |
| 並行處理複雜度 | 中 | 先實現串行，再優化為並行 |
| 依賴庫版本衝突 | 低 | 使用 requirements.txt 鎖定版本 |

### 時程風險

| 風險 | 影響 | 緩解措施 |
|------|------|----------|
| prompt 設計耗時 | 中 | 使用簡化版本先驗證架構 |
| API 調試時間長 | 高 | 預備 mock API 進行離線開發 |
| 測試案例設計複雜 | 低 | 優先核心功能測試，細節後續補充 |

## 開發環境配置

### 成本控制策略
```yaml
# config/dev.yaml - 開發專用
apis:
  gemini: {enabled: true}   # 只用一個 API
  chatgpt: {enabled: false}
platforms:
  Twitter: {enabled: true}  # 只測試一個平台
  LinkedIn: {enabled: false}
  IG: {enabled: false}
input:
  folder_path: "data/test-input"  # 小量測試資料
```

### 測試資料準備
```bash
# 準備 1-2 篇短文章用於開發測試
echo "# Test Article\nShort crypto content for testing..." > data/test-input/test_article.md
```

## 交付檢查清單

### 程式碼品質
- [ ] 所有模組有對應的單元測試
- [ ] 測試覆蓋率 > 80%
- [ ] 程式碼符合 Python PEP8 標準
- [ ] 所有函數有適當的型別註解和文檔字串

### 功能完整性
- [ ] 支援 dev/test/prod 三種環境配置
- [ ] 雙 API 可獨立開關和並行處理
- [ ] 平台可零程式碼擴展
- [ ] 錯誤處理和重試機制完整
- [ ] 批量處理和進度顯示

### 文檔完整性
- [ ] README.md 包含快速開始指南
- [ ] API_REFERENCE.md 包含詳細使用說明
- [ ] 所有配置檔案有詳細註解
- [ ] 錯誤訊息清楚易懂

---

**計畫版本**: v1.0
**最後更新**: 2025-09-20
**負責人**: Phase 18 開發團隊