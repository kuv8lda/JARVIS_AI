import aiosqlite
from config import DB_PATH
from functools import lru_cache
from time import time
import asyncio
import shutil
from loguru import logger
from pathlib import Path

class DiscordDB:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self._user_cache = {}
        self._cache_ttl = 300  # 5 минут
        self.max_retries = 3
        self.retry_delay = 1

    async def init_db(self):
        await self._execute_with_retry(self._init_db_internal)
    
    async def _init_db_internal(self):
        # Создаем backup перед инициализацией
        await self._create_backup()
        
        async with aiosqlite.connect(self.db_path) as db:
            try:
                with open('db/schema.sql', 'r', encoding='utf-8') as f:
                    schema = f.read()
                    for statement in schema.split(';'):
                        if statement.strip():
                            await db.execute(statement)
                await db.commit()
                logger.info("Database schema applied successfully")
            except FileNotFoundError:
                logger.warning("Schema file not found, creating basic tables")
                # Создаем базовые таблицы если schema.sql не найден
                await db.execute('''
                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        telegram_id INTEGER UNIQUE NOT NULL,
                        discord_token_encrypted TEXT,
                        encryption_salt TEXT,
                        discord_user_id TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                await db.execute('''
                    CREATE TABLE IF NOT EXISTS messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        role TEXT,
                        content TEXT,
                        timestamp DATETIME,
                        message_type TEXT,
                        source_id TEXT,
                        channel_id TEXT,
                        guild_id TEXT,
                        is_dm BOOLEAN,
                        is_read BOOLEAN DEFAULT 0,
                        encryption_salt TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY(user_id) REFERENCES users(id)
                    )
                ''')
                await db.commit()
            
            # Проверка целостности
            try:
                await self._check_integrity(db)
            except Exception as integrity_error:
                logger.warning(f"Integrity check failed: {integrity_error}")
            
            # Проверка и добавление колонки discord_user_id
            try:
                cursor = await db.execute("PRAGMA table_info(users)")
                columns = [row[1] for row in await cursor.fetchall()]
                if "discord_user_id" not in columns:
                    await db.execute("ALTER TABLE users ADD COLUMN discord_user_id TEXT")
                    await db.commit()
                    logger.info("Added discord_user_id column to users table")
            except Exception as e:
                logger.warning(f"Column discord_user_id might already exist: {e}")
    
    async def _execute_with_retry(self, func, *args, **kwargs):
        """Retry mechanism for database operations"""
        for attempt in range(self.max_retries):
            try:
                return await func(*args, **kwargs)
            except (aiosqlite.OperationalError, aiosqlite.DatabaseError) as e:
                error_msg = str(e).lower()
                if "no such column" in error_msg:
                    logger.warning(f"Column missing error (attempt {attempt + 1}): {e}")
                    # Для ошибок отсутствующих колонок не повторяем
                    if attempt == 0:
                        logger.info("Attempting to recreate database schema")
                        try:
                            await self._create_missing_columns()
                        except Exception as schema_error:
                            logger.error(f"Failed to create missing columns: {schema_error}")
                else:
                    logger.warning(f"Database operation failed (attempt {attempt + 1}): {e}")
                
                if attempt == self.max_retries - 1:
                    logger.error(f"Database operation failed after {self.max_retries} attempts")
                    raise
                await asyncio.sleep(self.retry_delay * (attempt + 1))
    
    async def _check_integrity(self, db):
        """Check database integrity"""
        try:
            cursor = await db.execute("PRAGMA integrity_check")
            result = await cursor.fetchone()
            if result[0] != "ok":
                logger.error(f"Database integrity check failed: {result[0]}")
                raise aiosqlite.DatabaseError("Database integrity check failed")
            logger.info("Database integrity check passed")
        except Exception as e:
            logger.error(f"Integrity check error: {e}")
            raise
    
    async def _create_backup(self):
        """Create database backup"""
        try:
            if Path(self.db_path).exists():
                backup_path = f"{self.db_path}.backup"
                shutil.copy2(self.db_path, backup_path)
                logger.info(f"Database backup created: {backup_path}")
        except Exception as e:
            logger.warning(f"Failed to create backup: {e}")

    async def add_user(self, telegram_id, discord_token_encrypted, encryption_salt, discord_user_id=None):
        await self._execute_with_retry(self._add_user_internal, telegram_id, discord_token_encrypted, encryption_salt, discord_user_id)
        self._user_cache.clear()
    
    async def _add_user_internal(self, telegram_id, discord_token_encrypted, encryption_salt, discord_user_id=None):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                'INSERT OR REPLACE INTO users (telegram_id, discord_token_encrypted, encryption_salt, discord_user_id) VALUES (?, ?, ?, ?)',
                (telegram_id, discord_token_encrypted, encryption_salt, discord_user_id)
            )
            await db.commit()

    async def add_message(self, user_id, role, content, timestamp, message_type, source_id, channel_id, guild_id, is_dm, encryption_salt):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                'INSERT INTO messages (user_id, role, content, timestamp, message_type, source_id, channel_id, guild_id, is_dm, encryption_salt) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                (user_id, role, content, timestamp, message_type, source_id, channel_id, guild_id, is_dm, encryption_salt)
            )
            await db.commit()

    async def get_new_messages(self, user_id):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                'SELECT * FROM messages WHERE user_id=? AND is_read=0', (user_id,)
            )
            return await cursor.fetchall()

    async def mark_messages_read(self, user_id):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                'UPDATE messages SET is_read=1 WHERE user_id=?', (user_id,)
            )
            await db.commit()
    
    async def _create_missing_columns(self):
        """Создать отсутствующие колонки"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                cursor = await db.execute("PRAGMA table_info(users)")
                columns = [row[1] for row in await cursor.fetchall()]
                
                if "discord_user_id" not in columns:
                    await db.execute("ALTER TABLE users ADD COLUMN discord_user_id TEXT")
                    logger.info("Added missing discord_user_id column")
                
                await db.commit()
            except Exception as e:
                logger.error(f"Failed to create missing columns: {e}")
                raise
