"""
Утилита для конвертации Telegram entities в HTML форматирование
JRVS-008.2: Markdown форматирование через Telegram API
"""
import html
from typing import List, Dict


def entities_to_html(text: str, entities: List[Dict]) -> str:
    """
    Конвертирует текст с entities в HTML форматирование для Telegram
    
    Args:
        text: Исходный текст сообщения
        entities: Список entities с полями: type, offset, length, url (опционально)
        
    Returns:
        Текст с HTML тегами
        
    Поддерживаемые типы entities:
    - bold: <b>текст</b>
    - italic: <i>текст</i>
    - underline: <u>текст</u>
    - strikethrough: <s>текст</s>
    - code: <code>текст</code>
    - pre: <pre>текст</pre>
    - text_link: <a href="url">текст</a>
    - url: <a href="url">url</a>
    - blockquote: <blockquote>текст</blockquote>
    """
    if not entities:
        return html.escape(text)
    
    # Сортируем entities по offset (от начала к концу)
    sorted_entities = sorted(entities, key=lambda e: e['offset'])
    
    # Собираем результат, вставляя теги по ходу
    result = []
    last_offset = 0
    
    for entity in sorted_entities:
        entity_type = entity['type']
        offset = entity['offset']
        length = entity['length']
        
        # Добавляем текст до entity (экранированный)
        if offset > last_offset:
            result.append(html.escape(text[last_offset:offset]))
        
        # Извлекаем текст entity
        entity_text = text[offset:offset + length]
        
        # Экранируем HTML символы в тексте
        escaped_text = html.escape(entity_text)
        
        # Определяем HTML теги
        if entity_type == 'bold':
            formatted = f"<b>{escaped_text}</b>"
        elif entity_type == 'italic':
            formatted = f"<i>{escaped_text}</i>"
        elif entity_type == 'underline':
            formatted = f"<u>{escaped_text}</u>"
        elif entity_type == 'strikethrough':
            formatted = f"<s>{escaped_text}</s>"
        elif entity_type == 'code':
            formatted = f"<code>{escaped_text}</code>"
        elif entity_type == 'pre':
            # Pre может иметь язык программирования
            language = entity.get('language', '')
            if language:
                formatted = f"<pre><code class='language-{language}'>{escaped_text}</code></pre>"
            else:
                formatted = f"<pre>{escaped_text}</pre>"
        elif entity_type in ['text_link', 'textlink', 'text_url']:  # Поддерживаем все варианты
            # Текстовая ссылка с URL
            url = entity.get('url', '')
            if url:
                formatted = f'<a href="{html.escape(url)}">{escaped_text}</a>'
                # DEBUG
                import logging
                logger = logging.getLogger(__name__)
                logger.debug(f"🔗 Converting {entity_type}: text='{escaped_text}', url='{url}' -> {formatted}")
            else:
                formatted = escaped_text
                # DEBUG
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(f"⚠️ {entity_type} entity has NO url field! Entity: {entity}")
        elif entity_type == 'url':
            # Обычная URL ссылка (делаем кликабельной)
            formatted = f'<a href="{html.escape(entity_text)}">{escaped_text}</a>'
        elif entity_type == 'blockquote':
            formatted = f"<blockquote>{escaped_text}</blockquote>"
        elif entity_type in ['mention', 'hashtag', 'bot_command', 'email', 'phone_number']:
            # Эти типы оставляем как есть (без форматирования)
            formatted = escaped_text
        else:
            # Неизвестный тип - оставляем как есть
            formatted = escaped_text
        
        # Добавляем форматированный текст
        result.append(formatted)
        last_offset = offset + length
    
    # Добавляем оставшийся текст после последнего entity
    if last_offset < len(text):
        result.append(html.escape(text[last_offset:]))
    
    return ''.join(result)


def escape_markdown_v2(text: str) -> str:
    """
    Экранирует специальные символы для MarkdownV2 в Telegram
    
    Специальные символы: _*[]()~`>#+-=|{}.!
    """
    special_chars = '_*[]()~`>#+-=|{}.!\\'
    escaped_text = text
    for char in special_chars:
        escaped_text = escaped_text.replace(char, f'\\{char}')
    return escaped_text


def entities_to_markdown_v2(text: str, entities: List[Dict]) -> str:
    """
    Конвертирует текст с entities в MarkdownV2 форматирование для Telegram
    
    Args:
        text: Исходный текст сообщения
        entities: Список entities
        
    Returns:
        Текст с MarkdownV2 форматированием
        
    Примечание: MarkdownV2 сложнее в использовании из-за необходимости экранирования.
    Рекомендуется использовать HTML форматирование (entities_to_html).
    """
    if not entities:
        return escape_markdown_v2(text)
    
    # Сортируем entities по offset
    sorted_entities = sorted(entities, key=lambda e: e['offset'], reverse=True)
    
    result = list(text)
    
    for entity in sorted_entities:
        entity_type = entity['type']
        offset = entity['offset']
        length = entity['length']
        
        entity_text = text[offset:offset + length]
        escaped_text = escape_markdown_v2(entity_text)
        
        # Определяем Markdown V2 форматирование
        if entity_type == 'bold':
            formatted = f"*{escaped_text}*"
        elif entity_type == 'italic':
            formatted = f"_{escaped_text}_"
        elif entity_type == 'underline':
            formatted = f"__{escaped_text}__"
        elif entity_type == 'strikethrough':
            formatted = f"~{escaped_text}~"
        elif entity_type == 'code':
            formatted = f"`{entity_text}`"  # Код не экранируется
        elif entity_type == 'pre':
            language = entity.get('language', '')
            if language:
                formatted = f"```{language}\n{entity_text}\n```"
            else:
                formatted = f"```\n{entity_text}\n```"
        elif entity_type == 'text_link':
            url = entity.get('url', '')
            if url:
                formatted = f"[{escaped_text}]({url})"
            else:
                formatted = escaped_text
        elif entity_type == 'url':
            formatted = f"[{escaped_text}]({entity_text})"
        else:
            formatted = escaped_text
        
        result[offset:offset + length] = list(formatted)
    
    return ''.join(result)


# Для обратной совместимости
def format_message_with_entities(msg: Dict) -> str:
    """
    Форматирует сообщение с entities в HTML
    
    Args:
        msg: Словарь с полями 'text' и 'entities' (опционально)
        
    Returns:
        HTML форматированный текст
    """
    text = msg.get('text', '')
    entities = msg.get('entities', [])
    
    # DEBUG: Логируем что получили
    import logging
    logger = logging.getLogger(__name__)
    
    if entities:
        # Проверяем есть ли text_link
        text_links = [e for e in entities if e.get('type') in ['text_link', 'textlink']]
        if text_links:
            logger.info(f"🔗 format_message: Found {len(text_links)} text_link entities with URLs: {[e.get('url') for e in text_links]}")
        
        result = entities_to_html(text, entities)
        
        # Проверяем что в результате есть <a href>
        if '<a href=' in result:
            logger.info(f"✅ format_message: Result contains <a href> tags")
        elif text_links:
            logger.error(f"❌ format_message: Had text_link entities but NO <a href> in result!")
            logger.error(f"   Entities: {text_links}")
            logger.error(f"   Result preview: {result[:200]}")
        
        return result
    else:
        return html.escape(text)
