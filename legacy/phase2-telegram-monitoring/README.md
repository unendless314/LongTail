# Phase 2: Telegram 頻道監控系統

**Web3 項目早期發現系統 - 第二階段**

監控三個中文 Telegram 新聞頻道，擴展項目發現能力。

## 🚀 快速開始

### 1. 安裝依賴
```bash
pip3 install -r requirements.txt
```

### 2. 設定 API 憑證
```bash
# 複製環境設定檔
cp .env.example .env

# 編輯 .env 檔案，填入你的 Telegram API 憑證
# 從 https://my.telegram.org 取得 API_ID 和 API_HASH
```

### 3. 運行監控
```bash
python3 main.py
```

### 4. 檢視結果
```bash
ls data/  # 查看輸出的 JSON 檔案
```

## 📋 監控頻道

- ⚡️ **Followin 闪电快讯**：全球幣圈快訊聚合
- 📰 **PANews**：Web3/加密貨幣/區塊鏈新聞
- 🔗 **鏈新聞-ABMedia**：專業區塊鏈媒體

## 🔧 設定說明

### 環境變數 (.env)
```bash
# 必須設定
TELEGRAM_API_ID=你的API_ID
TELEGRAM_API_HASH=你的API_HASH

# 可選設定
OUTPUT_PATH=./data/           # 輸出目錄
UPDATE_INTERVAL=300          # 更新間隔(秒)
MIN_MESSAGE_LENGTH=20        # 最小訊息長度
```

### 關鍵字設定 (keywords.txt)
編輯 `keywords.txt` 檔案來自訂監控的關鍵字。

## 📊 輸出格式

```json
{
  "id": 12345,
  "date": "2024-08-27T10:30:00",
  "text": "原始訊息內容",
  "channel": "@followin_official", 
  "views": 1500,
  "forwards": 25,
  "replies": 8,
  "extracted_info": {
    "projects": ["BTC", "Ethereum"],
    "contracts": ["0x1234..."],
    "urls": ["https://example.com"]
  }
}
```

## 🔗 與 Phase 1 整合

Phase 2 的輸出可直接整合到 Phase 1 的 RSS 監控系統：

```bash
# 在 Phase 1 目錄執行
python3 main.py --telegram-data ../phase2-telegram-monitoring/data/
```

## 📁 目錄結構

```
phase2-telegram-monitoring/
├── README.md              # 本檔案
├── requirements.txt       # Python 依賴
├── .env.example          # 環境設定範例
├── main.py               # 主程式
├── setup.py              # 資料庫初始化
├── web.py                # Web 界面
├── config.py             # 配置管理
├── fetcher.py            # Telegram 抓取器
├── storage.py            # 消息存儲
├── analysis.py           # 項目分析 (復用 Phase 1)
├── html_utils.py         # 文字處理 (復用 Phase 1)
├── dedup_utils.py        # 去重邏輯 (復用 Phase 1)
├── db.py                 # 資料庫連接 (復用 Phase 1)
├── channels.csv          # 頻道清單
├── strategies/           # 分析策略 (複製 Phase 1)
├── data/                 # 數據庫和輸出目錄
├── logs/                 # 日誌目錄
├── docs/
│   ├── TECHNICAL_SPEC.md  # 技術規格文件
│   └── DEV_COMMANDS.md    # 開發命令指南
└── scripts/             # 輔助腳本
```

## ⚠️ 注意事項

1. **API 憑證：** 需要先到 [my.telegram.org](https://my.telegram.org) 申請 API 憑證
2. **網路需求：** 需要能正常存取 Telegram 服務
3. **速率限制：** 遵守 Telegram API 速率限制，避免被封鎖
4. **隱私保護：** 僅監控公開頻道，不儲存個人資訊

## 🔍 故障排除

### 常見問題

**Q: 無法連接到 Telegram API？**  
A: 檢查網路連接和 API 憑證是否正確

**Q: 沒有提取到項目資訊？**  
A: 調整關鍵字設定或檢查目標頻道是否有新內容

**Q: 記憶體使用過高？**  
A: 減少 `limit` 參數或增加清理頻率

### 日誌檢查
```bash
tail -f logs/telegram_monitor.log
```

## 📈 後續計劃

- [ ] 支援更多中文頻道
- [ ] 即時通知功能
- [ ] Web 管理介面
- [ ] 與 Phase 3-6 整合

---

**相關文檔：**
- [產品需求文件](Phase2-Telegram-監控系統-PRD.md)
- [技術規格文件](docs/TECHNICAL_SPEC.md)
- [Phase 1 RSS 監控](../phase1-rss-monitoring/)
- [專案總體規劃](../docs/完整實施計劃-多階段演進.md)