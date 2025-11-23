import asyncio
from datetime import datetime, timedelta, timezone
from pyrogram import Client
from pyrogram.errors import (
    FloodWait, AuthKeyUnregistered, UserDeactivated, SessionExpired,
    ChannelPrivate, ChannelInvalid, UsernameNotOccupied, UsernameInvalid
)
from loguru import logger
from .config import TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_SESSION_NAME, MAX_CHANNELS_BATCH, BATCH_DELAY_SECONDS
from .database import ChannelDatabase
from .folder_manager import TelegramFolderManager

class ChannelReader:
    def __init__(self, telegram_bot_token: str):
        self.app = Client(TELEGRAM_SESSION_NAME, api_id=TELEGRAM_API_ID, api_hash=TELEGRAM_API_HASH)
        self.db = ChannelDatabase()
        self.bot_token = telegram_bot_token
        self.max_retries = 3
        self.max_flood_wait = 600  # Максимум 10 минут ожидания FloodWait
        self.folder_manager = None  # Инициализируется после start()
    
    async def start(self):
        """Запуск клиента с проверкой авторизации"""
        try:
            await self.app.start()
            me = await self.app.get_me()
            logger.info(f"Channel reader started as {me.first_name}")
            
            # Инициализируем FolderManager
            self.folder_manager = TelegramFolderManager(self.app)
            logger.info("Folder manager initialized")
            
        except (AuthKeyUnregistered, UserDeactivated, SessionExpired) as e:
            logger.error(f"Authorization error: {e}. Delete .session file and restart")
            raise
    
    async def stop(self):
        """
        Остановка клиента с корректным cleanup
        
        JRVS-062: Исправлен resource leak - даём фоновым задачам завершиться
        перед вызовом stop() для предотвращения RuntimeWarning
        """
        try:
            if self.app.is_connected:
                # JRVS-062: Даём фоновым задачам (CryptoWorker, RobustConnection) завершиться
                # Это предотвращает "RuntimeWarning: coroutine 'RobustConnection.close' was never awaited"
                await asyncio.sleep(1.0)  # Увеличено до 1 секунды для надежности
                await self.app.stop()
                # Дополнительная пауза после stop для полного cleanup
                await asyncio.sleep(0.5)
                logger.info("Channel reader stopped cleanly")
            else:
                logger.debug("Channel reader already stopped")
        except ConnectionError as e:
            # Игнорируем ошибки от фоновых задач после stop (ожидаемо)
            logger.debug(f"ConnectionError during stop (expected): {e}")
        except Exception as e:
            logger.warning(f"Error stopping channel reader: {e}")
    
    async def read_channel_messages(self, channel_username: str, last_message_id: int = None, retry=0):
        """
        Чтение сообщений из канала за последние 24 часа
        
        ИСПРАВЛЕНИЕ JRVS-003, JRVS-004, JRVS-006: 
        - Итеративный подход вместо рекурсии для FloodWait
        - Обработка недоступных каналов
        - Timezone-aware datetime
        """
        messages = []
        
        try:
            # JRVS-006: Используем timezone-aware datetime для корректного сравнения
            now_utc = datetime.now(timezone.utc)
            cutoff_time = now_utc - timedelta(hours=24)
            logger.info(f"📅 Reading {channel_username}: now={now_utc.isoformat()}, cutoff={cutoff_time.isoformat()}, last_id={last_message_id}")
            
            msg_count = 0
            skipped_old = 0
            skipped_seen = 0
            skipped_no_text = 0
            
            async for message in self.app.get_chat_history(channel_username, limit=100):
                msg_count += 1
                
                # Убеждаемся что оба datetime timezone-aware
                msg_date = message.date
                if msg_date.tzinfo is None:
                    # Если message.date naive - считаем его UTC
                    msg_date = msg_date.replace(tzinfo=timezone.utc)
                
                # Логируем первые несколько сообщений для диагностики
                if msg_count <= 3:
                    time_diff_hours = (now_utc - msg_date).total_seconds() / 3600
                    media_info = f", media={type(message.media).__name__}" if message.media else ""
                    forward_info = ", forwarded=True" if message.forward_date else ""
                    grouped_info = f", grouped_id={message.media_group_id}" if hasattr(message, 'media_group_id') and message.media_group_id else ""
                    logger.info(f"🔍 Message #{msg_count}: id={message.id}, date={msg_date.isoformat()}, age={time_diff_hours:.1f}h, text={message.text[:50] if message.text else '[no text]'}{media_info}{forward_info}{grouped_info}")
                
                # Проверка по времени
                if msg_date < cutoff_time:
                    skipped_old += 1
                    time_diff_hours = (cutoff_time - msg_date).total_seconds() / 3600
                    if skipped_old == 1:  # Логируем первое старое сообщение
                        logger.info(f"⏰ Message {message.id} is OLD: {msg_date.isoformat()} < {cutoff_time.isoformat()} (diff: {time_diff_hours:.1f}h)")
                    break
                
                # Проверка по ID (если уже читали)
                if last_message_id and message.id <= last_message_id:
                    skipped_seen += 1
                    logger.debug(f"Message {message.id} already seen (last_id={last_message_id})")
                    break
                
                # Получаем текст из message.text или message.caption (для медиа)
                content = message.text or message.caption
                
                # ТОЛЬКО сообщения с текстом/caption попадают в выжимку
                # Медиа без описания (стикеры, фото без caption) пропускаются ТИХО
                if not content:
                    skipped_no_text += 1
                    # Логируем только первое пустое сообщение для статистики
                    if skipped_no_text == 1:
                        media_type = type(message.media).__name__ if message.media else "empty"
                        logger.debug(f"⏭️ Skipping messages without text (first: {message.id}, type: {media_type})")
                    continue
                
                # DEBUG: Детальное логирование только для первых 3 ПОЛЕЗНЫХ сообщений
                useful_count = len(messages) + 1
                if useful_count <= 3:
                    logger.info(f"🔍 DEBUG Message {message.id}:")
                    logger.info(f"   text: {repr(message.text)[:100] if message.text else 'None'}")
                    logger.info(f"   caption: {repr(message.caption)[:100] if message.caption else 'None'}")
                    logger.info(f"   media: {type(message.media).__name__ if message.media else 'None'}")
                    logger.info(f"   content: {repr(content)[:100]}")
                
                # Обработка сообщения с текстом
                if content:
                    # Собираем дополнительную информацию
                    msg_data = {
                        'id': message.id,
                        'text': content,
                        'date': msg_date.isoformat(),
                        'views': message.views or 0
                    }
                    
                    # Добавляем информацию о медиа
                    if message.photo:
                        msg_data['media_type'] = 'photo'
                    elif message.video:
                        msg_data['media_type'] = 'video'
                    elif message.document:
                        msg_data['media_type'] = 'document'
                    elif message.audio:
                        msg_data['media_type'] = 'audio'

                    # Сохраняем ВСЕ entities для форматирования (JRVS-008.2)
                    # Проверяем entities И caption_entities (для медиа)
                    entities_source = message.entities or message.caption_entities
                    
                    if entities_source:
                        entities_list = []
                        links = []
                        
                        logger.info(f"✅ Message {message.id} has {len(entities_source)} entities (from {'entities' if message.entities else 'caption_entities'})")
                        
                        for entity in entities_source:
                            # Создаём словарь с информацией об entity
                            # Pyrogram entity.type это ОБЪЕКТ класса (instance), НЕ класс сам по себе
                            # У объекта есть __class__.__name__ для получения имени класса
                            
                            # ИСПРАВЛЕНИЕ JRVS-013: entity.type - это MessageEntityType enum
                            # У enum есть атрибут .name с названием типа
                            if hasattr(entity.type, 'name'):
                                entity_class_name = entity.type.name  # Enum.name (BOLD, ITALIC, etc.)
                            elif isinstance(entity.type, str):
                                entity_class_name = entity.type
                            else:
                                # Fallback
                                entity_class_name = str(entity.type)
                            
                            # Нормализуем: BOLD -> bold, TEXT_URL -> text_url
                            # НЕ удаляем подчёркивания! Оставляем как есть в Telegram API
                            entity_type_str = entity_class_name.lower()
                            
                            # Специальные случаи для совместимости с Telegram Bot API
                            if entity_type_str == 'text_url':
                                entity_type_str = 'text_link'
                            
                            entity_dict = {
                                'type': entity_type_str,
                                'offset': entity.offset,
                                'length': entity.length
                            }
                            
                            logger.debug(f"  Entity: type='{entity_type_str}', offset={entity.offset}, length={entity.length}")
                            
                            # Для text_link сохраняем URL (используем entity_type_str, не entity.type!)
                            if entity_type_str in ['text_link', 'textlink']:
                                if hasattr(entity, 'url'):
                                    entity_dict['url'] = entity.url
                                    links.append(entity.url)
                                    logger.info(f"    ✅ text_link URL extracted: {entity.url}")
                                else:
                                    logger.warning(f"    ⚠️ text_link entity without 'url' attribute: {entity}")
                            
                            # Для обычных URL извлекаем текст
                            if entity_type_str == 'url':
                                url_text = content[entity.offset:entity.offset + entity.length]
                                links.append(url_text)
                                logger.info(f"    url: {url_text}")
                            
                            entities_list.append(entity_dict)
                        
                        # Сохраняем entities и links отдельно
                        msg_data['entities'] = entities_list
                        if links:
                            msg_data['links'] = links
                        
                        logger.info(f"💾 Saved {len(entities_list)} entities for message {message.id}")
                    
                    messages.append(msg_data)
                    source = "text" if message.text else "caption"
                    logger.debug(f"✅ Added message {message.id} ({source}): {content[:50]}...")
            
            if messages:
                await self.db.update_last_message_id(channel_username, messages[0]['id'])
            
            logger.info(
                f"Read {len(messages)} messages from {channel_username} "
                f"(total: {msg_count}, skipped: old={skipped_old}, seen={skipped_seen}, no_text={skipped_no_text})"
            )
            return messages
        
        # JRVS-003: Итеративный подход для FloodWait с лимитом
        except FloodWait as e:
            wait_time = e.value
            
            if wait_time > self.max_flood_wait:
                logger.error(
                    f"FloodWait {wait_time}s for {channel_username} exceeds max limit {self.max_flood_wait}s. Skipping."
                )
                return []
            
            logger.warning(f"FloodWait {wait_time}s for {channel_username}. Waiting...")
            await asyncio.sleep(wait_time)
            
            # Итеративный повтор вместо рекурсии
            logger.info(f"Retrying {channel_username} after FloodWait")
            try:
                return await self._read_messages_once(channel_username, last_message_id, cutoff_time)
            except Exception as retry_error:
                logger.error(f"Failed to read {channel_username} after FloodWait: {retry_error}")
                return []
        
        # JRVS-004: Специфичная обработка недоступных каналов
        except (ChannelPrivate, ChannelInvalid, UsernameNotOccupied, UsernameInvalid) as e:
            error_type = type(e).__name__
            logger.warning(f"Channel {channel_username} is not accessible: {error_type}")
            
            # Помечаем канал как недоступный в БД
            try:
                await self.db.mark_channel_inaccessible(channel_username, str(e))
            except Exception as db_err:
                logger.error(f"Failed to mark channel as inaccessible: {db_err}")
            
            return []
        
        # Общая обработка других ошибок с retry
        except Exception as e:
            if retry < self.max_retries:
                delay = 2 ** retry
                logger.warning(
                    f"Error reading {channel_username}, retry {retry+1}/{self.max_retries} in {delay}s: {e}"
                )
                await asyncio.sleep(delay)
                return await self.read_channel_messages(channel_username, last_message_id, retry + 1)
            
            logger.error(f"Failed to read {channel_username} after {self.max_retries} retries: {e}")
            return []
    
    async def _read_messages_once(self, channel_username: str, last_message_id: int, cutoff_time: datetime):
        """Вспомогательный метод для чтения без retry логики"""
        messages = []
        
        async for message in self.app.get_chat_history(channel_username, limit=100):
            # Убеждаемся что оба datetime timezone-aware
            msg_date = message.date
            if msg_date.tzinfo is None:
                # Если message.date naive - считаем его UTC
                msg_date = msg_date.replace(tzinfo=timezone.utc)
            
            if msg_date < cutoff_time:
                break
            if last_message_id and message.id <= last_message_id:
                break
            if message.text:
                messages.append({
                    'id': message.id,
                    'text': message.text,
                    'date': msg_date.isoformat(),
                    'views': message.views or 0
                })
        
        if messages:
            await self.db.update_last_message_id(channel_username, messages[0]['id'])
        
        return messages
    
    async def read_all_channels(self):
        """Чтение всех активных каналов"""
        channels = await self.db.get_active_channels()
        all_messages = {}
        
        for i in range(0, len(channels), MAX_CHANNELS_BATCH):
            batch = channels[i:i + MAX_CHANNELS_BATCH]
            tasks = [self.read_channel_messages(ch[0], ch[1]) for ch in batch]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for channel_data, messages in zip(batch, results):
                channel_username = channel_data[0]  # Берём только username, игнорируем last_msg_id и tags
                if isinstance(messages, Exception):
                    logger.error(f"Exception for {channel_username}: {messages}")
                elif messages:
                    all_messages[channel_username] = messages
            
            await asyncio.sleep(BATCH_DELAY_SECONDS)
        
        return all_messages
