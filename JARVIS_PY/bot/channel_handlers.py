from aiogram import Router, types
from aiogram.filters import Command
from loguru import logger
import sys
import asyncio
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

router = Router()

# ✅ JRVS-033: Команда /add_channel удалена
# Бот автоматически читает каналы из папок Telegram через /summary
# Нет необходимости добавлять каналы вручную

@router.message(Command('remove_channel'))
async def cmd_remove_channel(message: types.Message):
    """Удалить канал"""
    args = message.text.split()
    if len(args) != 2:
        await message.answer('Использование: /remove_channel @channel_name')
        return
    
    channel = args[1]
    try:
        from telegram_analyzer.src.database import ChannelDatabase
        db = ChannelDatabase()
        await db.remove_channel(channel)
        await message.answer(f'✅ Канал {channel} удален')
    except Exception as e:
        logger.error(f"Error removing channel: {e}")
        await message.answer('❌ Ошибка удаления канала')

@router.message(Command('set_tags'))
async def cmd_set_tags(message: types.Message):
    """
    Вручную установить теги (переопределить папку Telegram)
    Использование: /set_tags @channel_name тег
    """
    args = message.text.split(maxsplit=2)
    if len(args) < 2:
        await message.answer(
            'Использование: /set_tags @channel_name [тег]\n\n'
            'Примеры:\n'
            '/set_tags @tech_news MyCustomTag\n'
            '/set_tags @channel "" - удалить тег\n\n'
            '⚠️ Переопределяет автоматический тег из папки!\n'
            '💡 Используйте /sync_folders для восстановления'
        )
        return
    
    channel = args[1]
    tags = args[2] if len(args) > 2 and args[2] != '""' else None
    
    if not channel.startswith('@'):
        await message.answer('❌ Канал должен начинаться с @')
        return
    
    try:
        from telegram_analyzer.src.database import ChannelDatabase
        db = ChannelDatabase()
        await db.update_channel_tags(channel, tags)
        
        if tags:
            await message.answer(
                f'✅ Тег для {channel}: {tags}\n'
                f'⚠️ Переопределён вручную\n'
                f'💡 /sync_folders для сброса'
            )
        else:
            await message.answer(
                f'✅ Тег удалён для {channel}\n'
                f'💡 /sync_folders для восстановления из папки'
            )
    except Exception as e:
        logger.error(f"Error updating tags: {e}")
        await message.answer('❌ Ошибка обновления тегов')

@router.message(Command('tags'))
async def cmd_tags(message: types.Message):
    """Показать все используемые теги (из папок Telegram)"""
    try:
        from telegram_analyzer.src.database import ChannelDatabase
        db = ChannelDatabase()
        tags = await db.get_all_tags()
        
        if not tags:
            await message.answer(
                '📭 Нет тегов\n\n'
                '📁 Теги создаются автоматически из папок Telegram!\n'
                'Добавьте каналы: /add_channel @channel\n'
                'Или синхронизируйте: /sync_folders'
            )
            return
        
        # Считаем количество каналов для каждого тега
        channels_by_tag = {}
        all_channels = await db.get_active_channels()
        
        for channel_username, _, channel_tags in all_channels:
            if channel_tags:
                for tag in channel_tags.split(','):
                    tag = tag.strip()
                    if tag not in channels_by_tag:
                        channels_by_tag[tag] = 0
                    channels_by_tag[tag] += 1
        
        text = '🏷 Теги (папки Telegram):\n\n'
        for tag in sorted(tags):
            count = channels_by_tag.get(tag, 0)
            text += f'  📁 {tag} ({count} каналов)\n'
        
        text += '\n💡 /summary название_папки'
        
        await message.answer(text)
    except Exception as e:
        logger.error(f"Error getting tags: {e}")
        await message.answer('❌ Ошибка получения тегов')

