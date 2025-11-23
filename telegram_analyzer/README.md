# Telegram Channel Analyzer

Модуль для чтения и анализа Telegram каналов.

## Установка

```bash
cd telegram_analyzer
pip install -r requirements.txt
```

## Настройка

Использует корневой `.env` файл проекта.
Необходимые переменные:
- `TELEGRAM_API_ID` - получить на https://my.telegram.org
- `TELEGRAM_API_HASH` - получить на https://my.telegram.org

## Использование

```python
from telegram_analyzer.src import ChannelReader, ChannelDatabase

# Инициализация БД
db = ChannelDatabase()
await db.init_db()

# Добавление каналов
await db.add_channel("@channel_name")

# Чтение каналов
reader = ChannelReader(telegram_bot_token="")
await reader.start()
messages = await reader.read_all_channels()
await reader.stop()
```

## Архитектура

- **Channel Reader** - читает сообщения из каналов (Pyrogram User API)
- **Database** - хранит подписки и кэш выжимок (SQLite)
- **Прямая интеграция** с основным Telegram ботом (без RabbitMQ)
