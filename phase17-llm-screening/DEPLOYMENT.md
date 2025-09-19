# Phase 17 LLM篩選模塊 - 部署指南

## 快速開始

### 1. 環境準備
```bash
# 確保 Python 3.11+ 已安裝
python --version

# 克隆或進入項目目錄
cd phase17-llm-screening

# 安裝依賴
pip install -r requirements.txt
```

### 2. 配置設置
```bash
# 複製環境配置範例
cp .env.example .env

# 編輯配置文件
nano .env  # 或使用您偏好的編輯器
```

**必須配置項目：**
- `OPENAI_API_KEY`: 您的 OpenAI API 金鑰
- `DB_PATH`: Phase 16 數據庫路徑

### 3. 驗證配置
```bash
# 測試配置和數據庫連接
python main.py --stats-only

# 應該看到類似輸出：
# 總 URL 數量: XXXX
# 待篩選 URL 數量: XXXX
```

### 4. 測試運行
```bash
# 乾燥運行模式（不實際調用 API）
python main.py --dry-run --limit 5

# 小批量真實測試（需要有效 API key）
python main.py --limit 10
```

## 生產部署

### 環境需求
- **Python**: 3.11 或更高版本
- **記憶體**: 建議至少 512MB 可用記憶體
- **存儲**: 日誌目錄需要寫入權限
- **網路**: 需要能訪問 OpenAI API (api.openai.com)

### 配置優化

#### API 效能調優
```env
# 批次大小 - 平衡成本與效率
# config/settings.yaml 中設置 batch_size: 50

# 超時設置 - 根據網路環境調整
OPENAI_TIMEOUT=180  # 中國大陸建議 180-300

# 重試設置 - 提高穩定性
# config/settings.yaml 中設置 max_retries: 3
```

#### 日誌管理
```env
# 生產環境日誌配置
LOG_LEVEL=INFO
LOG_DIR=/var/log/phase17  # 或其他適當位置

# 手動日誌輪轉（如需要）
# 每月輪轉: mv phase17.log phase17_$(date +%Y_%m).log
```

### 監控和維護

#### 健康檢查
```bash
# 檢查數據庫連接
python main.py --stats-only

# 檢查 API 連接（小批量測試）
python main.py --limit 1

# 查看最近日誌
tail -f logs/phase17.log
```

#### 效能監控
```bash
# 監控記憶體使用
top -p $(pgrep -f "python.*main.py")

# 監控磁碟使用（日誌目錄）
du -sh logs/

# API 使用統計（從日誌分析）
grep "API 調用成功" logs/phase17.log | tail -10
```

## 常見問題排除

### 1. 數據庫相關錯誤
```
錯誤: Phase 16 數據庫文件不存在
解決: 確認 Phase 16 模塊已運行並檢查 DB_PATH 路徑
```

### 2. API 相關錯誤
```
錯誤: 401 Unauthorized
解決: 檢查 OPENAI_API_KEY 是否正確和有效

錯誤: 429 Rate limit exceeded
解決: 減少批次大小或增加重試延遲

錯誤: Timeout
解決: 增加 OPENAI_TIMEOUT 值
```

### 3. 網路相關問題
```
# 中國大陸用戶可能需要代理
export HTTPS_PROXY=http://your-proxy:port
export HTTP_PROXY=http://your-proxy:port

# 或在代碼中配置代理（需要修改 ChatGPTScreener）
```

### 4. 權限問題
```bash
# 確保日誌目錄權限
mkdir -p logs
chmod 755 logs

# 檢查數據庫讀取權限
ls -la ../phase16-url-collection/db/rss.db
```

## 自動化部署

### 使用 systemd（Linux）
創建服務文件 `/etc/systemd/system/phase17-screening.service`:

```ini
[Unit]
Description=Phase 17 LLM Screening Service
After=network.target

[Service]
Type=oneshot
User=your-user
WorkingDirectory=/path/to/phase17-llm-screening
Environment=PATH=/path/to/venv/bin
ExecStart=/path/to/venv/bin/python main.py
StandardOutput=append:/var/log/phase17/service.log
StandardError=append:/var/log/phase17/service.log

[Install]
WantedBy=multi-user.target
```

### 使用 cron 定期執行
```bash
# 編輯 crontab
crontab -e

# 每小時執行一次篩選
0 * * * * cd /path/to/phase17-llm-screening && python main.py >> /var/log/phase17/cron.log 2>&1

# 每天晚上執行完整篩選
0 2 * * * cd /path/to/phase17-llm-screening && python main.py --limit 1000 >> /var/log/phase17/daily.log 2>&1
```

### Docker 部署
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# 創建日誌目錄
RUN mkdir -p logs

CMD ["python", "main.py"]
```

```bash
# 構建和運行
docker build -t phase17-screening .
docker run -v /path/to/config:/app/config -v /path/to/logs:/app/logs phase17-screening
```

## 備份和恢復

### 數據備份
```bash
# 數據庫備份（如果需要）
cp ../phase16-url-collection/db/rss.db backups/rss_$(date +%Y%m%d).db

# 配置備份
tar -czf config_backup_$(date +%Y%m%d).tar.gz config/ .env
```

### 日誌輪轉
```bash
#!/bin/bash
# log_rotate.sh - 日誌輪轉腳本

cd /path/to/phase17-llm-screening/logs
DATE=$(date +%Y%m%d)

# 輪轉主日誌
if [ -f phase17.log ]; then
    mv phase17.log phase17_${DATE}.log
    gzip phase17_${DATE}.log
fi

# 輪轉錯誤日誌
if [ -f errors.log ]; then
    mv errors.log errors_${DATE}.log
    gzip errors_${DATE}.log
fi

# 清理 30 天前的日誌
find . -name "*.log.gz" -mtime +30 -delete
```

## 效能基準

### 典型處理速度
- **50 篇文章/批次**: 2-3 分鐘
- **1000 篇文章**: 40-60 分鐘
- **10000 篇文章**: 6-10 小時

### 成本估算
- **GPT-5-mini**: 約 $0.10 / 1000 篇文章
- **實際成本**: 依文章長度和摘要質量而定

### 系統資源
- **CPU**: 低使用率（主要等待 API 響應）
- **記憶體**: 50-100MB（批次處理）
- **網路**: 平均 10KB/批次（請求+響應）

---

**技術支援**: 如遇到問題，請檢查日誌文件或運行測試套件 `python test_all.py`