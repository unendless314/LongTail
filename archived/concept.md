# 段落一
基礎設施/網域：CT Logs + DNS
保留：名稱無關、可早期嗅到新域名、成本最低。

內容平台 RSS（Mirror/Paragraph/Substack）
延期：好用，但「沒有種子名單」起步卡一關。

GitHub Releases（全網）
延期：值得做，但不是第一支箭。


# 段落二
Project Brief (MVP PRD + System Design) — Name-Agnostic Long-Tail Crypto Radar

Goal: Write a complete PRD and a lean system design for an MVP that discovers and publicizes early, long-tail crypto project activity without knowing project names. Prioritize high executability, high efficiency, and low/controllable cost.

Core Strategy (must implement):
	•	Primary funnel (“front door”): Infrastructure/Domain signals → Content feeds
	1.	Monitor CT Logs + DNS changes to discover new eTLD+1 domains (no paid APIs).
	2.	For each domain, auto-discover RSS/Atom on /, /blog, /changelog, /docs, /news, /updates; if no RSS, use lightweight change-detection (polling).
	3.	Parse posts/releases and extract verifiable objects (“object_id”): onchain address/tx, ENS, IPFS/Arweave CID, domain/eTLD+1, commit SHA, semver, discord.gg/t.me invites.
	•	No global scanning. Onchain & social are point-lookups for corroboration only, triggered by object_id.
	•	Strict upgrade, not strict filter: Everything can enter the inbox, but only items that meet corroboration + continuity thresholds are promoted.

Classification & Promotion (hard requirement):
	•	L0 (weekly appendix): No verifiable object or pure promo.
	•	L1 (daily digest): Single source with object_id.
	•	L2 (same-day publish): 2-of-4 corroboration within ±72h across {A Onchain (verification/feature/LP), B Engineering (GitHub release + non-empty CI), C Infra (CT/DNS/front-end CID), D Social (posts containing object_id with link-back)}.
	•	L3 (immediate): L2 + continuity (≥2 events in 7 days or 3 consecutive weeks) or governance/treasury execution.
	•	Cooldown & dedup: Merge by object_id across sources; object_id cooldown 12h; per eTLD+1 allow 1 upgrade/day (others counted but not promoted).
	•	Disclosure labels (always on top): #SingleSource #EmptyRelease #CI-NoOps #UnsignedRelease #VersionMismatch #MirrorRepost #Unaudited #Short-Liquidity.

GitHub sanity checks (cheap & required):
	•	Tag diff==0 ⇒ label EmptyRelease.
	•	CI workflows that only echo ⇒ CI-NoOps.
	•	Prefer releases that include deploy address/tx or metadata linkage.

Non-goals (explicitly exclude in MVP):
	•	Full-chain ERC-20/NFT scanning, AMM PairCreated firehose.
	•	Broad social keyword search/firehose.
	•	Mass joining Telegram/Discord; only follow Announcements after L2.

Deliverables (format & depth):
	1.	PRD (Markdown): Problem, Goals/Non-Goals, Personas, User Stories, Success Metrics, Risks, Ops/Compliance.
	2.	System design: Architecture diagram + sequence for CT/DNS → RSS/change-watch → extract → dedup/cooldown → corroborate → classify → publish.
	3.	Data model: “Standard Card” JSON schema (fields: object_id, object_type, sources[], timestamp, summary, disclosure_tags[], verification, history[]).
	4.	Rules config (YAML): triggers (CT keywords, TLD boosts), regex extractors, cooldowns, 2-of-4 window (72h), L2/L3 thresholds, labels.
	5.	Ops playbook: polling intervals (CT/DNS 5–10m; RSS 5–15m; change-watch 15–30m), error handling, rate limits, storage (Postgres JSONB), minimal search (Meilisearch optional).
	6.	KPI dashboard spec: Noise-reduction, 72h corroboration rate, continuity upgrades, cost per valid card, correction rate.
	7.	Test plan: Red-team cases (mirror-reposts, empty releases, CI-NoOps, vendor-bloat, short-lived LP, stale posts).
	8.	48-hour build plan with tickets and acceptance criteria.