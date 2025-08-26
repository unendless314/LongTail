# 營運手冊（MVP）

## 輪詢與節流
- 間隔：CT/DNS 5–10m；RSS 5–15m；Change-Watch 15–30m。
- 併發：依域名/來源分桶限流，對相同 eTLD+1 串行化。
- 重試：指數退避，最大 3 次；尊重 `Retry-After`、ETag/Last-Modified。

## 監控與告警
- 指標：抓取成功率、平均延遲、2-of-4 命中率、分類分佈、錯誤碼 Top N。
- 告警：處理延遲 > 30m、命中率驟降、連續 5xx、超額速率限制。

## 儲存與維運
- DB：Postgres(JSONB)。主索引 `object_id`, `eTLD_plus_one`, `event_time`。
- 清理：保留原始來源 30 天，卡片/驗證永久保留；週期 VACUUM/ANALYZE。

## 合規與安全
- 不使用付費 API；不提交任何私密金鑰或憑證。
- 僅針對公開資料點查；尊重 robots.txt 與速率限制。

