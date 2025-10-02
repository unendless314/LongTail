# Twitter 自動排程發文系統

基於 X API v2 的自動排程發文工具，支援單則推文和 Thread 連續發文。

## ⚠️ 重要提醒

**已知風險**: Thread 部分發布失敗時可能導致重複推文，詳見 [KNOWN_ISSUES.md](KNOWN_ISSUES.md)

## 🚀 快速開始

### 1. 安裝依賴
```bash
pip3 install -r requirements.txt
```

### 2. 設置 API 憑證
```bash
cp .env.example .env
# 編輯 .env 檔案，填入你的 Twitter API 憑證
```

### 3. 準備發文內容
將 CSV 或 JSON 檔案放入對應目錄：
- CSV 檔案: `posts/csv/`
- JSON 檔案: `posts/json/`

**💡 提示**: 可以使用輔助工具自動添加發布時間：
```bash
# 自動為 JSON 檔案添加時間戳記（下一個整點開始，每小時一個檔案）
python3 scripts/add-timestamps.py --dry-run  # 先預覽
python3 scripts/add-timestamps.py             # 實際執行
```

### 4. 執行發文
```bash
python3 main.py
```

## 📝 輸入格式

### CSV 格式 (`posts/csv/example.csv`)
```csv
content,image,time
"推文內容",photo.jpg,2024-01-01T10:00:00
"Thread 1/2: 開始...",,2024-01-01T11:00:00
"Thread 2/2: 結束...",end.png,
```

### JSON 格式 (`posts/json/example.json`)
```json
[
  {
    "content": "推文內容",
    "image": "image.jpg",
    "time": "2024-01-01T12:00:00"
  }
]
```

## 🛠️ 系統功能

- ✅ **混合格式**: 同時支援 CSV 和 JSON
- ✅ **Thread 支援**: 自動建立推文回覆鏈
- ✅ **圖片上傳**: 支援 JPG/PNG/GIF/WebP
- ✅ **時間排程**: 支援指定時間或立即發文
- ✅ **錯誤重試**: 發文失敗自動重試機制
- ✅ **檔案管理**: 自動備份/刪除已處理檔案

## 📋 配置說明

### config.yaml 主要設定
```yaml
input_format: csv          # csv, json, 或 both
posting:
  post_interval: 60        # Thread 內推文間隔 (秒)
  timezone: "Asia/Taipei"  # 時區設定
api:
  retry_attempts: 3        # 失敗重試次數
  retry_delay: 60         # 重試間隔 (秒)
```

## 📊 API 限制

- **Free Tier**: 500 posts/month
- **基本建議**: 謹慎使用，監控 API 用量

## 📁 目錄結構

```
phase19-twitter-scheduler/
├── main.py                 # 主程式
├── config.yaml            # 系統配置
├── .env                   # API 憑證 (需自建)
├── src/                   # 核心模組
├── scripts/               # 輔助工具腳本
│   ├── add-timestamps.py  # 批次添加時間戳記
│   └── README.md         # 工具說明文檔
├── posts/                 # 發文內容
│   ├── csv/              # CSV 格式檔案
│   └── json/             # JSON 格式檔案
├── images/               # 圖片資源
├── logs/                 # 執行日誌
├── processed/            # 已處理檔案備份
└── docs/                 # 技術文檔
```

## 🔍 故障排除

### 常見問題
1. **憑證錯誤**: 檢查 `.env` 檔案中的 API 憑證
2. **檔案格式錯誤**: 確認 CSV/JSON 格式正確
3. **API 限制**: 檢查是否超出配額限制

### 日誌檢查
```bash
# 檢查最新日誌
tail -f logs/$(date +%Y-%m-%d).log
```

## 🛠️ 輔助工具

### 批次添加時間戳記

自動為 JSON 檔案添加發布時間，支援：
- 自動計算下一個整點開始
- 檔案間隔時間自訂（預設 60 分鐘）
- 模擬執行預覽結果

```bash
# 查看完整說明
python3 scripts/add-timestamps.py --help

# 更多使用範例請參閱
cat scripts/README.md
```

## 📄 相關文檔

- [技術規格](docs/TECH_SPEC.md)
- [產品需求](docs/PRD.md)
- [已知問題](KNOWN_ISSUES.md)
- [實作計劃](docs/IMPLEMENTATION_PLAN.md)
- [工具腳本說明](scripts/README.md)

## 🎯 版本狀態

**當前版本**: MVP v1.0
**狀態**: 生產可用，但需注意 Thread 重複推文風險
**Code Review**: "低空飛過，算能用"

---

**⚠️ 使用前請務必閱讀 [KNOWN_ISSUES.md](KNOWN_ISSUES.md) 了解已知風險點**