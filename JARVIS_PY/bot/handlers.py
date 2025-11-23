from aiogram import Router, types, Bot
from aiogram.filters import Command
from loguru import logger

router = Router()

@router.message(Command('start'))
async def cmd_start(message: types.Message):
    await message.answer(
        '👋 Привет! Я JARVIS Hybrid AI Assistant.\n\n'
        '📰 Для анализа каналов:\n'
        '1. /login - войти в Telegram\n'
        '2. /add_channel - добавить канал\n'
        '3. /summary - получить выжимку\n\n'
        '🔗 /linkdiscord - привязать Discord'
    )

@router.message(Command('help'))
async def cmd_help(message: types.Message):
    await message.answer('Доступные команды:\n/start - Начать работу\n/help - Помощь\n/status - Статус системы\n/info - Информация о системе\n/linkdiscord [токен] - Привязать Discord аккаунт')

@router.message(Command('status'))
async def cmd_status(message: types.Message):
    await message.answer('Статус: все компоненты работают.')

@router.message(Command('info'))
async def cmd_info(message: types.Message):
    await message.answer('JARVIS Hybrid AI. CPU, RAM, диск — информация будет реализована.')


# Обработка команды /linkdiscord [токен]
@router.message(Command('linkdiscord'))
async def cmd_linkdiscord(message: types.Message):
    args = message.text.split()
    if len(args) != 2:
        await message.answer('Использование: /linkdiscord [токен]')
        return
    discord_token = args[1]
    # Валидация токена (простая проверка формата)
    if not (discord_token and len(discord_token.split('.')) == 3):
        await message.answer('Неверный формат токена Discord.')
        return
    
    try:
        # Шифрование и сохранение токена
        from .security import SecurityManager
        from .discord_db import DiscordDB
        import secrets
        salt = secrets.token_urlsafe(16)
        encrypted_token = SecurityManager.encrypt(discord_token, salt)
        db = DiscordDB()
        await db.add_user(message.from_user.id, encrypted_token, salt)
        
        # Уведомляем API о новом аккаунте
        import aiohttp
        try:
            async with aiohttp.ClientSession() as session:
                await session.post(
                    'http://localhost:5000/api/discord-account-linked',
                    json={'telegram_id': message.from_user.id},
                    timeout=aiohttp.ClientTimeout(total=3)
                )
        except Exception as notify_err:
            logger.warning(f"Failed to notify about account linking: {notify_err}")
        
        await message.answer('Discord аккаунт успешно привязан к Telegram!')
    except Exception as e:
        logger.error(f"Error linking Discord account: {e}")
        await message.answer('Ошибка при привязке аккаунта. Попробуйте позже.')

# Обработка ответов на сообщения Discord (только если есть reply или токен)
@router.message(lambda message: message.text and not message.text.startswith('/'))
async def handle_reply_to_discord(message: types.Message, bot: Bot):
    # Сохраняем ссылку на исходное сообщение
    telegram_message = message
    
    # Проверяем, является ли это ответом на сообщение
    if telegram_message.reply_to_message and telegram_message.reply_to_message.text:
        reply_text = telegram_message.reply_to_message.text
        # Проверяем, что это сообщение от Discord
        if reply_text.startswith('#') and ' от ' in reply_text:
            try:
                # Получаем channel_id из маппинга
                from bot.utils import get_channel_id_by_message
                channel_id = get_channel_id_by_message(telegram_message.reply_to_message.message_id)
                
                if not channel_id:
                    await bot.send_message(telegram_message.from_user.id, '❌ Не удалось найти канал Discord')
                    return
                
                # Отправляем ответ в Discord через RabbitMQ
                from bot.rabbitmq import RabbitMQClient
                import json
                
                rabbitmq_client = RabbitMQClient()
                await rabbitmq_client.connect()
                
                # Отправляем сообщение в очередь telegram_to_discord
                payload = {
                    'channel_id': channel_id,
                    'content': telegram_message.text,
                    'telegram_user_id': telegram_message.from_user.id
                }
                
                await rabbitmq_client.channel.declare_queue('telegram_to_discord', durable=True)
                import aio_pika
                rabbitmq_message = aio_pika.Message(json.dumps(payload).encode())
                await rabbitmq_client.channel.default_exchange.publish(
                    rabbitmq_message,
                    routing_key='telegram_to_discord'
                )
                
                await rabbitmq_client.close()
                await bot.send_message(telegram_message.from_user.id, '✅ Ответ отправлен в Discord')
                return
                
            except Exception as e:
                logger.error(f"Error sending reply to Discord: {e}")
                await bot.send_message(telegram_message.from_user.id, '❌ Ошибка отправки ответа')
                return
    
    # Автоматическое распознавание Discord токенов
    if telegram_message.text:
        import re
        token_pattern = r"[MN][A-Za-z0-9]{23,28}\.[A-Za-z0-9_-]{6,7}\.[A-Za-z0-9_-]{27,38}"
        found = re.findall(token_pattern, telegram_message.text)
        if found:
                await bot.send_message(telegram_message.from_user.id, 'Обнаружен Discord токен! Для привязки используйте /linkdiscord [токен]')
