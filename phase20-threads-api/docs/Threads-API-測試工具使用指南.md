# Threads API 測試工具使用指南

## 📋 概述

本文檔記錄如何使用 Meta Graph API Explorer 測試 Threads API 的完整流程，基於實際成功經驗整理。

**測試結果**:
- ✅ 成功發布貼文到 Threads 平台
- ✅ 成功讀取用戶資料和貼文列表
- ✅ 成功獲取貼文統計數據 (insights)

**測試時間**: 2025-09-25
**使用工具**: Meta Graph API Explorer
**重要發現**: GET 和 POST 方法的參數處理方式完全不同

---

## 🔑 前置準備

### 必要條件
- ✅ 有效的 Threads API Access Token (60天長期版本)
- ✅ Meta Developer 帳號和 App 設定
- ✅ Threads 個人帳號

### Token 獲取
```bash
# 使用 Phase 20 工具獲取 Token
npm run auth
npm run test  # 驗證 Token 有效性
```

---

## 🛠️ Graph API Explorer 設定指南

### 訪問入口
**URL**: https://developers.facebook.com/tools/explorer/

### 基本介面設定
```
[POST ▼] [graph...threads.net ▼] [v1.0 ▼] [路徑輸入框]
```

### 關鍵設定項目
- **HTTP Method**: `POST` 或 `GET` (根據功能選擇)
- **Domain**: `graph.threads.net` (自動選擇 THREADS)
- **Version**: `v1.0`
- **Access Token**: 填入獲取的 60天 Token

### ⚠️ 重要發現：參數處理方式差異

**GET 請求**：參數必須寫在 URL 路徑中
**POST 請求**：參數可以填在 Params 區域

---

## 📝 發文流程詳解

### Threads API 採用兩步驟發文機制

#### 🔸 第一步: 建立貼文容器
**API 端點**: `me/threads`

**路徑設定**:
```
路徑輸入框填入: me/threads
```

**參數設定** (在 Params 區域):
```
media_type: TEXT
text: Hello from Graph API Explorer! 測試貼文 🚀
```

**⚠️ 常見錯誤**:
- ❌ 路徑寫成 `me?fields=id,name`
- ❌ 參數中包含 `domain: THREADS`
- ❌ 字串值加了多餘引號

**✅ 成功回應**:
```json
{
  "id": "17917802703188111"  // 容器 ID
}
```

#### 🔸 第二步: 發布貼文內容
**API 端點**: `me/threads_publish`

**路徑設定**:
```
路徑輸入框填入: me/threads_publish
```

**參數設定** (在 Params 區域):
```
creation_id: 17917802703188111  // 使用第一步返回的 ID
```

**✅ 成功回應**:
```json
{
  "id": "18078681817830604"  // 已發布貼文的 Thread ID
}
```

---

## 🚨 常見問題與解決方案

### 問題 1: "Object with ID 'me' does not exist"
**原因**: API 路徑錯誤
**解決**: 確保路徑輸入框為 `me/threads` 而非 `me`

### 問題 2: 參數格式錯誤
**原因**: 在參數區域添加了不必要的引號或系統參數
**解決**:
- 移除 `domain` 參數
- 直接輸入參數值，不加引號
- 必須包含 `media_type` 參數

### 問題 3: Token 權限不足
**解決**: 確認 Token 包含 `threads_content_publish` 權限

---

## 🎯 最佳實踐總結

### ✅ 正確操作順序
1. 設定正確的 API 路徑
2. 填入最少必要參數
3. 驗證第一步成功後再進行第二步
4. 在 Threads App 中確認貼文發布

### ✅ 參數最佳實踐
```javascript
// 第一步 - 建立容器
{
  "media_type": "TEXT",           // 必需，大寫
  "text": "你的貼文內容"           // 必需，不能空字串
}

// 第二步 - 發布內容
{
  "creation_id": "容器ID"         // 必需，來自第一步回應
}
```

### 🔍 除錯技巧
- 檢查 curl 命令確認 URL 路徑正確
- 確認 JSON 格式沒有多餘引號
- 使用 Token 驗證工具確認權限
- 逐步測試，先成功第一步再進行第二步

---

## 📊 實測數據記錄

### 測試案例
- **測試內容**: "Hello from Graph API Explorer! 測試貼文 🚀"
- **容器 ID**: `17917802703188111`
- **發布 ID**: `18078681817830604`
- **結果**: ✅ 成功發布到 Threads 平台

### 操作時間
- 第一步響應時間: < 2秒
- 第二步響應時間: < 2秒
- 總完成時間: < 1分鐘

---

## 📊 GET 請求功能測試 (新發現)

