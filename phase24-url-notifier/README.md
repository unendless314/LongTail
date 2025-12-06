# Phase 24 - URL Notifier

Lightweight bot that reads new rows from `../phase16-url-collection/db/rss.db` and forwards them to Telegram and/or Discord.

## Goals
- Poll SQLite for URLs collected after the last sent marker (id or collected_at).
- Deduplicate using DB ids; do not modify existing schema.
- Push messages to Telegram (bot token + chat id) and Discord (webhook) with a concise template.

## Proposed CLI (WIP)
- `python main.py --db ../phase16-url-collection/db/rss.db --since-state state.json --telegram-token ... --telegram-chat ... --discord-webhook ... --interval 120 --max-per-run 50`
- `--dry-run` to print messages without sending.

## TODO
- Add `requirements.txt` (likely `python-telegram-bot`, `httpx`/`aiohttp` or `discord.py`).
- Implement state store (json file) and simple scheduler loop.
- Add tests with in-memory SQLite fixtures.
- Provide sample `.env.example` with tokens and channel ids.

