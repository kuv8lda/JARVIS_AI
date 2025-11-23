from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

import aiosqlite
import asyncio
import uvicorn
import os
import aiohttp
from typing import List, Dict, Any

DB_PATH = os.path.join(os.path.dirname(__file__), 'jarvis.db')

app = FastAPI(
    title="JARVIS API",
    description="API for JARVIS Hybrid Assistant",
    version="1.0.0"
)

# Security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

# Кэш аккаунтов
_accounts_cache = []

async def init_db():
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER UNIQUE NOT NULL,
                    discord_token_encrypted TEXT,
                    encryption_salt TEXT
                );
            ''')
            await db.commit()
            logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise

async def notify_js_bridge(telegram_id: int):
    """Уведомить JS часть о новом аккаунте"""
    try:
        async with aiohttp.ClientSession() as session:
            await session.post(
                'http://localhost:3001/api/start-bridge',
                json={'telegram_id': telegram_id},
                timeout=aiohttp.ClientTimeout(total=5)
            )
        logger.info(f"Notified JS bridge about new account: {telegram_id}")
    except Exception as e:
        logger.warning(f"Failed to notify JS bridge: {e}")

@app.on_event('startup')
async def on_startup():
    try:
        await init_db()
        # Предзагрузка аккаунтов
        await get_discord_accounts()
        logger.info("API startup completed")
    except Exception as e:
        logger.error(f"API startup failed: {e}")
        raise

@app.get('/api/discord-accounts', response_model=List[Dict[str, Any]])
async def get_discord_accounts():
    global _accounts_cache
    try:
        accounts = []
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute('SELECT telegram_id, discord_token_encrypted, encryption_salt FROM users WHERE discord_token_encrypted IS NOT NULL') as cursor:
                async for row in cursor:
                    telegram_id, encrypted_token, encryption_salt = row
                    try:
                        import sys
                        sys.path.append('.')
                        from bot.security import SecurityManager
                        decrypted_token = SecurityManager.decrypt(encrypted_token, encryption_salt)
                        accounts.append({
                            'telegram_id': telegram_id,
                            'discord_token': decrypted_token,
                            'encryption_salt': encryption_salt
                        })
                    except Exception as decrypt_err:
                        logger.error(f"Failed to decrypt token for user {telegram_id}: {decrypt_err}")
                        continue
        
        _accounts_cache = accounts
        logger.info(f"Retrieved {len(accounts)} Discord accounts")
        return accounts
    except Exception as e:
        logger.error(f"Failed to get Discord accounts: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve accounts")

@app.post('/api/update-discord-id')
async def update_discord_id(request: Request):
    try:
        data = await request.json()
        telegram_id = data.get('telegram_id')
        discord_user_id = data.get('discord_user_id')
        
        if not telegram_id or not discord_user_id:
            raise HTTPException(status_code=400, detail="Missing telegram_id or discord_user_id")
        
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                'UPDATE users SET discord_user_id = ? WHERE telegram_id = ?',
                (discord_user_id, telegram_id)
            )
            await db.commit()
        
        logger.info(f"Updated Discord user ID {discord_user_id} for Telegram user {telegram_id}")
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Failed to update Discord user ID: {e}")
        raise HTTPException(status_code=500, detail="Failed to update Discord user ID")

@app.post('/api/discord-account-linked')
async def discord_account_linked(request: Request):
    """Уведомление о привязке нового Discord аккаунта"""
    try:
        data = await request.json()
        telegram_id = data.get('telegram_id')
        
        if not telegram_id:
            raise HTTPException(status_code=400, detail="Missing telegram_id")
        
        # Обновляем кэш
        await get_discord_accounts()
        
        # Уведомляем JS часть
        await notify_js_bridge(telegram_id)
        
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Failed to handle account linking: {e}")
        raise HTTPException(status_code=500, detail="Failed to handle account linking")

@app.get('/health')
async def health_check():
    return {"status": "healthy", "service": "jarvis-api"}

if __name__ == '__main__':
    try:
        uvicorn.run('api:app', host='127.0.0.1', port=5000, reload=True)
    except Exception as e:
        logger.error(f"Failed to start API server: {e}")
        raise