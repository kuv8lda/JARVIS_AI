import asyncio
import signal
from aiogram import Bot, Dispatcher
from loguru import logger
from config import TELEGRAM_TOKEN
import json
import sys
import time
from pathlib import Path

# Добавляем корень проекта в sys.path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Настройка структурированного логирования
logger.remove()
logger.add(
    sys.stderr,
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}",
    level="INFO"
)
logger.add(
    "logs/jarvis_{time:YYYY-MM-DD}.log",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}",
    level="DEBUG",
    rotation="1 day",
    retention="7 days",
    compression="zip"
)



async def main():
    from bot.discord_db import DiscordDB
    try:
        await DiscordDB().init_db()
    except Exception as db_init_error:
        logger.error(f"Database initialization error: {db_init_error}")
    
    # Инициализация БД для каналов
    try:
        import sys
        from pathlib import Path
        project_root = Path(__file__).parent.parent
        sys.path.insert(0, str(project_root))
        from telegram_analyzer.src.database import ChannelDatabase
        await ChannelDatabase().init_db()
    except Exception as e:
        logger.error(f"Channel DB initialization error: {e}")
    
    bot = Bot(token=TELEGRAM_TOKEN)
    dp = Dispatcher()
    from bot import router, channel_router, auth_router
    dp.include_router(router)
    dp.include_router(channel_router)
    dp.include_router(auth_router)
    
    # Установка команд в меню
    # JRVS-003: /add_channel удалена - бот автоматически читает каналы из папок Telegram
    from aiogram.types import BotCommand
    commands = [
        BotCommand(command="start", description="🚀 Запустить бота"),
        BotCommand(command="login", description="🔑 Войти в Telegram"),
        BotCommand(command="folders", description="📁 Папки Telegram"),
        BotCommand(command="summary", description="📰 AI-выжимка за 24ч"),
        BotCommand(command="linkdiscord", description="🔗 Привязать Discord")
    ]
    await bot.set_my_commands(commands)
    
    logger.info('JARVIS Telegram bot started')

    # --- RabbitMQ consumer ---

    from bot.rabbitmq import RabbitMQClient

    async def process_discord_message(body):
        import json
        start_time = time.time()
        logger.debug("Получено сообщение из RabbitMQ", extra={"message_size": len(body), "message_type": "discord"})
        try:
            data = json.loads(body)
            logger.debug(f"Декодированные данные: {data}")
            telegram_id = data.get('telegram_id')
            content = data.get('content')
            logger.debug(f"telegram_id: {telegram_id}, content: {content}, payload_telegram_id: {data.get('telegram_id')}")
            # Если указан telegram_id — отправить только ему
            if telegram_id and content:
                logger.info(f"Отправка сообщения пользователю {telegram_id}")
                # Определяем тип канала
                channel_type = data.get('channelType', 'UNKNOWN')
                if channel_type == 'DM':
                    channel_display = '#DM'
                else:
                    guild_name = data.get('guild_name', 'Сервер')
                    channel_display = f'#{guild_name}'
                
                message_text = f"{channel_display} от {data.get('author', 'Unknown')}: {content}"
                
                # Сохраняем channel_id в метаданных сообщения
                sent_msg = await bot.send_message(telegram_id, message_text)
                
                # Сохраняем связь message_id -> channel_id
                from bot.utils import save_message_channel_mapping
                save_message_channel_mapping(sent_msg.message_id, data.get('channel', ''))
            # Используем telegram_id из payload если он есть
            elif content and data.get('telegram_id'):
                telegram_id_from_payload = data.get('telegram_id')
                logger.info(f"Отправка сообщения пользователю {telegram_id_from_payload}")
                channel_type = data.get('channelType', 'UNKNOWN')
                if channel_type == 'DM':
                    channel_display = '#DM'
                else:
                    guild_name = data.get('guild_name', 'Сервер')
                    channel_display = f'#{guild_name}'
                
                message_text = f"{channel_display} от {data.get('author', 'Unknown')}: {content}"
                sent_msg = await bot.send_message(telegram_id_from_payload, message_text)
                
                from bot.utils import save_message_channel_mapping
                save_message_channel_mapping(sent_msg.message_id, data.get('channel', ''))
            # Если нет telegram_id в payload, ищем по discord_user_id
            elif content and data.get('discord_user_id'):
                discord_user_id = data.get('discord_user_id')
                logger.info(f"Поиск Telegram пользователя по discord_user_id: {discord_user_id}")
                from bot.discord_db import DiscordDB
                db = DiscordDB()
                import aiosqlite
                try:
                    async with aiosqlite.connect(db.db_path) as conn:
                        # Проверяем существование колонки перед запросом
                        cursor = await conn.execute("PRAGMA table_info(users)")
                        columns = [row[1] for row in await cursor.fetchall()]
                        
                        if "discord_user_id" in columns:
                            cursor = await conn.execute('SELECT telegram_id FROM users WHERE discord_user_id = ?', (discord_user_id,))
                            row = await cursor.fetchone()
                            if row:
                                tid = row[0]
                                logger.info(f"Отправка сообщения пользователю {tid}")
                                channel_type = data.get('channelType', 'UNKNOWN')
                                if channel_type == 'DM':
                                    channel_display = '#DM'
                                else:
                                    guild_name = data.get('guild_name', 'Сервер')
                                    channel_display = f'#{guild_name}'
                                
                                message_text = f"{channel_display} от {data.get('author', 'Unknown')}: {content}"
                                sent_msg = await bot.send_message(tid, message_text)
                                
                                from bot.utils import save_message_channel_mapping
                                save_message_channel_mapping(sent_msg.message_id, data.get('channel', ''))
                            else:
                                logger.info("Нет Telegram-пользователя, связанного с этим Discord ID")
                        else:
                            logger.warning("Колонка discord_user_id не существует в таблице users")
                except Exception as db_error:
                    logger.error(f"Ошибка при поиске пользователя по discord_user_id: {db_error}")
        except Exception as e:
            logger.error(f"Ошибка обработки сообщения из Discord: {e}")
        finally:
            processing_time = time.time() - start_time
            logger.debug(f"Время обработки сообщения: {processing_time:.3f}s")

    async def start_rabbitmq():
        """
        Consumer для сообщений из Discord
        JRVS-011: Добавлена обработка CancelledError для graceful shutdown
        """
        client = RabbitMQClient()
        try:
            await client.connect()
            await client.consume_discord_messages(process_discord_message)
        except asyncio.CancelledError:
            logger.info("Discord consumer cancelled, closing gracefully...")
            try:
                await asyncio.wait_for(client.close(), timeout=2.0)
            except asyncio.TimeoutError:
                logger.warning("RabbitMQ close timeout, forcing shutdown")
            except Exception as e:
                logger.warning(f"Error during RabbitMQ close: {e}")
            raise
        except Exception as e:
            logger.error(f"Discord consumer error: {e}")
        finally:
            logger.info("Discord consumer stopped")

    # Запускать consumer как отдельную задачу
    asyncio.create_task(start_rabbitmq())
    
    # Запускать consumer для ответов из Telegram
    async def start_telegram_consumer():
        """
        Consumer для сообщений из Telegram в Discord
        JRVS-011: Добавлена обработка CancelledError для graceful shutdown
        """
        client = RabbitMQClient()
        try:
            await client.connect()
            
            async def process_telegram_message(body):
                import json
                try:
                    data = json.loads(body)
                    channel_id = data.get('channel_id')
                    content = data.get('content')
                    telegram_user_id = data.get('telegram_user_id')
                    
                    logger.info(f"Отправка ответа в Discord канал {channel_id}: {content}")
                    
                    # Отправляем сообщение в JS часть через другую очередь
                    await client.send_to_discord_queue(body)
                    
                except Exception as e:
                    logger.error(f"Error processing Telegram message: {e}")
            
            queue = await client.channel.declare_queue('telegram_to_discord', durable=True)
            
            try:
                async with queue.iterator() as queue_iter:
                    async for message in queue_iter:
                        try:
                            async with message.process():
                                await process_telegram_message(message.body)
                        except Exception as e:
                            logger.error(f"Error processing message: {e}")
                            # Message будет requeued автоматически при ошибке
                            
            except asyncio.CancelledError:
                logger.info("Telegram consumer cancelled, closing gracefully...")
                # Даём время на закрытие RabbitMQ соединения
                try:
                    await asyncio.wait_for(client.close(), timeout=2.0)
                except asyncio.TimeoutError:
                    logger.warning("RabbitMQ close timeout, forcing shutdown")
                except Exception as e:
                    logger.warning(f"Error during RabbitMQ close: {e}")
                raise  # Re-raise чтобы asyncio завершил task
                
        except asyncio.CancelledError:
            logger.info("Telegram consumer task cancelled")
            raise
        except Exception as e:
            logger.error(f"Telegram consumer error: {e}")
        finally:
            logger.info("Telegram consumer stopped")
    
    asyncio.create_task(start_telegram_consumer())

    # Сброс webhook если есть
    await bot.delete_webhook(drop_pending_updates=True)
    await asyncio.sleep(1)
    
    await dp.start_polling(bot, skip_updates=True)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info('Bot stopped gracefully')
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