@router.message(Command('sync_folders'))
async def cmd_sync_folders(message: types.Message):
    """
    Синхронизировать теги всех каналов с папками Telegram
    """
    await message.answer('⏳ Синхронизирую с папками Telegram...')
    
    try:
        from telegram_analyzer.src.database import ChannelDatabase
        from telegram_analyzer.src.channel_reader import ChannelReader
        
        db = ChannelDatabase()
        reader = ChannelReader(message.bot.token)
        
        await reader.start()
        
        try:
            # Синхронизируем все каналы
            updated = await reader.folder_manager.sync_all_channels(db)
            
            if updated:
                text = f'✅ Обновлено каналов: {len(updated)}\n\n'
                for channel, folder_name in updated.items():
                    text += f'  📁 {channel} → {folder_name}\n'
                await message.answer(text)
            else:
                await message.answer('ℹ️ Нет каналов для синхронизации')
                
        finally:
            await reader.stop()
            
    except Exception as e:
        logger.error(f"Error syncing folders: {e}")
        await message.answer('❌ Ошибка синхронизации')

@router.message(Command('folders'))
async def cmd_folders(message: types.Message):
    """
    Показать все папки Telegram со статистикой
    """
    try:
        from telegram_analyzer.src.channel_reader import ChannelReader
        
        reader = ChannelReader(message.bot.token)
        await reader.start()
        
        try:
            folders = await reader.folder_manager.list_folders_with_stats()
            
            if not folders:
                await message.answer(
                    '📭 Нет папок в Telegram\n\n'
                    'Создайте папки в настройках Telegram:\n'
                    'Настройки → Папки → Создать новую папку'
                )
                return
            
            text = '📁 Ваши папки Telegram:\n\n'
            for folder in folders:
                text += f'  📂 {folder["name"]}\n'
                text += f'     ID: {folder["id"]}, Каналов: {folder["count"]}\n\n'
            
            text += '💡 Используйте /add_channel для автоматических тегов'
            
            await message.answer(text)
            
        finally:
            await reader.stop()
            
    except Exception as e:
        logger.error(f"Error listing folders: {e}")
        await message.answer('❌ Ошибка получения папок')

@router.message(Command('list_channels'))
async def cmd_list_channels(message: types.Message):
    """Показать список каналов с тегами"""
    try:
        from telegram_analyzer.src.database import ChannelDatabase
        db = ChannelDatabase()
        channels = await db.get_active_channels()
        
        if not channels:
            await message.answer('📭 Нет активных каналов\n\nИспользуйте: /add_channel @channel_name')
            return
        
        # Группируем по тегам
        by_tags = {}
        without_tags = []
        
        for channel_username, last_msg_id, tags in channels:
            if tags:
                tag_list = [t.strip() for t in tags.split(',')]
                for tag in tag_list:
                    if tag not in by_tags:
                        by_tags[tag] = []
                    by_tags[tag].append(channel_username)
            else:
                without_tags.append(channel_username)
        
        # Формируем ответ
        text = '📋 Активные каналы:\n\n'
        
        # Каналы с тегами
        for tag in sorted(by_tags.keys()):
            text += f'🏷 #{tag}:\n'
            for ch in by_tags[tag]:
                text += f'  • {ch}\n'
            text += '\n'
        
        # Каналы без тегов
        if without_tags:
            text += '📌 Без тегов:\n'
            for ch in without_tags:
                text += f'  • {ch}\n'
        
        text += f'\n📊 Всего каналов: {len(channels)}'
        
        # Показываем доступные теги
        all_tags = await db.get_all_tags()
        if all_tags:
            text += f'\n\n🏷 Доступные теги: {", ".join(all_tags)}'
        
        await message.answer(text)
    except Exception as e:
        logger.error(f"Error listing channels: {e}")
        await message.answer('❌ Ошибка получения списка')

