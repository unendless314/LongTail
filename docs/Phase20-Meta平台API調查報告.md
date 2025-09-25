# Phase 20 - Meta 平台 API 調查報告

## 專案概述
基於 Phase 19 Twitter API 成功經驗，計劃擴展至 Meta 生態系統的三大平台：Facebook、Instagram、Threads

## 平台 API 分析

### 1. Threads API 📱
**發布時間**: 2024年6月正式發布，2025年大幅強化
**成熟度**: ⭐⭐⭐⭐ (新平台，API 功能快速發展)
**推薦優先級**: 🥇 **最高** - 新平台機會大，API 功能完整

#### 核心功能
- ✅ 發布文字/圖片貼文
- ✅ 回覆其他用戶貼文
- ✅ 即時 Webhook 通知
- ✅ 話題標籤 (Topic Tags)
- ✅ 關鍵字搜尋公開貼文
- ✅ URL 點擊追蹤 (2025年7月新增)
- ✅ 媒體類型搜尋 (2025年9月新增)

#### 技術規格
- **認證方式**: OAuth 2.0 + Access Token (短期1小時/長期60天)
- **發文限制**: 24小時內最多 250 篇貼文
- **內容格式**: 文字(500字符)、圖片(JPEG/PNG 8MB)、影片(MOV/MP4 1GB 5分鐘)
- **API 端點**: `https://graph.threads.net/v1.0`
- **發文流程**: 兩階段 (創建容器 → 發布內容)

#### 開發優勢
- 🔥 **市場新機會**: 競爭對手少，早期進入優勢
- 🚀 **API 功能豐富**: 搜尋、通知、分析功能完整
- 📈 **成長潛力大**: Meta 大力推廣中

---

### 2. Instagram Graph API 📸
**發布時間**: 成熟平台，2025年持續更新
**成熟度**: ⭐⭐⭐⭐⭐ (非常成熟，文檔完整)
**推薦優先級**: 🥈 **次高** - 用戶基數大，商業價值高

#### 核心功能
- ✅ 發布照片貼文 (僅支援 JPEG)
- ✅ 發布 Instagram Reels 短影片
- ✅ 發布 Stories (2023年起支援)
- ✅ 排程發文功能
- ✅ 貼文分析數據

#### 技術限制
- ⚠️ **帳號限制**: 僅支援商業帳號 (Business Account)
- ⚠️ **發文限制**: 24小時內最多25篇貼文
- ⚠️ **格式限制**: 只支援 JPEG，不支援 PNG、GIF
- ❌ **不支援功能**: 多圖輪播、濾鏡、購物標籤、品牌合作標籤

#### 技術規格
- **認證方式**: Facebook App + Instagram Business Account
- **API 版本**: Graph API v23.0 (2025年最新)
- **主要端點**:
  - `POST /{ig-user-id}/media` (建立容器)
  - `POST /{ig-user-id}/media_publish` (發布內容)

#### 開發考量
- 💰 **商業價值高**: Instagram 商業用戶多，導流效果好
- 📊 **數據豐富**: 提供詳細的貼文分析數據
- 🎯 **目標明確**: 適合品牌推廣和產品展示

---

### 3. Facebook Pages API 📘
**發布時間**: 最成熟平台，持續維護
**成熟度**: ⭐⭐⭐⭐⭐ (最成熟，但使用者年齡層較高)
**推薦優先級**: 🥉 **第三** - 平台成熟但年輕用戶流失

#### 核心功能
- ✅ 發布文字、圖片、連結貼文
- ✅ 留言管理和回覆
- ✅ 粉絲頁數據分析
- ✅ 排程發文
- ✅ 貼文推廣和廣告整合

#### 技術規格
- **認證方式**: Facebook App + Page Access Token
- **API 版本**: Graph API v23.0
- **主要端點**: `POST /{page-id}/feed`
- **權限需求**: `pages_manage_posts`

#### 開發考量
- 📉 **用戶流失**: 年輕用戶轉向其他平台
- 🏢 **B2B 價值**: 企業用戶仍活躍，適合商業內容
- 🔧 **技術成熟**: API 穩定，文檔完整，實作風險低

