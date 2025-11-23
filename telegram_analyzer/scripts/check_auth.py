import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent.parent))

from telegram_analyzer.src.channel_reader import ChannelReader

async def main():
    reader = ChannelReader("")
    try:
        await reader.start()
        me = await reader.app.get_me()
        print(f"✅ Авторизован как: {me.first_name} (@{me.username})")
        print(f"📱 Телефон: {me.phone_number}")
        await reader.stop()
    except Exception as e:
        print(f"❌ Не авторизован: {e}")
        print("\nИспользуйте команду /login в боте для авторизации")

if __name__ == '__main__':
    asyncio.run(main())
