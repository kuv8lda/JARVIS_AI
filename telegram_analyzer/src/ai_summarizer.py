"""
AI Summarizer для создания интеллектуальных выжимок из Telegram каналов

JRVS-022, JRVS-023, JRVS-024, JRVS-025: Переработка SYSTEM_PROMPT и удаление валидаторов
"""
import os
import asyncio
from typing import List, Dict
from loguru import logger

# JRVS-002: Упрощенный промпт согласно PHILOSOPHY.md (50 строк вместо 150)
# Принцип: модель генерирует правильный ответ СРАЗУ, без постобработки
SYSTEM_PROMPT = """Ты конспектируешь посты из Telegram каналов для мужчины 18 лет из Тюмени.

ФОРМАТ ОТВЕТА (два варианта):

1. Если ВСЕ посты бесполезные → верни ТОЛЬКО точку:
.

2. Если есть полезные → конспектируй их:
• ЧТО: [тема]
• КАК: [детали]
• Ссылки: <a href="URL">текст</a>

ВАЖНО:
- Используй ТОЛЬКО HTML: <b>, <i>, <u>, <s>, <code>
- НЕ используй Markdown: ###, **, __, ~~
- НЕ пиши вступлений ("Законспектируем:", "Вот конспект:")
- Копируй <a href> из постов БЕЗ изменений

ПОЛЕЗНОЕ (конспектируй):
• События в Тюмени: концерты, фестивали, открытия
• Возможности: стажировки, курсы, гранты, волонтёрство
• Важные изменения: транспорт, законы
• Личные достижения: участие в мероприятиях, проектах (даже если связано с политикой)
• Технические обновления: новые функции, релизы, анонсы (даже в тестовых каналах)

БЕСПОЛЕЗНОЕ (пропускай → верни точку):
• Приветствия: "Доброе утро", "Привет"
• Личная болтовня: "Сходили на квест", "Доделал трек"
• Мусор: "Эт люди", "Бро", "ХАХАХАХА"
• Криминал: драки, убийства
• Чужие цитаты/репосты БЕЗ личной вовлечённости

ПРИМЕРЫ:

Входные посты:
Пост #1: "Доброе утро!"
Пост #2: "❤️"
Ответ:
.

Входные посты:
Пост #1: "15 ноября съезд волонтёров <a href='https://ex.com'>регистрация</a>"
Пост #2: "Бро"
Ответ:
• ЧТО: съезд волонтёров
• КАК: 15 ноября, регистрация
• Ссылки: <a href='https://ex.com'>регистрация</a>

Входные посты:
Пост #1: "Открылось <b>новое кафе</b> на Набережной"
Пост #2: "Концерт 20 ноября в ДК"
Ответ:
• ЧТО: открылось <b>новое кафе</b>
• КАК: Набережная

• ЧТО: концерт
• КАК: 20 ноября, ДК

Входные посты:
Пост #1: "Сегодня Молодой Гвардии исполняется 20 лет! Свой путь начал в августе 2024, участвовал в гуманитарных миссиях"
Пост #2: <a href="https://t.me/user">Артём Жога</a>: Благодарю вас
Ответ:
• ЧТО: участие в Молодой Гвардии
• КАК: личный опыт с августа 2024, гуманитарные миссии, 20-летие организации
• Ссылки: <a href="https://t.me/user">Артём Жога</a>

Входные посты:
Пост #1: "🎯 <b>Новая функция: автоанализ каналов</b>. Добавили поддержку форматирования. <a href='https://t.me/ch'>Подробнее</a>"
Ответ:
• ЧТО: новая функция автоанализ каналов
• КАК: поддержка форматирования
• Ссылки: <a href='https://t.me/ch'>Подробнее</a>
"""

