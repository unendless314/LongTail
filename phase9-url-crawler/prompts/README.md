# Prompts 目錄

## System Prompt 模板管理

### 可用模板

1. **`v1_basic.txt`** - 基本項目資訊提取（v1.0 預設）
   - 專門提取項目名稱、類別、狀態、功能等結構化資訊
   - 適用於 Phase 8 篩選出的 relevant 文章

2. **`v2_marketing.txt`** - 營銷內容提取
   - 專注於項目營銷資訊和宣傳內容的結構化
   - 適用於項目推廣類文章

### 使用方式

```python
# 讀取 prompt 模板
def load_prompt(prompt_name):
    with open(f"prompts/{prompt_name}.txt", "r", encoding="utf-8") as f:
        return f.read()

# 使用範例
system_prompt = load_prompt("v1_basic")
```

### 自定義建議

- 根據實際處理效果調整 prompt 內容
- 可以添加具體的範例來提高 LLM 理解
- 針對不同網站類型建立專門的 prompt 變體

### 版本管理

- 重要變更時可以保存為 `v1_basic_v2.txt` 等
- 在 git 中追蹤 prompt 的演進歷史
- 當前版本：v1_basic（預設）、v2_marketing