# OpenAI Web Search Tool 技術參考文檔

## 概述

OpenAI Web Search Tool 是 2025 年推出的網頁搜尋功能，可通過 **Responses API**（推薦）或 Chat Completions API 使用。本文檔重點介紹官方建議的 **Responses API** 使用方式。

### Responses API 特性
- **統一介面**: 處理聊天、工具調用、多模態（文字、圖片、音訊）
- **簡化參數**: 使用 `input` 參數代替複雜的 `messages` 結構
- **自動編排**: 自動決定何時使用網頁搜尋工具
- **未來導向**: OpenAI 官方建議新專案使用此 API

### 支援模型
- **GPT-5** 和 **GPT-5-mini**（推薦用於成本控制）
- GPT-5 系列
- OpenAI o-series 推理模型

## Python 實作範例

### 基本設定
```python
from openai import OpenAI

# 初始化客戶端
client = OpenAI(api_key="your-api-key")
```

### 簡單網頁搜尋（字串格式）
```python
# 最簡單的用法 - 直接字串
response = client.responses.create(
    model="gpt-5-mini",
    input="請搜尋 2025 年最新的比特幣價格走勢",
    tools=[{"type": "web_search"}]
)

print(response.output_text)
```

### 帶 System Prompt 的網頁搜尋（陣列格式）
```python
# 進階用法 - 包含 system prompt
response = client.responses.create(
    model="gpt-5-mini",
    tools=[{"type": "web_search"}],
    input=[
        {
            "role": "system",
            "content": "你是專業的加密貨幣分析師，專注於技術分析和市場趨勢。"
        },
        {
            "role": "user",
            "content": "請搜尋並分析 2025 年最新的比特幣價格走勢"
        }
    ]
)

print(response.output_text)
```

## 工具配置

### 基本配置
```python
# 推薦配置
tools = [{"type": "web_search"}]

# 基本 API 調用模板
response = client.responses.create(
    model="gpt-5-mini",
    tools=[{"type": "web_search"}],
    input=user_input  # 可以是字串或訊息陣列
)
```

## Input 格式說明

### 字串格式 vs 陣列格式
```python
# 字串格式 - 無 system prompt
input="幫我搜尋比特幣相關新聞"

# 陣列格式 - 有 system prompt
input=[
    {"role": "system", "content": "你是專業分析師..."},
    {"role": "user", "content": "幫我搜尋比特幣相關新聞"}
]
```

**重點差異**：
- **字串格式**: 最簡單，模型使用預設行為
- **陣列格式**: 可設定 system prompt 或維持多輪對話

## 錯誤處理

### 基本重試機制
```python
import time
from openai import APIError

def safe_web_search(query, max_retries=3):
    for attempt in range(max_retries):
        try:
            response = client.responses.create(
                model="gpt-5-mini",
                tools=[{"type": "web_search"}],
                input=query
            )
            return response.output_text

        except APIError as e:
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # 指數退避
                print(f"重試 {attempt + 1}/{max_retries}，等待 {wait_time} 秒...")
                time.sleep(wait_time)
            else:
                raise e
```

## 費用和限制

### 定價模式
- **內建工具費用**: 查看 https://platform.openai.com/docs/pricing#built-in-tools
- **按使用計費**: 每次搜尋操作單獨計費
- **模型使用費**: 額外的 GPT 模型使用費用

### 使用限制
- **搜尋頻率**: 可能有 API 頻率限制
- **內容限制**: 遵循 OpenAI 使用政策
- **地理限制**: 某些地區可能有限制

## 資源連結

- **官方文檔**: https://platform.openai.com/docs/guides/tools-web-search
- **API 參考**: https://platform.openai.com/docs/api-reference/responses
- **實作範例**: https://cookbook.openai.com/examples/responses_api/responses_example
- **費用資訊**: https://platform.openai.com/docs/pricing#built-in-tools