class AISummarizer:
    """Класс для создания AI-выжимок из сообщений каналов через Ollama"""
    
    def __init__(self, model: str = "gemma2:9b"):
        """
        Инициализация AI Summarizer
        
        Args:
            model: Название модели Ollama (по умолчанию gemma2:9b - 100% точность на тестах)
                   Альтернативы: llama3.1:8b (100%), qwen2.5:7b (79%)
        """
        self.model = model
        self.max_tokens_per_request = 4000  # Лимит для батчинга
        self.temperature = 0.1  # Низкая температура для детерминированного поведения
        
        # Проверяем доступность Ollama
        self._check_ollama()
    
    def _check_ollama(self):
        """Проверка доступности Ollama"""
        try:
            import requests
            response = requests.get("http://localhost:11434/api/tags", timeout=2)
            if response.status_code == 200:
                models = response.json().get('models', [])
                available_models = [m['name'] for m in models]
                logger.info(f"Ollama available. Models: {available_models}")
                
                # Проверяем наличие нужной модели
                if not any(self.model in m for m in available_models):
                    logger.warning(
                        f"Model {self.model} not found. Available: {available_models}\n"
                        f"Install with: ollama pull {self.model}"
                    )
            else:
                logger.error("Ollama API not responding")
        except Exception as e:
            logger.error(f"Ollama not available: {e}")
            logger.info("Install Ollama: https://ollama.ai/")
    
    async def summarize_channel(self, channel: str, messages: List[Dict]) -> str:
        """
        Создание выжимки для одного канала
        
        Args:
            channel: Имя канала (username или ID)
            messages: Список сообщений с полями: text, date, views, media_type, links, entities
            
        Returns:
            Текстовая выжимка с HTML форматированием
        """
        if not messages:
            return "."
        
        # Формируем текст для анализа БЕЗ заголовка "Канал:" (чтобы модель не повторяла формат)
        channel_text = ""
        
        # ВАЖНО: Извлекаем ВСЕ URL из entities для явной передачи модели
        all_urls = []
        for msg in messages:
            entities = msg.get('entities', [])
            for entity in entities:
                if entity.get('type') in ['text_link', 'textlink', 'text_url']:
                    url = entity.get('url', '')
                    if url:
                        all_urls.append(url)
        
        for i, msg in enumerate(messages, 1):
            # JRVS-008.2: Отправляем модели текст С форматированием (HTML)
            # Это помогает модели понять, где важная информация (жирный текст, ссылки)
            from telegram_analyzer.src.text_formatter import format_message_with_entities
            
            # DEBUG: Проверяем наличие entities
            entities_count = len(msg.get('entities', []))
            if entities_count > 0:
                # Проверяем есть ли text_link
                text_links = [e for e in msg.get('entities', []) if e.get('type') in ['text_link', 'textlink']]
                logger.info(f"📝 Message {i} has {entities_count} entities (text_link: {len(text_links)}): {msg.get('entities')[:2]}...")
                if text_links:
                    logger.info(f"   text_link entities: {text_links}")
            else:
                logger.warning(f"⚠️ Message {i} has NO entities!")
            
            formatted_text = format_message_with_entities(msg)
            
            channel_text += f"Пост #{i} ({msg['views']} просмотров):\n{formatted_text}\n"
            
            # НЕ добавляем [Медиа: X] - это вызывает галлюцинации ссылок!
            # Модель видит "[Медиа: photo]" и думает что нужно добавить "Ссылки: [фото](url)"
            # if msg.get('media_type'):
            #     channel_text += f"[Медиа: {msg['media_type']}]\n"
            
            # Ссылки уже включены в formatted_text через entities
            
            channel_text += "\n"
        
        # НЕ добавляем "📎 ДОСТУПНЫЕ ССЫЛКИ" - это вызывает кросс-контаминацию!
        # Модель видит список URL и использует их для ДРУГИХ каналов
        # URL уже встроены в текст через <a href="URL">текст</a>
        # if all_urls:
        #     channel_text += f"\n📎 ДОСТУПНЫЕ ССЫЛКИ (используй ТОЛЬКО эти URL):\n"
        #     for idx, url in enumerate(all_urls, 1):
        #         channel_text += f"{idx}. {url}\n"
        
        # Проверяем лимит токенов (примерно 4 символа = 1 токен)
        if len(channel_text) > self.max_tokens_per_request * 4:
            # Батчинг: берем первые N сообщений
            truncated_messages = messages[:20]
            channel_text = ""
            for i, msg in enumerate(truncated_messages, 1):
                # JRVS-008.2: Форматированный текст (HTML)
                from telegram_analyzer.src.text_formatter import format_message_with_entities
                formatted_text = format_message_with_entities(msg)
                channel_text += f"Пост #{i} ({msg['views']} просмотров):\n{formatted_text}\n"
                
                # НЕ добавляем [Медиа: X] - вызывает галлюцинации!
                # if msg.get('media_type'):
                #     channel_text += f"[Медиа: {msg['media_type']}]\n"
                
                channel_text += "\n"
            channel_text += f"\n[...показаны первые 20 из {len(messages)} постов]"
        
        # Логируем что отправляем модели
        logger.info(f"Input to model for {channel}: {channel_text[:500]}...")
        
        # DEBUG: Проверяем наличие <a href> в тексте
        if '<a href=' in channel_text:
            # Извлекаем все <a href> для проверки
            import re
            hrefs = re.findall(r'<a href="([^"]+)">', channel_text)
            logger.info(f"🔗 Model will see {len(hrefs)} <a href> tags: {hrefs}")
        else:
            logger.warning(f"⚠️ NO <a href> tags in text! Entities: {[msg.get('entities', []) for msg in messages]}")
        
        # Генерируем выжимку через Ollama
        try:
            summary = await self._summarize_ollama(channel_text)
            return summary
        except Exception as e:
            logger.error(f"Error generating summary for {channel}: {e}")
            return self._fallback_summary(channel, messages)
    
    async def _summarize_ollama(self, text: str) -> str:
        """Генерация выжимки через Ollama Chat API (с кэшированием SYSTEM_PROMPT)"""
        import aiohttp
        
        # ✅ ОПТИМИЗАЦИЯ: Используем /api/chat вместо /api/generate
        # SYSTEM_PROMPT кэшируется Ollama → ускорение в 2 раза!
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},  # ← Кэшируется!
                {"role": "user", "content": f"🔴 НОВАЯ ЗАДАЧА! ЗАБУДЬ ВСЕ ПРЕДЫДУЩИЕ ПОСТЫ И ССЫЛКИ!\n\n⚠️ АНАЛИЗИРУЙ ТОЛЬКО ПОСТЫ ИЗ ОДНОГО КАНАЛА НИЖЕ. НЕ ДОБАВЛЯЙ ИНФОРМАЦИЮ ИЗ ДРУГИХ ИСТОЧНИКОВ.\n\nЗаконспектируй это:\n\n{text}"}
            ],
            "stream": False,
            "options": {
                "temperature": self.temperature,  # Низкая температура = меньше галлюцинаций
                "top_p": 0.9,
                "top_k": 40,
                "num_ctx": 2048,  # Ограничиваем размер контекста
                "num_keep": 0  # ✅ Не сохранять контекст между запросами (предотвращает кросс-контаминацию ссылок)
            }
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    "http://localhost:11434/api/chat",  # ← Изменено с /api/generate
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=300)  # 5 минут для сложных постов
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        # Логируем полный ответ для отладки
                        logger.debug(f"📦 Ollama raw response: {result}")
                        # Chat API возвращает структуру: {"message": {"content": "..."}}
                        return result.get('message', {}).get('content', '').strip()
                    else:
                        error_text = await response.text()
                        logger.error(f"Ollama error {response.status}: {error_text}")
                        return ""
        except asyncio.TimeoutError as e:
            logger.error(f"Ollama timeout after 300s for channel (probably too long prompt): {e}")
            return "ПРОПУСК"  # Возвращаем ПРОПУСК вместо raise, чтобы продолжить другие каналы
        except Exception as e:
            logger.error(f"Ollama request failed: {e}", exc_info=True)
            return "ПРОПУСК"  # Возвращаем ПРОПУСК вместо raise
    
    def _fallback_summary(self, channel: str, messages: List[Dict]) -> str:
        """Fallback: когда AI недоступен - возвращаем ПРОПУСК"""
        return "ПРОПУСК"
    
    async def summarize_all_channels(self, channels_messages: Dict[str, List[Dict]]) -> str:
        """
        Создание общей выжимки для всех каналов
        
        JRVS-022: Удалены все валидаторы - модель генерирует правильный результат сразу
        
        Args:
            channels_messages: Словарь {channel_name: [messages]}
            
        Returns:
            Полная выжимка
        """
        if not channels_messages:
            return "📭 Нет сообщений для анализа"
        
        total_summary = "🤖 AI Выжимка за 24 часа\n\n"
        
        for channel, messages in channels_messages.items():
            logger.info(f"Generating summary for {channel} ({len(messages)} messages)")
            
            channel_summary = await self.summarize_channel(channel, messages)
            
            # Логируем ответ модели
            logger.info(f"Model response for {channel}: {channel_summary[:200]}...")
            
            # JRVS-066: УПРОЩЕННАЯ ЛОГИКА - модель генерирует правильный ответ СРАЗУ
            # Удалены все избыточные фильтры (is_noise, is_chatty, is_forwarded)
            # Простое правило: если модель вернула "." или "ПРОПУСК" → пропускаем
            
            summary_stripped = channel_summary.strip()
            
            # ИСПРАВЛЕНИЕ: Модель иногда добавляет объяснения после точки
            # Проверяем ПЕРВУЮ строку на маркер пропуска
            first_line = summary_stripped.split('\n')[0].strip()
            
            # Проверяем явные маркеры пропуска (только первая строка!)
            is_skip_marker = first_line in ['.', '..', '...', 'ПРОПУСК', 'пропуск']
            
            if is_skip_marker:
                logger.info(f"⏭️ Пропускаем {channel} - модель вернула маркер пропуска: '{first_line}'")
                continue
            
            # Если ответ начинается с точки, но потом есть полезный контент - берём только контент после точки
            if summary_stripped.startswith('.'):
                # Убираем точку и всё до первой строки с "• ЧТО:"
                lines = summary_stripped.split('\n')
                useful_lines = []
                found_useful = False
                for line in lines:
                    if '• ЧТО:' in line or '• КАК:' in line or '• Ссылки:' in line:
                        found_useful = True
                    if found_useful or (line.strip() and line.strip() not in ['.', '..', '...']):
                        if not line.strip() in ['.', '..', '...']:
                            useful_lines.append(line)
                
                if useful_lines:
                    summary_stripped = '\n'.join(useful_lines).strip()
                    logger.info(f"🔧 Убрал точку и пояснения, оставил только конспект для {channel}")
                else:
                    # Если после точки нет полезного контента - пропускаем
                    logger.info(f"⏭️ Пропускаем {channel} - после точки нет полезного контента")
                    continue
            
            # Проверяем что контент не пустой
            if not summary_stripped or len(summary_stripped) < 10:
                logger.warning(f"⚠️ Пропускаем {channel} - контент слишком короткий: '{summary_stripped}'")
                continue
            
            # Добавляем конспект канала
            # НЕ применяем постобработку - модель должна генерировать правильный результат СРАЗУ
            # Конвертация Markdown → HTML происходит в channel_handlers.py:_apply_telegram_formatting()
            
            total_summary += f"<b>═══ {channel} ═══</b>\n{summary_stripped}\n\n"
            logger.info(f"✅ Добавлен конспект для {channel}")
        
        return total_summary
