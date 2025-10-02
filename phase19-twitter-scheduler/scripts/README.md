# 工具腳本說明

此目錄包含 Twitter 排程系統的輔助工具腳本。

## add-timestamps.py

自動為 JSON 檔案的第一則推文添加時間戳記，適合批次處理多個待發布檔案。

### ⭐ 核心特色

**智能時間計算**：執行時自動計算「下一個整點」作為第一個發布時間，確保：
- ✅ 永遠有預留時間檢查
- ✅ 不會有過期發布的問題
- ✅ 時間點乾淨整齊（整點發布）

### 基本用法

```bash
# 最簡單的用法（自動使用下一個整點，每小時一個檔案）
python3 scripts/add-timestamps.py

# 查看說明
python3 scripts/add-timestamps.py --help
```

**範例情境**：
- 現在是 19:25 → 第一個檔案設為 20:00 (35分鐘後)
- 現在是 21:50 → 第一個檔案設為 22:00 (10分鐘後)
- 現在是 23:30 → 第一個檔案設為 00:00 明天 (30分鐘後)

### 常用參數

| 參數 | 說明 | 預設值 | 範例 |
|------|------|--------|------|
| `--start-time` | 指定開始時間（選填） | 下一個整點 | `--start-time "09:00"` 或 `--start-time "2025-10-03 09:00"` |
| `--interval` | 檔案間隔（分鐘） | 60 | `--interval 30` |
| `--dir` | JSON 檔案目錄 | posts/json | `--dir posts/json` |
| `--dry-run` | 模擬執行不實際修改 | false | `--dry-run` |

### 使用範例

#### 1. 最常用：自動下一個整點（推薦！）
```bash
python3 scripts/add-timestamps.py
```
無論何時執行，都會自動設定為下一個整點開始。

#### 2. 指定今晚 21:00 開始
```bash
python3 scripts/add-timestamps.py --start-time "21:00"
```
如果現在已過 21:00，會自動設為明天 21:00。

#### 3. 指定明天早上 9 點，每 30 分鐘一個
```bash
python3 scripts/add-timestamps.py --start-time "2025-10-03 09:00" --interval 30
```

#### 4. 模擬執行（先預覽不實際修改）
```bash
python3 scripts/add-timestamps.py --dry-run
```

#### 5. 指定不同目錄
```bash
python3 scripts/add-timestamps.py --dir posts/json-backup
```

### 功能說明

- ✅ **自動排序**：按檔名字母順序處理檔案
- ✅ **跳過已設定**：已有時間的檔案會自動跳過
- ✅ **格式驗證**：檢查 JSON 格式正確性
- ✅ **安全模式**：支援 `--dry-run` 先預覽
- ✅ **詳細報告**：顯示處理結果統計

### 輸出範例

```
📅 批次添加時間戳記工具

執行時間: 2025-10-02 (今天) 15:25
開始發布: 2025-10-02 (今天) 16:00 (35 分鐘後)
檔案間隔: 60 分鐘
目錄: posts/json
模式: ✏️  實際執行

找到 5 個 JSON 檔案

✅ post1.json - 已設定為 2025-10-02 16:00:00
✅ post2.json - 已設定為 2025-10-02 17:00:00
✅ post3.json - 已設定為 2025-10-02 18:00:00
⏭️  post4.json - 已有時間 (2025-10-02 15:00:00)，跳過
✅ post5.json - 已設定為 2025-10-02 19:00:00

📊 執行摘要：
  ✅ 成功處理: 4
  ⏭️  跳過: 1
  ❌ 錯誤: 0

✨ 完成！第一個檔案將在 35 分鐘後發布。
```

### 注意事項

1. **只修改第一則**：腳本只會為每個檔案的第一則推文添加時間
2. **自動跳過**：已有時間的檔案會自動跳過，不會覆蓋
3. **跨日處理**：如果間隔時間導致跨日，會自動計算正確日期
4. **時區**：時間戳記不包含時區資訊，系統會按 config.yaml 的時區設定處理
5. **預留時間**：使用預設值可確保至少有幾分鐘到一小時的預留時間
6. **Twitter 限制**：記得 Twitter 推文長度限制為 280 字元

### 工作流程建議

```bash
# 1. 先模擬執行看結果
python3 scripts/add-timestamps.py --dry-run

# 2. 確認無誤後實際執行
python3 scripts/add-timestamps.py

# 3. 檢查結果
ls -l posts/json/

# 4. 執行發文系統
python3 main.py
```

### 與 Threads 版本的差異

| 特性 | Twitter 版本 | Threads 版本 |
|------|-------------|--------------|
| 語言 | Python | Node.js |
| 字元限制 | 280 字元 | 500 字元 |
| 預設間隔 | 60 分鐘 | 60 分鐘 |
| 時間格式 | `YYYY-MM-DD HH:MM:SS` | `YYYY-MM-DD HH:MM:SS` |
| 執行方式 | `python3 scripts/add-timestamps.py` | `node scripts/add-timestamps.js` |

### 疑難排解

**Q: 執行時出現 "No module named 'xxx'" 錯誤？**
A: 確保已安裝 Python 3.8+ 版本，腳本使用的都是標準庫。

**Q: JSON 檔案格式有什麼要求？**
A: 必須是陣列格式，每個元素包含 `content`、`image`、`time` 欄位。

**Q: 可以只處理特定檔案嗎？**
A: 可以將要處理的檔案放到特定目錄，然後用 `--dir` 參數指定。

**Q: 時間設定錯誤怎麼辦？**
A: 直接編輯 JSON 檔案修改時間，或清空 `time` 欄位後重新執行腳本。
