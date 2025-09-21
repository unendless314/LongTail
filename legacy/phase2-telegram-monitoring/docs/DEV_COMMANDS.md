# Development Commands - Phase 2 Telegram Monitor

## 環境設置

### 1. 安裝依賴
```bash
pip install -r requirements.txt
```

### 2. Telegram API 配置
```bash
# 設置環境變數
export TELEGRAM_API_ID="your_api_id"
export TELEGRAM_API_HASH="your_api_hash"
export TELEGRAM_PHONE="your_phone_number"

# 或創建 .env 文件
echo "TELEGRAM_API_ID=your_api_id" > .env
echo "TELEGRAM_API_HASH=your_api_hash" >> .env
echo "TELEGRAM_PHONE=your_phone_number" >> .env
```

### 3. 數據庫初始化
```bash
python3 setup.py
```

## 日常開發命令

### 運行系統
```bash
# 基礎運行
python3 main.py

# DEBUG 模式
LOG_LEVEL=DEBUG python3 main.py

# 指定策略
TELEGRAM_STRATEGY=aggressive python3 main.py

# 乾跑模式 (不寫入數據庫)
DRY_RUN=true python3 main.py
```

### Web 界面
```bash
# 啟動 Web 服務
python3 web.py

# 訪問界面
open http://localhost:5002
```

## 數據庫管理

### 查看統計
```bash
# 數據庫統計信息
python3 setup.py

# 詳細統計
sqlite3 data/telegram.db "SELECT COUNT(*) as channels FROM channels;"
sqlite3 data/telegram.db "SELECT COUNT(*) as messages FROM messages;"
sqlite3 data/telegram.db "SELECT COUNT(*) as projects FROM potential_projects;"
```

### 數據查詢
```bash
# 查看最新消息
sqlite3 data/telegram.db "SELECT * FROM messages ORDER BY date_posted DESC LIMIT 10;"

# 查看項目發現
sqlite3 data/telegram.db "SELECT * FROM potential_projects ORDER BY detected_at DESC LIMIT 10;"

# 查看頻道狀態
sqlite3 data/telegram.db "SELECT title, fetch_status, last_checked FROM channels;"
```

### 數據清理
```bash
# 清理測試數據
rm -f data/telegram.db
python3 setup.py

# 清理會話文件
rm -f data/telegram_session.session
```

## 測試命令

### 運行測試套件
```bash
# 運行所有測試
python3 -m pytest scripts/tests/

# 運行特定測試
python3 -m pytest scripts/tests/test_telegram_fetcher.py

# 詳細輸出
python3 -m pytest scripts/tests/ -v

# 覆蓋率測試
python3 -m pytest scripts/tests/ --cov=.
```

### 單元測試
```bash
# 測試 Telegram 連接
python3 -m unittest scripts.tests.test_telegram_fetcher.TestTelegramConnection

# 測試消息存儲
python3 -m unittest scripts.tests.test_message_storage.TestMessageStorage

# 測試分析功能
python3 -m unittest scripts.tests.test_analysis.TestAnalysis
```

## 配置管理

### 策略切換
```bash
# 列出可用策略
ls strategies/*.csv

# 切換到保守策略
TELEGRAM_STRATEGY=conservative python3 main.py

# 切換到激進策略  
TELEGRAM_STRATEGY=aggressive python3 main.py
```

### 頻道管理
```bash
# 編輯頻道列表
nano channels.csv

# 驗證頻道格式
python3 scripts/cli/validate_channels.py

# 測試頻道連接
python3 scripts/cli/test_channels.py
```

## 日誌和調試

### 日誌查看
```bash
# 實時查看日誌
tail -f logs/telegram_monitor.log

# 查看錯誤日誌
grep "ERROR" logs/telegram_monitor.log

# 查看特定時間日誌
grep "2024-08-29" logs/telegram_monitor.log
```

### 調試工具
```bash
# 詳細調試模式
LOG_LEVEL=DEBUG python3 main.py

# 檢查配置
python3 -c "import config; print(config.__dict__)"

# 測試數據庫連接
python3 -c "from db import get_db_connection; print('DB OK')"
```

## 部署和維護

### 服務管理 (macOS)
```bash
# 創建 launchd 服務 (TODO: 需要創建 plist 文件)
cp phase2.telegram.monitor.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/phase2.telegram.monitor.plist

# 啟動服務
launchctl start phase2.telegram.monitor

# 停止服務
launchctl stop phase2.telegram.monitor

# 查看服務狀態
launchctl list | grep telegram
```

### 備份和恢復
```bash
# 備份數據庫
cp data/telegram.db data/telegram_backup_$(date +%Y%m%d).db

# 備份配置
tar -czf config_backup.tar.gz channels.csv strategies/ .env

# 恢復數據庫
cp data/telegram_backup_20240829.db data/telegram.db
```

## 性能監控

### 系統資源
```bash
# 內存使用
ps aux | grep python3 | grep main.py

# 文件大小
ls -lh data/telegram.db
du -sh logs/
```

### API 使用監控
```bash
# 查看 API 調用統計 (TODO: 需要實現)
python3 scripts/cli/api_stats.py

# 檢查 API 限制狀態
python3 scripts/cli/check_limits.py
```

## 故障排除

### 常見問題
```bash
# 1. Telegram API 認證失敗
rm data/telegram_session.session
python3 main.py  # 重新認證

# 2. 數據庫鎖定
rm data/telegram.db-wal data/telegram.db-shm
python3 setup.py  # 重建數據庫

# 3. 頻道訪問被拒
python3 scripts/cli/verify_channels.py  # 檢查頻道權限
```

### 日誌分析
```bash
# 錯誤統計
grep -c "ERROR" logs/telegram_monitor.log

# API 限制警告
grep "rate limit" logs/telegram_monitor.log

# 成功消息統計
grep -c "成功處理" logs/telegram_monitor.log
```

## 開發工具

### 代碼質量
```bash
# 代碼格式檢查
flake8 *.py

# 類型檢查 (如果使用 mypy)
mypy *.py

# 代碼安全檢查
bandit -r .
```

### 快速開發循環
```bash
# 1. 修改代碼
# 2. 運行單元測試
python3 -m pytest scripts/tests/test_specific_module.py -v

# 3. 快速功能測試
DRY_RUN=true LOG_LEVEL=DEBUG python3 main.py

# 4. 檢查結果
tail -10 logs/telegram_monitor.log
```

---

**使用提醒**: 開發時優先使用 `DRY_RUN=true` 模式避免污染生產數據，使用 `LOG_LEVEL=DEBUG` 獲取詳細調試信息。