### 🔍 **重要原則**
**GET 請求的參數必須寫在 URL 路徑中，不能使用 Params 區域！**

### ✅ **已測試成功的 GET 端點**

#### **1. 讀取用戶基本資料**
```
方法: GET
路徑: me
參數: 不接受參數
回應: {"id": "25319634397737110"}
```

#### **2. 讀取用戶貼文列表**
```
方法: GET
路徑: me/threads
參數: 不接受參數
回應: {
  "data": [{"id": "18078681817830604"}, ...],
  "paging": {...}
}
```

#### **3. 讀取單個貼文資訊**
```
方法: GET
路徑: 18078681817830604  (貼文ID)
參數: 不接受參數
回應: {"id": "18078681817830604"}
```

#### **4. 讀取貼文統計數據** ⭐
```
方法: GET
路徑: 18078681817830604/insights?metric=views
參數: metric=views (寫在URL中)
回應: {
  "data": [{
    "name": "views",
    "period": "lifetime",
    "values": [{"value": 0}],
    "title": "觀看次數",
    "description": "你貼文被瀏覽的次數..."
  }]
}
```

#### **5. 關鍵字搜尋功能** ⭐
```
方法: GET
路徑: keyword_search?q=測試
參數: q=測試 (寫在URL中)
回應: {
  "data": [
    {"id": "17842298928589057"},
    {"id": "18327169033231791"},
    // ... 共7筆結果
  ]
}
```

#### **6. 回覆列表讀取** ⭐
```
方法: GET
路徑: me/replies
參數: 不接受參數
回應: {
  "data": [
    {"id": "17841465643322034"}
    // ... 共25筆回覆
  ],
  "paging": {"cursors": {...}}
}
```

#### **7. 提及列表讀取** ⭐
```
方法: GET
路徑: me/mentions
參數: 不接受參數
回應: {
  "data": []  // 目前無提及記錄
}
```

#### **8. 貼文刪除功能** ⭐
```
方法: DELETE
路徑: 18078681817830604
參數: 不接受參數
回應: {
  "success": true,
  "deleted_id": "18078681817830604"
}
```

#### **9. 發文限制查詢** ⭐
```
方法: GET
路徑: me/threads_publishing_limit
參數: 不接受參數
回應: {
  "data": [
    {
      "quota_usage": 1
    }
  ]
}
```

#### **10. 多指標統計查詢** ⭐⭐⭐
```
方法: GET
路徑: 17966014211950249/insights?metric=views,likes,replies,reposts
參數: metric=views,likes,replies,reposts (寫在URL中)
回應: {
  "data": [
    {
      "name": "views",
      "period": "lifetime",
      "values": [{"value": 3904}],
      "title": "觀看次數",
      "description": "你貼文被瀏覽的次數。此衡量指標仍在調整中",
      "id": "17966014211950249/insights/threads_views/lifetime"
    },
    {
      "name": "likes",
      "period": "lifetime",
      "values": [{"value": 48}],
      "title": "按讚次數",
      "description": "貼文收到的按讚數。"
    },
    {
      "name": "replies",
      "period": "lifetime",
      "values": [{"value": 4}],
      "title": "回覆",
      "description": "你貼文收到的回覆次數。"
    },
    {
      "name": "reposts",
      "period": "lifetime",
      "values": [{"value": 2}],
      "title": "轉發次數",
      "description": "你貼文被轉發的次數。"
    }
  ]
}
```

### 🔧 **GET 請求參數語法**

#### **單一參數**：
```
路徑: endpoint?parameter=value
例子: 18078681817830604/insights?metric=views
```

#### **多個參數** (推測)：
```
路徑: endpoint?param1=value1&param2=value2
例子: 18078681817830604/insights?metric=views,likes,replies
```

### 🎯 **權限限制發現** ❌

#### **個人檔案查詢** - 需要 App Review
```
路徑: profile_lookup?username=unendless314
錯誤回應: {
  "error": {
    "message": "Application does not have permission for this action",
    "type": "OAuthException",
    "code": 10,
    "error_subcode": 4279067,
    "error_user_title": "應用程式沒有足夠的存取權限層級",
    "error_user_msg": "無法透過目前的應用程式資料存取權限層級存取要求的資料。可能需要進行應用程式審查。"
  }
}
```

### 🎯 **剩餘待測功能**

#### **發文限制查詢**：
```
路徑: me/threads_publishing_limit
```

#### **回覆管理功能**：
```
路徑: [reply_id]/hide (POST)
路徑: [reply_id]/unhide (POST)
```

### ⚠️ **GET 請求重要注意事項**

