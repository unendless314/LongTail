# FAQ

## 這算爬蟲系統嗎？

- 廣義上：是。屬於網路資料蒐集的一種。
- 更精確地說：這是「事件驅動的 OSINT 監測／ETL 管線（Signal Radar）」；以 CT Logs、DNS、RSS/Atom、GitHub 等結構化訊號為主，必要時才對具體 object_id 進行點查（鏈上、社交）。

### 與典型關鍵字爬蟲的差異
- 範圍：不做全網關鍵字搜尋或深度爬行；監控少量可信來源並以規則驅動。
- 目標：非建立全文索引，而是輸出含可驗證物件的「標準卡片」，並依 2-of-4 佐證與連續性判級（L0–L3）。
- 流程：discover → fetch → extract object_id → dedup/cooldown → corroborate（2-of-4）→ classify → publish。
- 成本與合規：輪詢 + 節流，尊重 robots.txt 與速率限制；不使用付費 API。

### 我們怎麼稱呼它
- 建議稱作「信號雷達／監測與佐證管線／OSINT ingestion pipeline」，避免與「關鍵字爬蟲」混淆。

### 它不是什麼
- 不是全鏈掃描、不是廣域社交火水、不是關鍵字搜尋型爬蟲；也不做大量加入社群的行為。

