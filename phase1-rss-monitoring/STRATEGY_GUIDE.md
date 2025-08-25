# 📊 策略配置指南 - CSV 系統使用手冊

## 🎯 總覽

RSS 監控系統現已支援 CSV 策略配置，讓關鍵字管理變得簡單高效：
- **維護成本降低 80%+** - 編輯 CSV 比修改 Python 程式碼簡單得多
- **任何人可編輯** - 不需程式設計技能，Excel/Google Sheets 即可
- **即時切換** - 環境變數控制，無需重啟系統

## 🔄 快速使用

### 查看現有策略
```bash
python3 switch_strategy.py list
```

### 切換策略運行
```bash
# 保守策略 (高精準度，少誤報)
RSS_STRATEGY=conservative python3 main.py

# 平衡策略 (預設，均衡精準度和覆蓋度)
RSS_STRATEGY=balanced python3 main.py

# 激進策略 (高覆蓋度，可能多檢出)
RSS_STRATEGY=aggressive python3 main.py
```

### 比較策略差異
```bash
python3 switch_strategy.py compare balanced aggressive
```

## 📝 CSV 檔案格式

**位置**: `strategies/[策略名].csv`

**格式**:
```csv
keyword,confidence,category,weight,notes
mainnet launch,high,launch_event,1.0,Strong indicator of project launch
testnet,medium,development,0.7,Development milestone
update,low,maintenance,0.4,General updates
```

**欄位說明**:
- **keyword**: 關鍵詞 (必要)
- **confidence**: 信心級別 `high|medium|low` (必要)
- **category**: 分類標籤 (選用，用於分析)
- **weight**: 權重值 (選用，未來評估框架使用)
- **notes**: 備註說明 (選用)

## 🎛️ 三種預設策略

### 🔴 Conservative (保守策略)
- **目標**: 高精準度，減少假陽性
- **關鍵字數**: 13 個
- **適用場景**: 重要決策，需要高可信度結果
- **特點**: 只關注最明確的項目發布信號

### 🟡 Balanced (平衡策略) - 預設
- **目標**: 平衡精準度和覆蓋度
- **關鍵字數**: 38 個
- **適用場景**: 日常監控，全面項目發現
- **特點**: MVP 系統驗證的最佳策略

### 🟢 Aggressive (激進策略)
- **目標**: 最大化覆蓋度，寧可錯殺不可放過
- **關鍵字數**: 41 個
- **適用場景**: 研究分析，確保不遺漏任何潛在項目
- **特點**: 包含更多開發階段和一般性關鍵字

## 🛠️ 自訂策略

### 1. 創建新策略
```bash
cp strategies/balanced.csv strategies/my_strategy.csv
# 編輯 my_strategy.csv
```

### 2. 測試新策略
```bash
RSS_STRATEGY=my_strategy python3 test_analysis.py
```

### 3. 比較效果
```bash
python3 switch_strategy.py compare balanced my_strategy
```

## 💡 策略調整建議

### 減少誤報 (False Positives)
1. 移除過於寬泛的關鍵字 (如 "update", "release")
2. 將某些關鍵字從 `high` 降級為 `medium`
3. 添加排除詞機制 (未來功能)

### 增加覆蓋度 (Recall)
1. 添加同義詞和縮寫 (如 "IDO", "Initial DEX Offering")
2. 包含更多技術術語
3. 添加各種語言變體

### 針對特定領域優化
```csv
# DeFi 專用策略範例
defi,high,sector,1.0,DeFi sector focus
yield farming,medium,defi,0.8,DeFi specific term
liquidity mining,medium,defi,0.8,DeFi specific term
```

## 📈 效果評估

### 即時比較
```bash
# 運行不同策略並比較結果數量
RSS_STRATEGY=conservative python3 main.py > conservative.log
RSS_STRATEGY=aggressive python3 main.py > aggressive.log

# 檢查檢出項目數差異
grep "檢測到.*個潛在項目" *.log
```

### 未來評估框架
Phase 1.2 將提供 scikit-learn 基礎的專業評估工具：
- 精準度 (Precision) 分析
- 召回率 (Recall) 分析  
- F1-Score 綜合指標
- 混淆矩陣詳細診斷

## ⚠️ 最佳實踐

### 策略管理
1. **小步迭代**: 一次只調整少量關鍵字
2. **測試先行**: 新策略先用 `test_analysis.py` 驗證
3. **記錄變更**: 在 notes 欄位記錄修改原因
4. **備份重要策略**: 重大修改前複製原檔案

### 效能考量
- 關鍵字數量不建議超過 100 個 (會影響處理速度)
- 避免過短關鍵字 (如單字，容易誤報)
- 優先使用具體的複合關鍵字

### 協作開發
```bash
# 團隊開發時的策略管理
git add strategies/
git commit -m "Add custom strategy for GameFi projects"
```

## 🔮 未來擴展

Phase 1.2 和 Phase 2 將支援：
- **權重系統**: weight 欄位的實際應用
- **分類過濾**: category 基礎的智能過濾
- **動態調整**: 基於檢測結果的自動優化建議
- **A/B 測試**: 自動化策略效果對比