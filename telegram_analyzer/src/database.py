import aiosqlite
import asyncio
from pathlib import Path
from loguru import logger
from .config import DB_PATH

class ChannelDatabase:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.max_retries = 3
        self.retry_delay = 0.1  # 100ms базовая задержка
    
    async def _execute_with_retry(self, operation_name: str, func):
        """
        ИСПРАВЛЕНИЕ JRVS-005: Выполнение операций БД с retry и обработкой ошибок
        
        Args:
            operation_name: Название операции для логирования
            func: Async функция для выполнения
        """
        for attempt in range(self.max_retries):
            try:
                return await func()
            except Exception as e:
                error_msg = str(e).lower()
                
                # Locked database - retry с экспоненциальной задержкой
                if 'locked' in error_msg or 'database is locked' in error_msg:
                    if attempt < self.max_retries - 1:
                        delay = self.retry_delay * (2 ** attempt)
                        logger.warning(
                            f"{operation_name}: DB locked, retry {attempt+1}/{self.max_retries} in {delay}s"
                        )
                        await asyncio.sleep(delay)
                        continue
                    else:
                        logger.error(f"{operation_name}: DB locked after {self.max_retries} retries")
                        raise
                
                # Disk full - критическая ошибка
                elif 'disk' in error_msg or 'space' in error_msg:
                    logger.critical(f"{operation_name}: Disk full or no space: {e}")
                    raise
                
                # Permission denied - критическая ошибка
                elif 'permission' in error_msg or 'denied' in error_msg:
                    logger.critical(f"{operation_name}: Permission denied: {e}")
                    raise
                
                # Другие ошибки
                else:
                    logger.error(f"{operation_name}: Unexpected error: {e}", exc_info=True)
                    raise
    
    async def init_db(self):
        """Инициализация БД с созданием таблиц и миграциями"""
        async def _init():
            async with aiosqlite.connect(self.db_path) as db:
                # Создаем таблицы если не существуют
                await db.execute('''
                    CREATE TABLE IF NOT EXISTS channel_subscriptions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        channel_username TEXT UNIQUE NOT NULL,
                        added_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        is_active BOOLEAN DEFAULT 1,
                        last_read_message_id INTEGER,
                        settings TEXT
                    )
                ''')
                
                await db.execute('''
                    CREATE TABLE IF NOT EXISTS summary_cache (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        channel_username TEXT,
                        summary_date DATE,
                        summary_text TEXT,
                        message_count INTEGER,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # МИГРАЦИЯ: Добавляем новые колонки если их нет
                cursor = await db.execute("PRAGMA table_info(channel_subscriptions)")
                columns = [row[1] for row in await cursor.fetchall()]
                
                if 'is_accessible' not in columns:
                    logger.info("Migration: Adding is_accessible column")
                    await db.execute('ALTER TABLE channel_subscriptions ADD COLUMN is_accessible BOOLEAN DEFAULT 1')
                
                if 'last_error' not in columns:
                    logger.info("Migration: Adding last_error column")
                    await db.execute('ALTER TABLE channel_subscriptions ADD COLUMN last_error TEXT')
                
                if 'tags' not in columns:
                    logger.info("Migration: Adding tags column")
                    await db.execute('ALTER TABLE channel_subscriptions ADD COLUMN tags TEXT')
                
                # Создаем индексы
                await db.execute('CREATE INDEX IF NOT EXISTS idx_channel_username ON channel_subscriptions(channel_username)')
                await db.execute('CREATE INDEX IF NOT EXISTS idx_summary_date ON summary_cache(summary_date)')
                
                await db.commit()
                logger.info("Database initialized and migrated")
        
        try:
            await self._execute_with_retry("init_db", _init)
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    async def add_channel(self, channel_username: str, tags: str = None, settings: str = None):
        """
        Добавить канал в подписки
        
        Args:
            channel_username: Имя канала (@channel_name)
            tags: Теги через запятую ("tech,news" или "lifestyle")
            settings: Дополнительные настройки JSON
        """
        async def _add():
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    'INSERT OR IGNORE INTO channel_subscriptions (channel_username, tags, settings) VALUES (?, ?, ?)',
                    (channel_username, tags, settings)
                )
                await db.commit()
        
        try:
            await self._execute_with_retry(f"add_channel({channel_username})", _add)
        except Exception as e:
            logger.error(f"Failed to add channel {channel_username}: {e}")
            raise
    
    async def remove_channel(self, channel_username: str):
        """Удалить канал из подписок"""
        async def _remove():
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    'UPDATE channel_subscriptions SET is_active = 0 WHERE channel_username = ?',
                    (channel_username,)
                )
                await db.commit()
        
        try:
            await self._execute_with_retry(f"remove_channel({channel_username})", _remove)
        except Exception as e:
            logger.error(f"Failed to remove channel {channel_username}: {e}")
            raise
    
    async def get_active_channels(self, tag: str = None):
        """
        Получить список активных и доступных каналов
        
        Args:
            tag: Фильтр по тегу (опционально). Если указан, вернет только каналы с этим тегом
            
        Returns:
            List of tuples: (channel_username, last_read_message_id, tags)
        """
        async def _get():
            async with aiosqlite.connect(self.db_path) as db:
                if tag:
                    # Фильтруем по тегу (поддерживаем как точное совпадение, так и поиск в списке)
                    async with db.execute(
                        'SELECT channel_username, last_read_message_id, tags FROM channel_subscriptions '
                        'WHERE is_active = 1 AND is_accessible = 1 AND '
                        '(tags = ? OR tags LIKE ? OR tags LIKE ? OR tags LIKE ?)',
                        (tag, f'{tag},%', f'%,{tag}', f'%,{tag},%')
                    ) as cursor:
                        return await cursor.fetchall()
                else:
                    # Все активные каналы
                    async with db.execute(
                        'SELECT channel_username, last_read_message_id, tags FROM channel_subscriptions '
                        'WHERE is_active = 1 AND is_accessible = 1'
                    ) as cursor:
                        return await cursor.fetchall()
        
        try:
            return await self._execute_with_retry("get_active_channels", _get)
        except Exception as e:
            logger.error(f"Failed to get active channels: {e}")
            return []  # Graceful degradation - возвращаем пустой список
    
    async def update_channel_tags(self, channel_username: str, tags: str):
        """
        Обновить теги канала
        
        Args:
            channel_username: Имя канала
            tags: Новые теги через запятую
        """
        async def _update():
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    'UPDATE channel_subscriptions SET tags = ? WHERE channel_username = ?',
                    (tags, channel_username)
                )
                await db.commit()
        
        try:
            await self._execute_with_retry(f"update_channel_tags({channel_username})", _update)
        except Exception as e:
            logger.error(f"Failed to update tags for {channel_username}: {e}")
            raise
    
    async def get_all_tags(self):
        """Получить список всех используемых тегов"""
        async def _get():
            async with aiosqlite.connect(self.db_path) as db:
                async with db.execute(
                    'SELECT DISTINCT tags FROM channel_subscriptions WHERE tags IS NOT NULL AND tags != ""'
                ) as cursor:
                    rows = await cursor.fetchall()
                    # Разбираем теги из строк вида "tech,news"
                    all_tags = set()
                    for row in rows:
                        if row[0]:
                            tags = [t.strip() for t in row[0].split(',')]
                            all_tags.update(tags)
                    return sorted(all_tags)
        
        try:
            return await self._execute_with_retry("get_all_tags", _get)
        except Exception as e:
            logger.error(f"Failed to get all tags: {e}")
            return []
    
    async def update_last_message_id(self, channel_username: str, message_id: int):
        """Обновить ID последнего прочитанного сообщения"""
        async def _update():
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    'UPDATE channel_subscriptions SET last_read_message_id = ? WHERE channel_username = ?',
                    (message_id, channel_username)
                )
                await db.commit()
        
        try:
            await self._execute_with_retry(f"update_last_message_id({channel_username})", _update)
        except Exception as e:
            logger.error(f"Failed to update last message ID for {channel_username}: {e}")
            # Не бросаем исключение - это некритично
    
    async def mark_channel_inaccessible(self, channel_username: str, error: str):
        """
        JRVS-004: Пометить канал как недоступный
        
        Args:
            channel_username: Имя канала
            error: Описание ошибки
        """
        async def _mark():
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    'UPDATE channel_subscriptions SET is_accessible = 0, last_error = ? WHERE channel_username = ?',
                    (error, channel_username)
                )
                await db.commit()
        
        try:
            await self._execute_with_retry(f"mark_channel_inaccessible({channel_username})", _mark)
            logger.info(f"Marked channel {channel_username} as inaccessible")
        except Exception as e:
            logger.error(f"Failed to mark channel {channel_username} as inaccessible: {e}")
    
    async def save_summary(self, channel_username: str, summary_text: str, message_count: int, summary_date: str):
        """Сохранить выжимку в кэш"""
        async def _save():
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    'INSERT INTO summary_cache (channel_username, summary_date, summary_text, message_count) VALUES (?, ?, ?, ?)',
                    (channel_username, summary_date, summary_text, message_count)
                )
                await db.commit()
        
        try:
            await self._execute_with_retry(f"save_summary({channel_username})", _save)
        except Exception as e:
            logger.error(f"Failed to save summary for {channel_username}: {e}")
            raise
