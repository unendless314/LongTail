# MVP PRD — 無名長尾加密雷達

## 目標與原則
- 早期發現並公開長尾加密專案活動，不依賴專案名稱。
- 以高可執行性、效率與低/可控成本為優先。

## 非目標（MVP 排除）
- 全鏈 ERC-20/NFT 掃描與 AMM Firehose。
- 廣域社交關鍵字/貼文火水。
- 大量加入社群；僅在 L2 後追蹤公告頻道。

## 核心策略（前門漏斗）
1. 監控 CT Logs + DNS，發現新 eTLD+1（無付費 API）。
2. 對每個網域自動探測 RSS/Atom（/、/blog、/changelog、/docs、/news、/updates）；若無 RSS，採用輕量變更偵測。
3. 解析貼文/版本釋出並抽取可驗證物件 object_id：onchain 地址/交易、ENS、IPFS/Arweave CID、網域/eTLD+1、commit SHA、semver、discord.gg/t.me。
4. 僅點查驗證（不做全網掃描）；採「升級式」管線：一切先進收件匣，達到佐證+連續性門檻再升級發布。

## 分級與推送
- L0（週報附錄）：無 object_id 或純宣傳。
- L1（每日摘要）：單一來源含 object_id。
- L2（當日發布）：±72h 內達成 2-of-4 佐證（A 鏈上、B 工程/Release+非空 CI、C 基礎設施/CT/DNS/CID、D 社交含 object_id 且回鏈）。
- L3（即時）：L2 + 連續性（7 天≥2 事件或連 3 週）或治理/金庫執行。
- 冷卻與去重：以 object_id 合併；object_id 冷卻 12h；每 eTLD+1 每日最多 1 次升級。
- 披露標籤：#SingleSource #EmptyRelease #CI-NoOps #UnsignedRelease #VersionMismatch #MirrorRepost #Unaudited #Short-Liquidity。

## 使用者與故事（摘要）
- 研究員：想在 24–72 小時內掌握可信訊號。
- 編輯：需要可驗證物件與來源鏈結以快速出刊。
- 訂閱者：希望低噪音的每日/即時摘要。

## 成功指標與營運
- KPI：噪音降低率、72h 佐證率、連續性升級數、每張卡片成本、更正率。
- 輪詢：CT/DNS 5–10m；RSS 5–15m；變更偵測 15–30m。儲存：Postgres JSONB；檢索：Meilisearch（選配）。

