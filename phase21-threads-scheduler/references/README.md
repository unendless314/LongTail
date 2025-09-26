# References - Meta Threads API 官方範例代碼

## 📚 資料夾說明

此 `references/` 資料夾包含 **Meta 官方提供的 Threads API 範例代碼**，僅供開發參考使用。

## ⚠️ 重要提醒

- **僅供參考**: 此代碼不是 Phase 21 系統的一部分
- **不會執行**: Phase 21 系統不會調用此目錄下的任何代碼
- **開發輔助**: 開發人員可參考官方實作方式和 API 使用模式
- **版本來源**: 複製自 Phase 20 專案的官方範例代碼

## 📋 主要內容

### 核心檔案
- `src/index.js` - Meta 官方完整範例應用
- `package.json` - 依賴套件和腳本設定
- `views/` - Web 介面模板 (Pug)
- `public/` - 前端資源和 JavaScript

### API 整合範例
- OAuth 認證流程
- Threads 貼文發布
- 圖片和影片上傳
- 用戶洞察和分析
- 回覆管理和隱藏

### 配置檔案
- `.env.template` - 環境變數範本
- `.prettierrc.json` - 代碼格式化設定

## 🎯 開發參考用途

### 1. API 呼叫方式
參考官方如何構建 Threads API 請求：
```javascript
// 參考 src/index.js 中的實作
const response = await axios.post(url, data, config);
```

### 2. 錯誤處理
學習官方的錯誤處理模式：
```javascript
// 參考官方如何處理 API 錯誤
catch (error) {
  console.log(error.response?.data);
}
```

### 3. OAuth 流程
了解完整的 OAuth 認證實作

## 🚧 注意事項

### 不要直接使用
- ❌ 不要直接執行 `npm start`
- ❌ 不要在此目錄安裝依賴
- ❌ 不要修改此目錄下的檔案

### 正確使用方式
- ✅ 參考 API 呼叫模式
- ✅ 學習錯誤處理方式
- ✅ 了解資料結構和格式
- ✅ 參考配置和環境變數設定

## 🔗 相關資源

- [Meta Threads API 官方文檔](https://developers.facebook.com/docs/threads)
- [Phase 20 專案](../phase20-threads-api/) - Token 認證系統
- [Phase 21 實作](../src/) - 我們的自動排程系統

---

**最後更新**: 2024-01-01  
**來源**: Phase 20 - Meta Threads API 官方範例  
**狀態**: 靜態參考資料，不會更新