@router.message(Command('read_channels'))
async def cmd_read_channels(message: types.Message):
    """
    Команда для чтения всех сообщений из каналов за последние 24 часа
    Использование:
        /read_channels - все добавленные каналы
        /read_channels Tech News - все каналы из папки "Tech News" в Telegram
    """
    # Парсим аргументы - берём всё после команды как один тег
    args = message.text.split(maxsplit=1)
    folder_name = args[1].strip() if len(args) > 1 else None
    
    if folder_name:
        await message.answer(f'📖 Читаю каналы из папки "{folder_name}"...')
    else:
        await message.answer('📖 Читаю все добавленные каналы...')
    
    try:
        from telegram_analyzer.src.channel_reader import ChannelReader
        from telegram_analyzer.src.database import ChannelDatabase
        from config import TELEGRAM_TOKEN
        
        db = ChannelDatabase()
        reader = ChannelReader(TELEGRAM_TOKEN)
        await reader.start()
        
        try:
            # Если указана папка - получаем каналы из Telegram
            if folder_name:
                await message.answer(f'📁 Получаю каналы из папки "{folder_name}" в Telegram...')
                channel_usernames = await reader.folder_manager.get_channels_by_folder(folder_name)
                
                if not channel_usernames:
                    await message.answer(
                        f'❌ Папка "{folder_name}" не найдена или пуста\n\n'
                        f'Используйте /folders для просмотра доступных папок'
                    )
                    return
                
                await message.answer(f'✅ Найдено каналов: {len(channel_usernames)}')
            else:
                # Без папки - берём добавленные каналы из БД
                db_channels = await db.get_active_channels()
                if not db_channels:
                    await message.answer(
                        '❌ Нет добавленных каналов\n\n'
                        '💡 Используйте:\n'
                        '• /read_channels Название_Папки - для чтения папки\n'
                        '• /add_channel @channel - чтобы добавить канал'
                    )
                    return
                channel_usernames = [ch[0] for ch in db_channels]
            
            # Читаем сообщения
            messages_by_channel = {}
            for channel_username in channel_usernames:
                try:
                    msgs = await reader.read_channel_messages(channel_username, last_message_id=None)
                    if msgs:
                        messages_by_channel[channel_username] = msgs
                except Exception as e:
                    logger.error(f"Error reading {channel_username}: {e}")
                    continue
            
            if not messages_by_channel:
                await message.answer('📭 Нет новых сообщений за последние 24 часа')
                return
            
            # Отправляем все сообщения без обработки
            total_messages = sum(len(msgs) for msgs in messages_by_channel.values())
            await message.answer(f'📬 Найдено {total_messages} сообщений из {len(messages_by_channel)} каналов. Отправляю...')
            
            for channel, msgs in messages_by_channel.items():
                channel_header = f'═══ {channel} ({len(msgs)} сообщений) ═══'
                await message.answer(channel_header)
                
                for msg in msgs:
                    msg_text = (
                        f"🕐 {msg['date'][:19]}\n"
                        f"👁 Просмотры: {msg['views']}\n"
                        f"━━━━━━━━━━━━━━━━\n"
                        f"{msg['text']}\n"
                    )
                    
                    # Разбиваем длинные сообщения
                    if len(msg_text) > 4000:
                        await message.answer(msg_text[:4000] + "...\n[обрезано]")
                    else:
                        await message.answer(msg_text)
                    
                    # Небольшая задержка чтобы не словить rate limit
                    await asyncio.sleep(0.1)
            
            await message.answer(f'✅ Готово! Отправлено {total_messages} сообщений')
            
        finally:
            await reader.stop()
        
    except Exception as e:
        logger.error(f"Error reading channels: {e}", exc_info=True)
        await message.answer(f'❌ Ошибка чтения каналов: {e}')

