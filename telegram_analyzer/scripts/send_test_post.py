"""
Скрипт для отправки тестового поста с форматированием в Telegram канал
Использует Pyrogram (User API) для отправки сообщения с entities
"""
import asyncio
from pyrogram import Client
from pyrogram.enums import ParseMode

# Конфигурация из .env
API_ID = 26818969
API_HASH = "dde757f8dcd1ec28fb2709e678f56a1d"
SESSION_NAME = "test_post_sender"

# Тестовый канал (можно указать @tests_promblem или ID)
TARGET_CHANNEL = "@tests_promblem"  # Или -1003033326705


async def send_test_post():
    """Отправляет тестовый пост со всеми видами форматирования"""
    
    # Создаём клиент Pyrogram
    app = Client(
        SESSION_NAME,
        api_id=API_ID,
        api_hash=API_HASH
    )
    
    async with app:
        # Текст с HTML форматированием
        # Pyrogram автоматически конвертирует HTML → entities
        message_text = """
ТЕСТОВЫЙ ПОСТ ДЛЯ ПРОВЕРКИ ФОРМАТИРОВАНИЯ
==========================================

Этот пост демонстрирует как AI модель обрабатывает различные виды форматирования.

ВЕРСИЯ 1: Как пост выглядит в Telegram (с entities конвертированными в HTML)
-----------------------------------------------------------------------------

🎯 <b>Новая функция в боте JARVIS</b>

Друзья, важные обновления!

Добавили долгожданную функцию автоматического анализа каналов с поддержкой всех видов форматирования:

1. <b>Жирный текст</b>: Важно! Проверьте настройки перед запуском
2. <i>Курсив</i>: <i>Например</i>, для тестирования используйте команду /test
3. <u>Подчёркнутый</u>: <u>Обязательно</u> прочитайте документацию
4. <s>Зачёркнутый</s>: Старая цена <s>1000₽</s> → Новая цена <b>500₽</b>
5. <code>Код</code>: Запустите <code>npm install</code> для установки зависимостей
6. <blockquote>Цитата</blockquote>: <blockquote>"Простота — это высшая изощренность" — Леонардо да Винчи</blockquote>

Технические детали:
• Поддержка Python 3.13+
• Интеграция с Ollama (модель qwen2.5:7b)
• Автоматическое извлечение гиперссылок
• Фильтрация бесполезных постов

Полное видео с демонстрацией: <a href="https://youtu.be/dQw4w9WgXcQ">смотри здесь</a>

#jarvis #automation #telegram #ai


ОЖИДАЕМЫЙ ВЫВОД AI МОДЕЛИ:
---------------------------

• ЧТО: новая функция автоанализа каналов в боте <b>JARVIS</b>
• КАК: поддержка форматирования (<b>жирный</b>, <i>курсив</i>, <u>подчёркнутый</u>, <s>зачёркнутый</s>, <code>код</code>, <blockquote>цитаты</blockquote>), техдетали (Python 3.13+, Ollama qwen2.5:7b, извлечение ссылок, фильтрация постов)
• Ссылки: [смотри здесь](https://youtu.be/dQw4w9WgXcQ)


ПРОВЕРКА:
---------
✅ Жирный текст <b></b> - скопирован из оригинала
✅ Курсив <i></i> - скопирован из оригинала
✅ Подчёркнутый <u></u> - скопирован из оригинала
✅ Зачёркнутый <s></s> - скопирован из оригинала
✅ Код <code></code> - скопирован из оригинала
✅ Цитата <blockquote></blockquote> - скопирована из оригинала
✅ Гиперссылка - извлечена и добавлена в секцию "Ссылки:"
✅ Структура "ЧТО → КАК → Ссылки" сохранена
✅ Markdown формат [текст](URL) использован корректно


ВЕРСИЯ 2: Упрощённый пост (для ручной отправки в тестовый канал)
-----------------------------------------------------------------

📱 Обновление системы мониторинга

Важно! Сегодня обновили модуль анализа с новыми возможностями:

• Жирный: Критический баг исправлен
• Курсив: Например, теперь поддержка markdown
• Подчёркнутый: Обязательно обновите до версии 2.0
• Зачёркнутый: Старая версия 1.0 → Новая 2.0
• Код: Команда git pull origin main
• Цитата: "Сделано лучше, чем идеально"

Детали в документации: https://docs.jarvis.ai/updates

#update #release #bugfix
"""
        
        # Отправляем сообщение с HTML форматированием
        try:
            message = await app.send_message(
                chat_id=TARGET_CHANNEL,
                text=message_text,
                parse_mode=ParseMode.HTML
            )
            print(f"✅ Сообщение отправлено успешно!")
            print(f"   ID: {message.id}")
            print(f"   Канал: {TARGET_CHANNEL}")
            print(f"   Дата: {message.date}")
            print(f"   Entities: {len(message.entities) if message.entities else 0}")
            
            if message.entities:
                print("\n📝 Обнаруженные entities:")
                for i, entity in enumerate(message.entities, 1):
                    entity_type = entity.type.name if hasattr(entity.type, 'name') else entity.type
                    print(f"   {i}. {entity_type}: offset={entity.offset}, length={entity.length}")
                    if hasattr(entity, 'url') and entity.url:
                        print(f"      URL: {entity.url}")
            
        except Exception as e:
            print(f"❌ Ошибка при отправке: {e}")
            raise


async def send_simple_test():
    """Отправляет упрощённый тестовый пост"""
    
    app = Client(
        SESSION_NAME,
        api_id=API_ID,
        api_hash=API_HASH
    )
    
    async with app:
        message_text = """📱 <b>Обновление системы мониторинга</b>

<b>Важно!</b> Сегодня обновили модуль анализа с новыми возможностями:

• <b>Жирный</b>: Критический баг исправлен
• <i>Курсив</i>: <i>Например</i>, теперь поддержка markdown
• <u>Подчёркнутый</u>: <u>Обязательно</u> обновите до версии 2.0
• <s>Зачёркнутый</s>: Старая версия <s>1.0</s> → Новая <b>2.0</b>
• <code>Код</code>: Команда <code>git pull origin main</code>

Детали в документации: <a href="https://docs.jarvis.ai/updates">читай здесь</a>

#update #release #bugfix"""
        
        try:
            message = await app.send_message(
                chat_id=TARGET_CHANNEL,
                text=message_text,
                parse_mode=ParseMode.HTML
            )
            print(f"✅ Упрощённое сообщение отправлено успешно!")
            print(f"   ID: {message.id}")
            
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            raise


if __name__ == "__main__":
    print("🚀 Отправка тестового поста с форматированием...\n")
    print("Выберите вариант:")
    print("1. Полный тест (все виды форматирования)")
    print("2. Упрощённый тест")
    
    choice = input("\nВведите 1 или 2: ").strip()
    
    if choice == "1":
        asyncio.run(send_test_post())
    elif choice == "2":
        asyncio.run(send_simple_test())
    else:
        print("❌ Неверный выбор!")