1. **參數位置**：參數必須寫在 URL 路徑中，格式為 `?param=value`
2. **Params 區域無效**：Graph API Explorer 的 Params 區域對 GET 請求無效
3. **簡化回應**：大部分 GET 端點返回最基本的資訊
4. **統計例外**：insights 端點可以返回豐富的統計資料

---

## 🚀 進階應用

### 圖片貼文參數
```javascript
{
  "media_type": "IMAGE",
  "text": "圖片說明文字",
  "image_url": "https://example.com/image.jpg",
  "alt_text": "圖片描述"
}
```

### 其他媒體類型
- `VIDEO`: 影片貼文
- `CAROUSEL`: 多媒體輪播

---

## 🔧 工具整合

### 與 Phase 20 工具的配合
1. 使用 `npm run auth` 獲取 Token
2. 用 Graph API Explorer 測試 API 呼叫
3. 將成功的參數應用到 Phase 21 自動化工具

### 代碼轉換
Graph API Explorer 的成功設定可以直接轉換為 axios 呼叫：

```javascript
// 基於測試成功的配置
const createThreadResponse = await axios.post(
  'https://graph.threads.net/v1.0/me/threads',
  {
    media_type: 'TEXT',
    text: 'Hello from Graph API Explorer! 測試貼文 🚀'
  },
  {
    params: { access_token: token }
  }
);

const publishResponse = await axios.post(
  'https://graph.threads.net/v1.0/me/threads_publish',
  {
    creation_id: createThreadResponse.data.id
  },
  {
    params: { access_token: token }
  }
);
```

---

## 📝 後續開發指引

### Phase 21 開發重點
- 自動化這個兩步驟流程
- 支援批次發文
- 加入排程功能
- CSV/JSON 檔案整合

### 技術債務提醒
- Graph API Explorer 僅適合測試，正式功能需要程式化實作
- Token 會過期，需要建立刷新機制
- 需要加入錯誤處理和重試邏輯

---

## 📈 測試進度追蹤

### ✅ **已測試完成**
- [x] 基本發文功能 (POST) - `threads_content_publish`
- [x] 用戶資料讀取 (GET) - `threads_basic`
- [x] 貼文列表讀取 (GET) - `threads_basic`
- [x] 貼文統計數據 (GET) - `threads_manage_insights`
- [x] 關鍵字搜尋功能 (GET) - `threads_keyword_search`
- [x] 回覆列表讀取 (GET) - `threads_read_replies`
- [x] 提及列表讀取 (GET) - `threads_manage_mentions`
- [x] 貼文刪除功能 (DELETE) - `threads_delete`
- [x] 發文限制查詢 (GET) - `threads_basic`
- [x] 多指標統計查詢 (GET) - `threads_manage_insights`
- [x] Graph API Explorer 參數處理機制

### 🔄 **待測試項目**
**所有功能測試完成！** ✅

### ❌ **需要 App Review 或不可用的功能**
- [x] 個人檔案查詢功能 - 回應權限不足，需要應用程式審查
- [x] 回覆管理功能 (`threads_manage_replies`) - 隱藏/顯示回覆不可用

### 🎯 **重要發現摘要**
1. **POST 請求**: 參數可用 Params 區域，適合發文、發布等操作
2. **GET 請求**: 參數必須寫在 URL 中，適合讀取、查詢等操作
3. **DELETE 請求**: 無需參數，直接刪除指定資源
4. **API 設計**: Threads API 採用簡化設計，多數端點返回基本資訊
5. **統計功能**: insights 端點是例外，返回豐富的統計資料
6. **權限驗證**: 8/9 權限測試成功，1個需要 App Review
7. **關鍵字搜尋**: 功能正常，能找到相關貼文
8. **貼文管理**: 發布、讀取、刪除功能完整

### 💡 **對未來 AI 的建議**
1. **先理解 Graph API Explorer 的操作方式** - GET/POST 參數處理不同
2. **從簡單端點開始測試** - 先測 `me`、`me/threads` 等基礎功能
3. **統計功能很有用** - `insights` 端點可獲得詳細數據
4. **參數語法很重要** - GET 用 `?param=value`，POST 用 Params 區域
5. **保持測試記錄** - Meta 需要看到完整的功能測試證據

---

**文檔建立**: 2025-09-25
**最後更新**: 2025-09-25 (新增 GET 請求測試方法和發現)
**基於**: 實際成功測試經驗和問題解決過程
**維護者**: Phase 20 開發團隊
**測試狀態**: 進行中 - 基礎功能已驗證，進階功能測試中
**下次更新**: 完成所有權限功能測試後