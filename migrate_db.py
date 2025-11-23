"""
Скрипт миграции базы данных
Добавляет недостающие колонки в существующую БД
"""
import asyncio
import sys
from pathlib import Path

# Добавляем пути
sys.path.insert(0, str(Path(__file__).parent))

from telegram_analyzer.src.database import ChannelDatabase

async def main():
    print("🔄 Применение миграций к базе данных...")
    
    db = ChannelDatabase()
    await db.init_db()
    
    print("✅ Миграции применены успешно!")
    print("\nТеперь можно использовать /read_channels")

if __name__ == '__main__':
    asyncio.run(main())
