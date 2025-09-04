# AI 大數據分批處理指南

## 核心策略：評估 → 策略 → 執行

### 1. 評估階段
```bash
# 資料總量
sqlite3 data/projects.db "SELECT COUNT(*) FROM projects;"

# 資料結構
sqlite3 data/projects.db ".schema projects"
sqlite3 -header -csv data/projects.db "SELECT * FROM projects LIMIT 5;"
```

### 2. 策略規劃
```bash
TOTAL_RECORDS=50000
BATCH_SIZE=1000
TOTAL_BATCHES=$((TOTAL_RECORDS / BATCH_SIZE + 1))

echo "任務規模：${TOTAL_RECORDS} 筆資料"
echo "批次計劃：每批 ${BATCH_SIZE} 筆，共 ${TOTAL_BATCHES} 批次"
```

### 3. 執行階段
```bash
# 初始化進度
echo "0" > temp/batch_progress.txt
echo "${TOTAL_BATCHES}" > temp/total_batches.txt
echo "${BATCH_SIZE}" > temp/batch_size.txt

# 分批處理
CURRENT_BATCH=$(cat temp/batch_progress.txt)
OFFSET=$((CURRENT_BATCH * BATCH_SIZE))

sqlite3 -header -csv data/projects.db \
  "SELECT * FROM projects LIMIT ${BATCH_SIZE} OFFSET ${OFFSET};" \
  > temp/batch_${CURRENT_BATCH}.csv

# 更新進度
echo "$((CURRENT_BATCH + 1))" > temp/batch_progress.txt
```

## ⚠️ Token 陷阱避坑

### 危險：大內容欄位
```bash
# ❌ 危險：包含巨大 content 欄位
sqlite3 -csv db "SELECT * FROM articles LIMIT 10;"

# ✅ 安全：選擇性讀取
sqlite3 -csv db "SELECT id, title, url FROM articles LIMIT 100;"
```

### 評估內容長度
```bash
sqlite3 db "SELECT AVG(content_length), MAX(content_length) FROM articles;"
sqlite3 db "SELECT COUNT(*) FROM articles WHERE content_length > 10000;"
```

### 批次大小建議
- 純結構化資料：BATCH_SIZE = 2000-5000
- 包含短文本：BATCH_SIZE = 1000-2000  
- **包含 HTML/RSS 內容：BATCH_SIZE = 10-50** ⚠️

## 應用場景

### 場景1：網頁內容分析
```bash
# 階段1：篩選候選
sqlite3 data/rss.db "SELECT id, title, url FROM articles 
WHERE title LIKE '%launch%' OR title LIKE '%new token%' 
LIMIT 30;"

# 階段2：WebFetch分析 (BATCH_SIZE=10)
WebFetch(url, "提取：項目名稱、代幣符號、供應量、發行方式")

# 階段3：結果合併
cat temp/batch_*.csv > temp/final_results.csv
```

**實測：** 3篇PoC → 33%成功率，~5K tokens/篇，30篇約150K tokens

### 場景2：資料去重
```bash
# 50,000筆資料，分50批次，每批1,000筆
BATCH_SIZE=1000
# 用戶回覆「繼續」處理下一批次
```

## 容錯處理
```bash
# 中斷恢復
CURRENT_BATCH=$(cat temp/batch_progress.txt)

# 邊界檢查
if [ ${CURRENT_BATCH} -ge ${TOTAL_BATCHES} ]; then
    echo "所有批次已完成"
    exit 0
fi
```

## 標準溝通模板

**開始時：**
```
任務分析完成：
- 資料總量：X 筆
- 分批策略：每批 Y 筆，共 Z 批次
- 預估工作量：Z 次請求

請回覆 "開始第一批次"
```

**處理中：**
```
批次 A/Z 已完成
- 已處理：A × Y 筆
- 剩餘批次：(Z-A) 個

請回覆 "繼續下一批次"
```

**完成時：**
```
所有批次處理完成！
- 總處理量：X 筆
- 輸出檔案：temp/batch_0.csv ~ temp/batch_(Z-1).csv
```

---
*關鍵：將「不可能的大任務」分解為「必然完成的小任務序列」*