# Domain Triage — 如何縮小監控集合

我們不追全部新域名，而是分階段打分並限額處理。

## 原則
- 低成本先篩：只做 CT/DNS/HTTP HEAD/RSS 探測這類便宜操作。
- 加權排序：TLD 僅加分不過濾；CT 關鍵字、DNS 可用性、RSS 存在是主要加分。
- 限額與等待：每日只深入處理前 N 個（預設 300）。其餘進 backlog，待出現新訊號再重排。

## 打分項（對應 rules/base.yml: triage.score_weights）
- tld_boost（0.1）：.io/.xyz/.app 等弱加分。
- ct_keyword_hit（0.3）：在憑證主體或 SAN 命中如 dao/swap/dex/stake/bridge。
- dns_has_A_or_AAAA（0.2）：能解析到 IP 才有後續價值。
- http_head_ok（0.2）：`/` 存在且回 200/304。
- feed_found（0.3）：在 `/`, `/blog`, `/changelog`, `/docs` 找到 RSS/Atom。

## 門檻與配額
- 深入處理門檻：分數 ≥ 0.6 才進一步抓取/解析。
- 每日配額：front_door_budget_per_day = 300。
- Backlog：未達門檻者保留 7 天，若新訊號到來（例如 DNS 變更、RSS 出現）則重新計分。

## 便宜的快速檢查（最多 4 次 HEAD）
- 檢查 `https://<domain>/`、`/blog`、`/changelog`、`/docs` 是否存在與 ETag/Last-Modified。
- 僅當 `feed_found` 或分數達門檻，才進一步 GET/解析。

## 範例流程
1) 從 CT Logs 抽樣今日新 eTLD+1 → 去重。
2) DNS A/AAAA 查詢；失敗者暫緩（可能尚未指向）。
3) HEAD 探測與 RSS 發現；計分。
4) 依分數排序，取前 300 進一步抓取/解析並抽取 object_id。
5) 抽到 object_id 後才觸發鏈上/社交點查與 2-of-4 佐證。

## 調整鈕（Questions Log 對齊）
- 可調：配額、門檻、權重、backlog 保留天數、併發數。

