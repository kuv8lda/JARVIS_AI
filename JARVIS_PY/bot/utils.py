import psutil
import shutil
import asyncio
from functools import lru_cache
from time import time

# Кэш для системной информации
_system_info_cache = {}
_cache_ttl = 30  # 30 секунд

# Маппинг message_id -> channel_id
_message_channel_mapping = {}

def save_message_channel_mapping(message_id, channel_id):
    """Save mapping between Telegram message_id and Discord channel_id"""
    _message_channel_mapping[message_id] = channel_id
    # Очищаем старые записи (оставляем только 100 последних)
    if len(_message_channel_mapping) > 100:
        oldest_keys = list(_message_channel_mapping.keys())[:-100]
        for key in oldest_keys:
            del _message_channel_mapping[key]

def get_channel_id_by_message(message_id):
    """Get Discord channel_id by Telegram message_id"""
    return _message_channel_mapping.get(message_id)

@lru_cache(maxsize=1)
def _get_disk_info():
    """Cached disk info - редко изменяется"""
    disk = shutil.disk_usage(".")
    return disk.used / disk.total * 100

async def get_system_info():
    """Optimized system info with caching"""
    current_time = time()
    
    # Проверяем кэш
    if 'timestamp' in _system_info_cache and current_time - _system_info_cache['timestamp'] < _cache_ttl:
        return _system_info_cache['data']
    
    try:
        # Получаем CPU без блокировки
        cpu = psutil.cpu_percent(interval=0)  # Не блокируем
        if cpu == 0.0:  # Первый вызов
            await asyncio.sleep(0.1)  # Короткая задержка
            cpu = psutil.cpu_percent(interval=0)
        
        ram = psutil.virtual_memory().percent
        disk_percent = _get_disk_info()
        
        result = f"CPU: {cpu}%\nRAM: {ram}%\nDisk: {disk_percent:.2f}%"
        
        # Обновляем кэш
        _system_info_cache['data'] = result
        _system_info_cache['timestamp'] = current_time
        
        return result
    except Exception as e:
        return f"Ошибка получения системной информации: {e}"