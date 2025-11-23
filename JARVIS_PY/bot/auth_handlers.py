from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from loguru import logger
import sys
from pathlib import Path
import re
from contextlib import asynccontextmanager

# Добавляем корень проекта в sys.path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

router = Router()

class UserAuth(StatesGroup):
    waiting_phone = State()
    waiting_code = State()
    waiting_password = State()

# Глобальный словарь для хранения клиентов (временное решение, в продакшене использовать Redis)
_active_clients = {}

@asynccontextmanager
async def get_telegram_client(user_id: int):
    """Context manager для безопасного управления Pyrogram клиентом"""
    from telegram_analyzer.src.config import TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_SESSION_NAME
    from pyrogram import Client
    
    client = None
    try:
        # Создаем уникальную сессию для каждого пользователя
        session_name = f"{TELEGRAM_SESSION_NAME}_{user_id}"
        client = Client(session_name, api_id=TELEGRAM_API_ID, api_hash=TELEGRAM_API_HASH)
        await client.connect()
        _active_clients[user_id] = client
        yield client
    finally:
        if client:
            try:
                await client.disconnect()
            except Exception as e:
                logger.error(f"Error disconnecting client for user {user_id}: {e}")
            finally:
                _active_clients.pop(user_id, None)

def validate_phone_number(phone: str) -> tuple[bool, str]:
    """
    Валидация номера телефона в формате E.164
    
    Returns:
        (is_valid, error_message)
    """
    if not phone.startswith('+'):
        return False, "❌ Номер должен начинаться с +"
    
    # E.164 format: +[country code][number], длина 8-15 цифр после +
    if not re.match(r'^\+[1-9]\d{7,14}$', phone):
        return False, "❌ Неверный формат номера. Используйте международный формат: +79991234567"
    
    return True, ""

@router.message(Command('login'))
async def cmd_login(message: types.Message, state: FSMContext):
    """Команда /login для начала авторизации"""
    # Проверяем, передан ли номер сразу с командой
    args = message.text.split(maxsplit=1)
    if len(args) > 1:
        phone = args[1].strip()
        await process_phone_number(message, state, phone)
    else:
        await message.answer('📱 Введите номер телефона в международном формате (например: +79991234567):')
        await state.set_state(UserAuth.waiting_phone)

async def process_phone_number(message: types.Message, state: FSMContext, phone: str):
    """Обработка номера телефона и отправка кода подтверждения"""
    # Валидация номера
    is_valid, error_msg = validate_phone_number(phone)
    if not is_valid:
        await message.answer(error_msg)
        return
    
    user_id = message.from_user.id
    await message.answer(f'⏳ Отправляю код на {phone}...')
    
    try:
        async with get_telegram_client(user_id) as client:
            logger.info(f"[User {user_id}] Attempting to send code to {phone}")
            
            sent_code = await client.send_code(phone)
            logger.info(f"[User {user_id}] Code sent successfully")
            
            # Сохраняем только данные, НЕ сам клиент
            await state.update_data(
                phone=phone, 
                phone_code_hash=sent_code.phone_code_hash,
                user_id=user_id  # Для восстановления клиента позже
            )
            
            await message.answer(f'✅ Код отправлен на {phone}\n\n🔢 Введите код подтверждения:')
            await state.set_state(UserAuth.waiting_code)
            
    except Exception as e:
        logger.error(f"[User {user_id}] Error sending code: {e}", exc_info=True)
        error_str = str(e)
        
        if 'FLOOD_WAIT' in error_str:
            match = re.search(r'(\d+) seconds', error_str)
            if match:
                seconds = int(match.group(1))
                minutes = seconds // 60
                hours = minutes // 60
                if hours > 0:
                    wait_time = f"{hours} ч {minutes % 60} мин"
                elif minutes > 0:
                    wait_time = f"{minutes} мин"
                else:
                    wait_time = f"{seconds} сек"
                await message.answer(
                    f'⏰ Слишком много попыток отправки кода.\n'
                    f'Подождите {wait_time} и попробуйте снова.\n\n'
                    f'Или используйте другой номер телефона.'
                )
        elif 'PHONE_NUMBER_INVALID' in error_str:
            await message.answer('❌ Неверный номер телефона. Проверьте формат.')
        elif 'PHONE_NUMBER_BANNED' in error_str:
            await message.answer('❌ Этот номер заблокирован в Telegram.')
        else:
            await message.answer(f'❌ Ошибка: {e}')
        
        await state.clear()

@router.message(UserAuth.waiting_phone)
async def process_phone(message: types.Message, state: FSMContext):
    """Handler для ввода номера телефона"""
    phone = message.text.strip()
    await process_phone_number(message, state, phone)

@router.message(UserAuth.waiting_code)
async def process_code(message: types.Message, state: FSMContext):
    """Handler для ввода кода подтверждения"""
    code = message.text.strip().replace('-', '').replace(' ', '')
    data = await state.get_data()
    user_id = message.from_user.id
    
    try:
        async with get_telegram_client(user_id) as client:
            logger.info(f"[User {user_id}] Attempting to sign in with code")
            
            await client.sign_in(
                data['phone'],
                data['phone_code_hash'],
                code
            )
            
            logger.info(f"[User {user_id}] Successfully authorized")
            await message.answer('✅ Успешно авторизованы! Теперь можно использовать /add_channel и /summary')
            await state.clear()
        
    except Exception as e:
        error_str = str(e)
        logger.error(f"[User {user_id}] Error signing in: {e}")
        
        if 'SESSION_PASSWORD_NEEDED' in error_str or 'password' in error_str.lower():
            # ИСПРАВЛЕНИЕ JRVS-002: Сохраняем все данные для следующего шага
            await state.update_data(
                phone=data['phone'],
                phone_code_hash=data['phone_code_hash'],
                user_id=user_id
            )
            await message.answer('🔐 Требуется пароль 2FA. Введите пароль:')
            await state.set_state(UserAuth.waiting_password)
        elif 'PHONE_CODE_INVALID' in error_str:
            await message.answer('❌ Неверный код. Попробуйте /login снова')
            await state.clear()
        elif 'PHONE_CODE_EXPIRED' in error_str:
            await message.answer('❌ Код истёк. Попробуйте /login снова')
            await state.clear()
        else:
            await message.answer(f'❌ Ошибка: {e}\n\nПопробуйте /login снова')
            await state.clear()

@router.message(UserAuth.waiting_password)
async def process_password(message: types.Message, state: FSMContext):
    """Handler для ввода пароля 2FA"""
    password = message.text.strip()
    data = await state.get_data()
    user_id = message.from_user.id
    
    # Удаляем сообщение с паролем для безопасности
    try:
        await message.delete()
    except:
        pass
    
    try:
        async with get_telegram_client(user_id) as client:
            logger.info(f"[User {user_id}] Attempting 2FA authentication")
            
            await client.check_password(password)
            
            logger.info(f"[User {user_id}] Successfully authorized with 2FA")
            await message.answer('✅ Успешно авторизованы! Теперь можно использовать /add_channel и /summary')
            await state.clear()
        
    except Exception as e:
        logger.error(f"[User {user_id}] Error with 2FA: {e}")
        error_str = str(e)
        
        if 'PASSWORD_HASH_INVALID' in error_str:
            await message.answer('❌ Неверный пароль. Попробуйте ещё раз или используйте /login для рестарта')
        else:
            await message.answer(f'❌ Ошибка: {e}\n\nПопробуйте /login снова')
        
        await state.clear()
