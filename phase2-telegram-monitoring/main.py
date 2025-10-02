#!/usr/bin/env python3
"""
Main script for Telegram Channel Monitoring
Fetches messages from configured channels and stores them in SQLite database
"""

import asyncio
import logging
from datetime import datetime
from lib.config import load_config
from lib.db import Database
from lib.fetcher import fetch_all_channels
from lib.logging_config import setup_logging

logger = logging.getLogger(__name__)


async def main():
    """Main execution function"""
    start_time = datetime.now()

    # Load configuration
    try:
        config = load_config()
        logger.info("✅ Configuration loaded successfully")
    except Exception as e:
        logger.error(f"❌ Failed to load configuration: {e}")
        return

    # Setup logging
    log_level = config['settings'].get('log_level', 'INFO')
    setup_logging(log_level)

    # Initialize database
    db_path = config['settings'].get('db_path', 'data/telegram.db')
    db = Database(db_path)

    try:
        db.init_database()
        logger.info(f"✅ Database ready: {db_path}")
    except Exception as e:
        logger.error(f"❌ Failed to initialize database: {e}")
        return

    # Fetch messages from all channels
    logger.info(f"🚀 Starting message fetch from {len(config['channels'])} channels")

    try:
        results = await fetch_all_channels(
            config['api_id'],
            config['api_hash'],
            config['phone'],
            config['channels']
        )
    except Exception as e:
        logger.error(f"❌ Failed to fetch messages: {e}")
        return

    # Store messages in database
    total_fetched = 0
    total_new = 0
    total_duplicates = 0
    errors = 0

    for channel_username, messages in results.items():
        if not messages:
            logger.warning(f"⚠️  No messages fetched from {channel_username}")
            continue

        fetched_count = len(messages)
        new_count = 0
        duplicate_count = 0

        for msg_data in messages:
            try:
                # Use insert_message_with_retry for database lock handling
                row_id = db.insert_message_with_retry(msg_data)
                if row_id is not None:
                    new_count += 1
                else:
                    duplicate_count += 1

            except Exception as e:
                logger.error(f"❌ Failed to insert message {msg_data['message_id']}: {e}")
                errors += 1

        total_fetched += fetched_count
        total_new += new_count
        total_duplicates += duplicate_count

        logger.info(
            f"📊 {channel_username}: "
            f"fetched={fetched_count}, new={new_count}, duplicates={duplicate_count}"
        )

    # Execution summary
    elapsed = (datetime.now() - start_time).total_seconds()
    logger.info(f"\n{'='*60}")
    logger.info(f"✅ Execution complete in {elapsed:.1f}s")
    logger.info(f"📡 Channels processed: {len(config['channels'])}")
    logger.info(f"📨 Total messages fetched: {total_fetched}")
    logger.info(f"✨ New messages inserted: {total_new}")
    logger.info(f"🔄 Duplicates skipped: {total_duplicates}")
    if errors > 0:
        logger.warning(f"❌ Errors encountered: {errors}")
    logger.info(f"{'='*60}\n")


if __name__ == '__main__':
    asyncio.run(main())
