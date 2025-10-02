"""
Telegram message fetcher module
Handles Telegram API authentication and message fetching
"""

import re
import json
import asyncio
import logging
from typing import List, Dict, Any, Optional
from telethon import TelegramClient
from telethon.errors import FloodWaitError, ChannelPrivateError, UsernameNotOccupiedError
from telethon.tl.types import MessageEntityTextUrl

logger = logging.getLogger(__name__)


def extract_urls_from_text(text: str | None) -> list[str]:
    """Extract URLs from plain text using regex (pure function for testing)

    Args:
        text: Plain text string or None

    Returns:
        List of unique URLs found in text
    """
    if not text:
        return []

    # Match http:// and https:// URLs
    urls = re.findall(r'https?://[^\s]+', text)

    # Deduplicate and return
    return list(set(urls))


def extract_urls(message) -> list[str]:
    """Extract URLs from Telethon message (entities + text)

    Args:
        message: Telethon Message object

    Returns:
        List of unique URLs from entities and text
    """
    urls = []

    # Extract from Telegram entities (clickable links)
    if message.entities:
        for entity in message.entities:
            if isinstance(entity, MessageEntityTextUrl):
                urls.append(entity.url)

    # Extract from plain text using regex
    urls.extend(extract_urls_from_text(message.text if hasattr(message, 'text') else None))

    # Deduplicate and return
    return list(set(urls))


async def init_client(api_id: int, api_hash: str, phone: str, session_name: str = 'telegram_session') -> TelegramClient:
    """Initialize Telegram client with authentication

    Args:
        api_id: Telegram API ID
        api_hash: Telegram API hash
        phone: Phone number in international format (+886...)
        session_name: Session file name (default: 'telegram_session')

    Returns:
        Authenticated TelegramClient instance

    Raises:
        Exception: If authentication fails
    """
    client = TelegramClient(session_name, api_id, api_hash)

    try:
        await client.start(phone=phone)
        logger.info(f"✅ Telegram client authenticated successfully")
        return client

    except Exception as e:
        logger.error(f"❌ Failed to authenticate Telegram client: {e}")
        raise


async def fetch_channel_messages(
    client: TelegramClient,
    channel_config: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Fetch messages from a single Telegram channel

    Args:
        client: Authenticated TelegramClient instance
        channel_config: Channel config dict with 'username' and 'limit'

    Returns:
        List of message dicts with keys: channel, message_id, date, text, urls, views

    Raises:
        ChannelPrivateError: If channel is private or user is not a member
        UsernameNotOccupiedError: If channel does not exist
        FloodWaitError: If API rate limit hit (should be handled by caller)
    """
    channel_username = channel_config['username']
    limit = channel_config['limit']

    try:
        # Get channel entity
        entity = await client.get_entity(channel_username)
        logger.info(f"📡 Fetching up to {limit} messages from {channel_username}")

        messages = []
        async for message in client.iter_messages(entity, limit=limit):
            # Skip messages without text (media-only, etc.)
            if not message.text:
                continue

            # Extract URLs
            urls = extract_urls(message)

            # Build message dict
            msg_data = {
                'channel': channel_username,
                'message_id': message.id,
                'date': message.date.isoformat(),
                'text': message.text,
                'urls': json.dumps(urls) if urls else None,  # Proper JSON serialization
                'views': message.views or 0
            }

            messages.append(msg_data)

        logger.info(f"✅ Fetched {len(messages)} messages from {channel_username}")
        return messages

    except ChannelPrivateError:
        logger.error(f"❌ Channel {channel_username} is private or you are not a member")
        raise

    except UsernameNotOccupiedError:
        logger.error(f"❌ Channel {channel_username} does not exist")
        raise

    except FloodWaitError as e:
        logger.warning(f"⚠️  Rate limit hit for {channel_username}, need to wait {e.seconds}s")
        raise

    except Exception as e:
        logger.error(f"❌ Unexpected error fetching from {channel_username}: {e}")
        raise


async def fetch_all_channels(
    api_id: int,
    api_hash: str,
    phone: str,
    channels: List[Dict[str, Any]],
    session_name: str = 'telegram_session',
    max_retries: int = 3
) -> Dict[str, List[Dict[str, Any]]]:
    """Fetch messages from multiple channels with retry logic

    Args:
        api_id: Telegram API ID
        api_hash: Telegram API hash
        phone: Phone number
        channels: List of channel config dicts
        session_name: Session file name
        max_retries: Maximum retry attempts for network errors (default: 3)

    Returns:
        Dict mapping channel username to list of messages
    """
    client = await init_client(api_id, api_hash, phone, session_name)

    results = {}
    errors = {}

    for channel_config in channels:
        channel_username = channel_config['username']
        success = False

        # Retry loop for transient network errors
        for attempt in range(max_retries):
            try:
                messages = await fetch_channel_messages(client, channel_config)
                results[channel_username] = messages
                success = True
                break  # Success, exit retry loop

            except FloodWaitError as e:
                # Handle Telegram rate limit (wait and retry)
                logger.warning(f"⏳ Rate limit for {channel_username}, waiting {e.seconds}s...")
                await asyncio.sleep(e.seconds)
                # Continue to next retry attempt after waiting

            except (ChannelPrivateError, UsernameNotOccupiedError) as e:
                # Permanent errors - don't retry
                logger.error(f"❌ Permanent error for {channel_username}: {e}")
                errors[channel_username] = str(e)
                results[channel_username] = []
                break  # Exit retry loop

            except Exception as e:
                # Transient network errors - retry with exponential backoff
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff: 1s, 2s, 4s
                    logger.warning(
                        f"⚠️  Network error for {channel_username} (attempt {attempt + 1}/{max_retries}): {e}"
                    )
                    logger.info(f"⏳ Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                else:
                    # Final attempt failed
                    logger.error(f"❌ Failed after {max_retries} attempts for {channel_username}: {e}")
                    errors[channel_username] = str(e)
                    results[channel_username] = []

        # If all retries failed and not already recorded as error
        if not success and channel_username not in errors:
            errors[channel_username] = "Max retries exceeded"
            results[channel_username] = []

    await client.disconnect()

    if errors:
        logger.warning(f"⚠️  Encountered errors for {len(errors)} channels: {list(errors.keys())}")

    return results


if __name__ == '__main__':
    # Test fetcher with config
    import sys
    sys.path.append('.')
    from lib.config import load_config

    async def test():
        config = load_config()
        results = await fetch_all_channels(
            config['api_id'],
            config['api_hash'],
            config['phone'],
            config['channels'][:2]  # Test with first 2 channels only
        )

        for channel, messages in results.items():
            print(f"\n{channel}: {len(messages)} messages")
            if messages:
                print(f"Latest: {messages[0]['text'][:100]}...")

    # Run async test
    asyncio.run(test())
