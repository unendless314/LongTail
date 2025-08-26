# Signals Catalog (MVP)

本清單列出可監控的「訊號來源」與低成本/高可行方案。遵循原則：先 Infra/Content，再在抽到 object_id 後做點查（Onchain/Social）；不做廣域關鍵字掃描。

## 監控項目（What to monitor）
- Infra — CT Logs: 新增/更新憑證的 eTLD+1、SAN 變化、首次出現時間。
- Infra — DNS: 新增/變更 A/AAAA/CNAME/TXT、NS 變更、TTL 突變。
- Infra — 前端資產: `ETag`/`Last-Modified`/IPFS CID 變動（首頁、/blog、/changelog）。
- Content — RSS/Atom: /、/blog、/changelog、/docs、/news、/updates 的新文章。
- Engineering — GitHub: Releases/Tags、差異大小（EmptyRelease 檢查）、Workflow 內容（CI-NoOps）。
- Engineering — Commits: 首次 tag、連續提交節奏、關鍵檔變動（contracts/, deploy/）。
- Onchain（點查）: 當文本含地址/交易/ENS/CID 時，驗證部署 tx、合約是否 verified、事件時間。
- Social（點查）: Mirror/Paragraph/Substack 文章含 object_id 並回鏈的貼文。

## 低成本 / 高可行性
- CT Logs: 公開端點、批次拉取；以 eTLD+1 聚合。成本：低。
- DNS: DoH（例如 Cloudflare/Google）或系統 `dig`；快取結果。成本：低。
- RSS/Atom: HEAD/GET + `ETag`/`Last-Modified`；退避重試。成本：低。
- HTTP 變更偵測: 只取關鍵路徑 HEAD；必要時 GET 差分。成本：低。
- GitHub Releases/Tags: API 或 HTML 輕抓；Tag 差異=0 → EmptyRelease。成本：低-中。
- GitHub CI 粗檢: 下載 workflow yaml，檢查是否僅 echo。成本：中。

## 中成本（建議點查）
- Onchain：公共 RPC 端點點查單筆地址/交易（回傳時間/狀態/是否合約）。成本：中。
- ENS：查註冊/反向解析/文本紀錄（若與文本相符）。成本：中。

## 高成本/延後
- 廣域社交：Twitter/X、Telegram、Discord 全量掃描。成本：高（登入/反爬/法規）。
- 大規模全文爬行：超出 MVP 範圍。

## 例示命令（本地驗證）
- DNS: `dig +short TXT example.xyz`、`dig +short A example.xyz`
- HTTP 標頭: `curl -I https://example.xyz/`
- RSS 檢查: `curl -s https://example.xyz/blog/feed.xml | head`
- GitHub Releases: `curl -s https://api.github.com/repos/owner/repo/releases | jq '.[0].tag_name'`

## 分級映射（對齊 PRD）
- C（Infra）: CT/DNS/前端 CID/HTTP 標頭變更。
- B（Engineering）: GitHub Release + 非 CI-NoOps。
- A（Onchain）: 部署/互動交易、合約 verified。
- D（Social）: 含 object_id 且回鏈的貼文。