---

## 實作策略建議

### 階段一：Threads API 優先 (Phase 20A)
**推薦理由**:
1. 🆕 **新平台機會**: 競爭少，早期優勢
2. 🚀 **功能完整**: API 功能豐富，適合實驗
3. 📈 **成長潛力**: Meta 重點推廣平台

### 階段二：Instagram API (Phase 20B)
**推薦理由**:
1. 💰 **商業價值**: 高用戶活躍度，商業價值大
2. 🎯 **視覺內容**: 適合加密項目的圖表、資訊圖表
3. 📊 **數據完整**: 豐富的分析功能

### 階段三：Facebook Pages API (Phase 20C)
**推薦理由**:
1. 🏢 **企業導向**: 適合正式商業內容發布
2. 🔧 **技術穩定**: 成熟 API，實作風險最低
3. 🔗 **整合便利**: 與 Instagram 共用部分基礎架構

---

## 技術架構設計

### 共用組件
```
phase20-meta-platforms/
├── shared/
│   ├── auth_manager.py      # OAuth 認證管理
│   ├── rate_limiter.py      # API 請求限制管理
│   ├── content_formatter.py # 內容格式化
│   └── analytics_collector.py # 數據收集
├── threads/                 # Phase 20A
├── instagram/              # Phase 20B
├── facebook/               # Phase 20C
└── integration/            # 跨平台整合
```

### 開發順序
1. **Phase 20A - Threads**: 實驗新功能，建立基礎架構
2. **Phase 20B - Instagram**: 基於 20A 架構，專注視覺內容
3. **Phase 20C - Facebook**: 完善企業級功能，整合三平台

---

## 風險評估

### 高風險項目
- 🔐 **認證複雜度**: Meta API 認證流程較複雜
- 📝 **政策變更**: Meta 政策變更頻繁，需持續關注
- 💰 **成本考量**: 商業帳號可能有額外費用

### 低風險項目
- 📚 **技術文檔**: Meta 文檔相對完整
- 🛠️ **工具支援**: Graph API Explorer 等開發工具豐富
- 🏗️ **架構基礎**: 可沿用 Phase 19 Twitter 架構經驗

---

## Threads API 詳細技術資料

### 認證流程 (OAuth 2.0)
1. **建立 Meta Developer App** - 獲取 Client ID/Secret
2. **授權 URL**: `https://threads.net/oauth/authorize`
3. **所需權限**:
   - `threads_basic` - 基礎功能 (必需)
   - `threads_content_publish` - 發布內容
   - `threads_manage_replies` - 管理回覆
   - `threads_read_replies` - 讀取回覆
   - `threads_manage_insights` - 數據分析

### 發文 API 端點
```bash
# Step 1: 創建貼文容器
POST https://graph.threads.net/v1.0/{user_id}/threads
Content: media_type, text/image_url, access_token

# Step 2: 發布內容
POST https://graph.threads.net/v1.0/{user_id}/threads_publish
Content: creation_id, access_token
```

### Token 管理
- **短期 Token**: 1小時有效，適合測試
- **長期 Token**: 60天有效，可刷新
- **刷新端點**: `GET /refresh_access_token`

### 內容類型支援
- **TEXT**: 純文字貼文 (最多500字符)
- **IMAGE**: 圖片貼文 (JPEG/PNG，8MB，320-1440px寬度)
- **VIDEO**: 影片貼文 (MOV/MP4，1GB，最長5分鐘)
- **CAROUSEL**: 輪播貼文 (2-20項目組合)

---

## 下一步行動計劃

1. ✅ **完成調查** - 本文檔 + 詳細技術資料
2. ✅ **選擇平台** - 確定從 Threads 開始 (Phase 20)
3. 🚧 **建立 Phase 20** - Threads API 實作中
4. 🔄 **MVP 測試** - 基礎發文功能
5. 📈 **迭代優化** - 基於測試結果改進

---

## 參考資源

