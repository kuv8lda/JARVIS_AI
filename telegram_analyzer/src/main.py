import asyncio
import sys
from loguru import logger
from .channel_reader import ChannelReader
from .database import ChannelDatabase
from .config import TELEGRAM_API_ID, TELEGRAM_API_HASH

logger.remove()
logger.add(sys.stderr, level="DEBUG")  # JRVS-008.2: DEBUG для отладки entities

async def main():
    db = ChannelDatabase()
    await db.init_db()
    
    reader = ChannelReader(telegram_bot_token="")
    await reader.start()
    
    try:
        messages = await reader.read_all_channels()
        logger.info(f"Total channels read: {len(messages)}")
        for channel, msgs in messages.items():
            logger.info(f"{channel}: {len(msgs)} messages")
    finally:
        await reader.stop()

if __name__ == '__main__':
    asyncio.run(main())