@router.message(Command('summary'))
async def cmd_summary(message: types.Message):
    """
    Команда для создания AI-выжимки из каналов
    Использование:
        /summary - все каналы
        /summary Tech News - каналы из папки "Tech News"
        /summary news,politics - каналы с несколькими тегами (через запятую без пробелов)
    """
    # Парсим аргументы - берём всё после команды как один тег
    args = message.text.split(maxsplit=1)
    tag_filter = args[1].strip() if len(args) > 1 else None
    
    if tag_filter:
        await message.answer(f'⏳ Создаю AI-выжимку для "{tag_filter}"... (это может занять минуту)')
    else:
        await message.answer('⏳ Создаю AI-выжимку для всех каналов... (это может занять минуту)')
    
    try:
        from telegram_analyzer.src.channel_reader import ChannelReader
        from telegram_analyzer.src.database import ChannelDatabase
        from telegram_analyzer.src.ai_summarizer import AISummarizer
        from config import TELEGRAM_TOKEN
        import os
        
        db = ChannelDatabase()
        reader = ChannelReader(TELEGRAM_TOKEN)
        await reader.start()
        
        try:
            # Если указана папка - получаем каналы напрямую из Telegram
            if tag_filter:
                await message.answer(f'📁 Получаю каналы из папки "{tag_filter}" в Telegram...')
                
                # Получаем список каналов из папки Telegram
                channel_usernames = await reader.folder_manager.get_channels_by_folder(tag_filter)
                
                logger.info(f"get_channels_by_folder returned: {channel_usernames}")
                
                if not channel_usernames:
                    await message.answer(
                        f'❌ Папка "{tag_filter}" не найдена или не содержит каналов с username\n\n'
                        f'💡 Проверьте:\n'
                        f'• Используйте /folders для просмотра папок\n'
                        f'• Каналы должны быть публичными (иметь @username)\n'
                        f'• Проверьте правильность написания имени папки'
                    )
                    return
                
                await message.answer(f'✅ Найдено каналов: {len(channel_usernames)}\n{", ".join(channel_usernames[:5])}{"..." if len(channel_usernames) > 5 else ""}')
                
            else:
                # Без указания папки - получаем ВСЕ каналы из ВСЕХ папок
                await message.answer('📁 Получаю каналы из всех папок в Telegram...')
                
                # Получаем список всех папок
                folders = await reader.folder_manager.list_folders_with_stats()
                
                if not folders:
                    await message.answer(
                        '❌ Папки не найдены\n\n'
                        '💡 Создайте папки в Telegram:\n'
                        'Настройки → Папки → Создать папку'
                    )
                    return
                
                # Собираем каналы из всех папок
                all_channel_usernames = []
                for folder in folders:
                    folder_channels = await reader.folder_manager.get_channels_by_folder(folder['name'])
                    all_channel_usernames.extend(folder_channels)
                
                # Убираем дубликаты
                channel_usernames = list(set(all_channel_usernames))
                
                if not channel_usernames:
                    await message.answer('❌ Каналы с username не найдены ни в одной папке')
                    return
                
                await message.answer(f'✅ Найдено каналов во всех папках: {len(channel_usernames)}')
            
            # Читаем сообщения из всех каналов
            await message.answer(f'📖 Читаю сообщения из {len(channel_usernames)} каналов...')
            
            messages_by_channel = {}
            for channel_username in channel_usernames:
                try:
                    logger.info(f"Reading channel: {channel_username}")
                    messages = await reader.read_channel_messages(channel_username, last_message_id=None)
                    if messages:
                        # Получаем красивое имя канала (username или title)
                        try:
                            chat = await reader.app.get_chat(channel_username)
                            display_name = f"@{chat.username}" if chat.username else chat.title
                        except:
                            display_name = channel_username
                        
                        messages_by_channel[display_name] = messages
                        logger.info(f"✅ Read {len(messages)} messages from {display_name}")
                    else:
                        logger.info(f"⚠️ No messages from {channel_username} in last 24h")
                except Exception as e:
                    logger.error(f"❌ Error reading {channel_username}: {e}", exc_info=True)
                    continue
            
            if not messages_by_channel:
                await message.answer('📭 Нет новых сообщений за последние 24 часа')
                return
            
            await message.answer(f'✅ Прочитано сообщений: {sum(len(msgs) for msgs in messages_by_channel.values())}')
            
            # Определяем модель AI из .env
            ai_model = os.getenv('AI_MODEL', 'qwen2.5:7b')
            
            # Создаем AI выжимку через Ollama
            summarizer = AISummarizer(model=ai_model)
            
            await message.answer(f'🤖 Анализирую {len(messages_by_channel)} каналов с помощью Ollama ({ai_model})...')
            
            summary = await summarizer.summarize_all_channels(messages_by_channel)
            
            # ИСПРАВЛЕНИЕ JRVS-039: Проверяем что выжимка не пустая
            # Если все каналы были пропущены (бесполезные посты), не отправляем пустую выжимку
            if summary.strip() == "🤖 AI Выжимка за 24 часа" or len(summary.strip()) < 50:
                await message.answer('📭 Нет полезных постов за последние 24 часа\n\n💡 Все сообщения оказались бесполезными (только эмодзи/приветствия)')
                return
            
            # JRVS-008.2: Применяем форматирование к выжимке
            summary_html = _apply_telegram_formatting(summary)
            
            # Разбиваем длинные выжимки на части (Telegram лимит 4096 символов)
            if len(summary_html) > 4000:
                parts = [summary_html[i:i+4000] for i in range(0, len(summary_html), 4000)]
                for i, part in enumerate(parts, 1):
                    try:
                        await message.answer(f"{part}\n\n[Часть {i}/{len(parts)}]", parse_mode="HTML")
                    except Exception as e:
                        logger.warning(f"HTML parse failed for part {i}: {e}")
                        # Пробуем без форматирования
                        plain_part = summary[i*4000:(i+1)*4000]
                        await message.answer(f"{plain_part}\n\n[Часть {i}/{len(parts)}]")
                    await asyncio.sleep(0.5)
            else:
                try:
                    logger.info(f"Sending HTML to Telegram (length={len(summary_html)})")
                    logger.info(f"HTML preview: {summary_html[:500]}")
                    logger.info(f"Contains <a href>: {'<a href=' in summary_html}")
                    await message.answer(summary_html, parse_mode="HTML")
                except Exception as e:
                    logger.error(f"HTML parse failed: {e}")
                    logger.error(f"Failed HTML: {summary_html[:500]}")
                    # Пробуем без форматирования
                    await message.answer(summary)
            
            # Сохраняем в кэш (если канал в БД)
            from datetime import date
            today = date.today().isoformat()
            for channel in messages_by_channel.keys():
                try:
                    await db.save_summary(channel, summary, len(messages_by_channel[channel]), today)
                except:
                    pass  # Канал может не быть в БД
            
            await message.answer('✅ Выжимка готова!')
            
        finally:
            await reader.stop()
        
    except Exception as e:
        logger.error(f"Error creating AI summary: {e}", exc_info=True)
        await message.answer(
            f'❌ Ошибка создания AI-выжимки: {e}\n\n'
            f'💡 Проверьте:\n'
            f'• Ollama запущен: `ollama serve`\n'
            f'• Модель загружена: `ollama list`\n'
            f'• В .env указано: AI_MODEL=qwen2.5:7b'
        )