### GitHub 開源專案參考
**專案**: [socialmediascheduler](https://github.com/Masterjx9/socialmediascheduler)
**類型**: 多平台社交媒體排程工具 (參考用，不可直接使用)

#### 架構特色
- **雙平台設計**: React Native (行動版) + Python (桌面版)
- **資料庫**: SQLite 儲存用戶資訊、排程貼文、API 憑證
- **多平台支援**: Meta/Facebook, Instagram, Twitter, YouTube, TikTok, LinkedIn

#### 技術實作亮點
- ✅ **模組化設計** - 各平台 API 獨立模組
- ✅ **憑證安全** - 安全儲存各平台 API 憑證
- ✅ **排程引擎** - 統一排程機制，平台無關
- ✅ **Webhook 處理** - 使用 Ngrok 建立公開 URL (Instagram API)
- ✅ **設定檔管理** - .env 和 config.yaml 範例

#### 可借鑑模式
1. **認證架構** - 各平台憑證統一管理
2. **排程設計** - 平台無關的時間排程邏輯
3. **配置分離** - 環境變數和配置檔分離
4. **模組架構** - 獨立的平台 API 包裝器

#### 與 Phase 20 差異
- **專注度不同**: 該專案多平台，我們專攻 Threads
- **技術棧不同**: 該專案 Python 桌面版，我們 Python API 服務
- **目標不同**: 該專案通用排程，我們針對加密內容自動化

#### 參考價值
🔍 **架構參考** - 多平台 API 管理模式
⚙️ **配置參考** - 環境設定和憑證管理
🗄️ **資料設計** - SQLite 排程資料結構
🔐 **安全考量** - API 憑證安全儲存方式

### Python Threads API 函式庫
**專案**: [ThreadsPipe-py](https://github.com/paulosabayomi/ThreadsPipe-py)
**PyPI**: threadspipepy (v0.4.5)
**作者**: Abayomi Amusa
**類型**: 官方 Meta Threads API Python 包裝器

#### 核心特色
- ✅ **官方 API** - 使用官方 Meta Threads API (非逆向工程)
- ✅ **CLI 工具** - 內建命令列工具獲取和刷新 Token
- ✅ **簡化介面** - `api.pipe()` 方法簡化發文流程
- ✅ **多媒體支援** - 支援文字、圖片、影片發文
- ✅ **配額管理** - 內建 API 使用量查詢功能

#### 安裝與使用
```bash
pip install threadspipepy[cli]
```

#### 程式碼模式
```python
from threadspipepy import ThreadsPipe
import os

# 初始化 (需要 Facebook Developer App)
api = ThreadsPipe(
    access_token=os.getenv("THREADS_ACCESS_TOKEN"),
    user_id=os.getenv("THREADS_USER_ID")
)

# 發文 (支援多媒體)
api.pipe(
    text="Hello Threads!",
    media=["image1.jpg", "image2.jpg"],  # 最多20張圖片
    hashtags=["crypto", "blockchain"]
)
```

#### 技術優勢
- 🔐 **Token 管理** - 自動處理短期/長期 Token 轉換
- 📁 **檔案處理** - 支援本地檔案和 URL 上傳
- ⚡ **簡化 API** - 封裝複雜的兩階段發文流程
- 🛡️ **官方支援** - 基於官方 API，穩定性高

#### 限制考量
- 📋 **文檔有限** - 作為較新的函式庫，文檔不夠完整
- 🔧 **客製化** - 可能無法滿足高度客製化需求
- 📦 **依賴性** - 需要額外了解其內部實作細節

#### 對 Phase 20 價值
🚀 **快速原型** - 可用於 MVP 快速驗證
📚 **學習參考** - 了解官方 API 最佳實作方式
🔧 **備選方案** - 如果自建 API 客戶端遇困，可考慮整合
⚠️ **謹慎評估** - 需評估是否符合專案長期需求

---

## 總結

Meta 三平台各有特色，建議採用**分階段實作策略**:
- **Threads 優先** - 把握新平台機會
- **Instagram 跟進** - 商業價值最大化
- **Facebook 整合** - 完善企業功能

基於 Phase 19 的成功經驗，Phase 20 有良好的實作基礎，預期能夠快速建立可用的多平台發布系統。