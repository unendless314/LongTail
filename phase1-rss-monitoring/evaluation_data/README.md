# RSS 監控系統評估框架

這個目錄包含了完整的項目檢測評估系統，用於量化分析和持續改進 RSS 監控系統的表現。

## 🎯 評估系統架構

### 核心組件
- **`evaluation_system.py`** - 主要評估框架，計算各種指標
- **`baseline_export.py`** - 基準數據集導出和分析工具
- **`test_evaluation.py`** - 評估系統的單元測試

### 評估數據文件
- **`baseline_dataset.csv`** - 完整的基準數據集 (632個檢測結果)
- **`labeling_sample.csv`** - 分層抽樣標注樣本 (45個代表性樣本)
- **`evaluation_report_*.json`** - 自動化評估報告
- **`dataset_analysis_*.json`** - 數據集分析報告
- **`metrics_history.json`** - 評估指標歷史記錄

## 📊 評估指標體系

### 1. 精準度 (Precision)
```
精準度 = 真陽性 / (真陽性 + 假陽性)
```
衡量檢測結果中真實項目的比例

### 2. 召回率 (Recall)  
```
召回率 = 真陽性 / (真陽性 + 假陰性)
```
衡量真實項目中被正確檢測的比例

### 3. F1 分數
```
F1 = 2 * (精準度 * 召回率) / (精準度 + 召回率)
```
精準度和召回率的調和平均數

### 4. 檢測率
```
檢測率 = 項目檢測數 / 文章總數
```
平均每篇文章的項目檢測數量

### 5. 信心度分佈
- **High**: 高信心度檢測比例 (目前: 57.9%)
- **Medium**: 中信心度檢測比例 (目前: 36.6%)
- **Low**: 低信心度檢測比例 (目前: 5.5%)

### 6. 關鍵字有效性
評估每個關鍵字的檢測效果和信心度分佈

## 🚀 使用指南

### 第一步：生成基準數據集
```bash
# 確保已有足夠的檢測數據
python3 main.py  

# 生成評估報告和基準數據集
python3 evaluation_system.py
```

### 第二步：導出標注樣本
```bash
# 導出CSV格式的標注樣本
python3 baseline_export.py
```

### 第三步：人工標注 (推薦)
1. 打開 `labeling_sample.csv` 
2. 填寫 `manual_label` 欄位：
   - `positive`: 真實的項目檢測
   - `negative`: 錯誤的檢測結果
3. 填寫 `label_notes` 添加標注原因
4. 填寫 `label_timestamp` 記錄標注時間

### 第四步：計算精準度召回率
```python
from evaluation_system import ProjectEvaluationMetrics
import pandas as pd

# 讀取標注數據
labeled_data = pd.read_csv('evaluation_data/labeling_sample.csv')
labeled_list = labeled_data.to_dict('records')

# 計算指標
evaluator = ProjectEvaluationMetrics()
metrics = evaluator.calculate_precision_recall(labeled_list)
print(f"精準度: {metrics['precision']:.3f}")
print(f"召回率: {metrics['recall']:.3f}")  
print(f"F1分數: {metrics['f1_score']:.3f}")
```

### 第五步：運行測試
```bash
# 驗證評估系統功能
python3 scripts/tests/test_evaluation.py
```

## 📈 當前評估結果

### 數據庫統計 (截至 2025-08-26)
- **RSS 源**: 611 個
- **文章總數**: 632 篇  
- **項目檢測**: 632 個
- **唯一項目名**: 354 個
- **檢測率**: 1.0 (平均每篇文章檢測1個項目)

### 信心度表現
- **高信心度**: 366 個 (57.9%) - 表現良好
- **中信心度**: 231 個 (36.6%) - 合理範圍
- **低信心度**: 35 個 (5.5%) - 控制良好

### 頂級關鍵字效率
1. **launch**: 140 次匹配，效率 1.0
2. **introducing**: 50 次匹配，效率 1.0
3. **airdrop**: 效率 1.0 (高質量關鍵字)
4. **ido**: 效率 1.0 (高質量關鍵字)
5. **ico**: 效率 1.0 (高質量關鍵字)

## 🔄 持續改進流程

### 1. 定期評估 (建議週期: 每週)
```bash
# 自動化評估腳本
python3 evaluation_system.py
python3 baseline_export.py
```

### 2. 比較不同策略
```bash
# 切換策略並評估
RSS_STRATEGY=conservative python3 main.py
python3 evaluation_system.py

RSS_STRATEGY=aggressive python3 main.py  
python3 evaluation_system.py

# 比較評估結果
```

### 3. 關鍵字優化
基於關鍵字有效性分析：
- 移除低效關鍵字 (效率 < 0.3)
- 加強高效關鍵字權重
- 添加新的高質量關鍵字

### 4. 閾值調優
基於精準度召回率平衡：
- 提高精準度：增加檢測閾值
- 提高召回率：降低檢測閾值
- 平衡F1分數：調整信心度權重

## 🎯 改進目標

### 短期目標 (1-2週)
- [ ] 完成 45 個樣本的人工標注
- [ ] 計算初始精準度召回率基線
- [ ] 識別主要假陽性和假陰性模式

### 中期目標 (1個月)
- [ ] 建立自動化A/B測試框架
- [ ] 實現策略效果對比分析
- [ ] 達到精準度 > 0.8，召回率 > 0.7

### 長期目標 (3個月)
- [ ] 建立大規模標注數據集 (500+ 樣本)
- [ ] 實現機器學習輔助標注
- [ ] 達到 F1 分數 > 0.85

## 📚 技術參考

### 評估方法論
- 基於混淆矩陣的經典分類指標
- 分層抽樣確保樣本代表性
- 時間窗口分析檢測穩定性

### 數據標注標準
- **True Positive**: 檢測到的確實是新項目發布/公告
- **False Positive**: 檢測錯誤，非項目相關內容
- **False Negative**: 漏檢的真實項目 (需要主動收集)

### 質量控制
- 多輪標注確保一致性
- 標注者間一致性檢查
- 困難樣本多人標注取平均