def _apply_telegram_formatting(text: str) -> str:
    """
    Применяет минимальное HTML форматирование к выжимке
    JRVS-008.2: Модель уже возвращает корректный HTML с тегами <b>, <a href> и т.д.
    
    ИСПРАВЛЕНИЕ JRVS-061: Модель генерирует ГОТОВЫЕ <a href> теги!
    НЕ НУЖНА конвертация Markdown → HTML, модель уже это сделала!
    
    Применяет теги только к:
    - Заголовкам каналов (═══ Канал ═══) - ТОЛЬКО если они ещё не обёрнуты в <b>
    
    ВСЁ ОСТАЛЬНОЕ ФОРМАТИРОВАНИЕ УЖЕ СДЕЛАЛА МОДЕЛЬ!
    """
    import re
    from loguru import logger
    
    # Проверяем что модель вернула HTML теги
    has_html_links = '<a href=' in text
    has_bold = '<b>' in text
    logger.info(f"Checking HTML formatting: has <a href>: {has_html_links}, has <b>: {has_bold}")
    
    # МОДЕЛЬ УЖЕ ВОЗВРАЩАЕТ <a href> ТЕГИ!
    # НЕ НУЖНА конвертация [текст](url) → это вызывает проблемы!
    # Если модель генерирует Markdown ссылки - это баг промпта, а не проблема конвертации
    original_text = text
    
    # ИСПРАВЛЕНИЕ JRVS-061: Модель КОПИРУЕТ полные теги <a href> из постов!
    # НЕ НУЖНА конвертация [текст](url), это вызывает дубликаты и проблемы!
    # Если в тексте есть Markdown [текст](url) - это баг промпта, логируем предупреждение
    
    has_markdown = bool(re.search(r'\[.+?\]\(.+?\)', text))
    if has_markdown:
        logger.error(f"❌ МОДЕЛЬ НАРУШИЛА ИНСТРУКЦИИ! Найден Markdown [текст](url) вместо <a href>!")
        logger.error(f"   Проверьте промпт SYSTEM_PROMPT в ai_summarizer.py")
        logger.error(f"   Текст с Markdown: {text[:500]}")
    
    # Проверяем итоговый результат
    has_final_links = '<a href=' in text
    has_final_bold = '<b>' in text
    
    if has_final_links:
        logger.info(f"✅ Final HTML contains <a href> tags: {has_final_links}")
    if not has_html_links and not has_final_links:
        logger.warning(f"⚠️ NO HTML links in input OR output - check if model copied <a href> tags correctly!")
    
    logger.info(f"HTML formatting summary: <a href>={has_final_links}, <b>={has_final_bold}")
    
    return text

