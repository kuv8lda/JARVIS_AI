"""
Тест для валидации функции _validate_links()
JRVS-008.4: Проверка что галлюцинированные ссылки удаляются
"""

# Симуляция окружения
class MockLogger:
    def info(self, msg): print(f"INFO: {msg}")
    def debug(self, msg): print(f"DEBUG: {msg}")
    def warning(self, msg): print(f"WARNING: {msg}")

logger = MockLogger()

def validate_links(summary: str, original_messages: list) -> str:
    """Копия функции из ai_summarizer.py для тестирования"""
    import re
    
    # Собираем все оригинальные URL
    original_urls = set()
    for msg in original_messages:
        for entity in msg.get('entities', []):
            entity_type = entity.get('type', '')
            
            if entity_type in ['text_link', 'textlink']:
                url = entity.get('url', '')
                if url:
                    original_urls.add(url)
                    logger.debug(f"Found original URL: {url}")
            
            if entity_type == 'url':
                text = msg.get('text', '')
                offset = entity.get('offset', 0)
                length = entity.get('length', 0)
                url_text = text[offset:offset + length]
                original_urls.add(url_text)
                logger.debug(f"Found original URL: {url_text}")
    
    logger.info(f"Original URLs in messages: {original_urls}")
    
    def check_url(match):
        link_text = match.group(1)
        url = match.group(2)
        
        if url in original_urls:
            logger.debug(f"Valid link: {url}")
            return match.group(0)
        
        logger.warning(f"AI hallucinated link: {url} (not in original messages)")
        logger.warning(f"Removing hallucinated link, keeping text: {link_text}")
        return link_text
    
    validated_summary = re.sub(r'\[([^\]]+)\]\(([^\)]+)\)', check_url, summary)
    return validated_summary


# ТЕСТ 1: Оригинальная ссылка сохраняется
print("=" * 60)
print("ТЕСТ 1: Оригинальная ссылка должна сохраниться")
print("=" * 60)

original_messages = [
    {
        'text': 'Смотри упражнения на спину',
        'entities': [
            {
                'type': 'text_link',  # Нормализованное имя после обработки
                'offset': 7,
                'length': 20,
                'url': 'https://youtube.com/watch?v=ABC123'
            }
        ]
    }
]

ai_summary = "• КАК: смотри [упражнения на спину](https://youtube.com/watch?v=ABC123)"
result = validate_links(ai_summary, original_messages)

print(f"\nВход: {ai_summary}")
print(f"Выход: {result}")
print(f"✅ PASS" if result == ai_summary else f"❌ FAIL")


# ТЕСТ 2: Галлюцинированная ссылка удаляется
print("\n" + "=" * 60)
print("ТЕСТ 2: Галлюцинированная ссылка должна удалиться")
print("=" * 60)

ai_summary_hallucinated = "• КАК: смотри [упражнения на спину](https://youtube.com/watch?v=dQw4w9WgXcQ)"
result = validate_links(ai_summary_hallucinated, original_messages)

expected = "• КАК: смотри упражнения на спину"
print(f"\nВход: {ai_summary_hallucinated}")
print(f"Выход: {result}")
print(f"Ожидалось: {expected}")
print(f"✅ PASS" if result == expected else f"❌ FAIL")


# ТЕСТ 3: Несколько ссылок - одна галлюцинация
print("\n" + "=" * 60)
print("ТЕСТ 3: Смешанные ссылки (1 валидная, 1 галлюцинация)")
print("=" * 60)

original_messages_multi = [
    {
        'text': 'Читай статью и смотри видео',
        'entities': [
            {
                'type': 'text_link',
                'offset': 6,
                'length': 6,
                'url': 'https://example.com/article'
            },
            {
                'type': 'text_link',
                'offset': 21,
                'length': 5,
                'url': 'https://youtube.com/watch?v=REAL123'
            }
        ]
    }
]

ai_summary_mixed = (
    "• [статья](https://example.com/article)\n"
    "• [видео](https://youtube.com/watch?v=FAKE456)"
)

result = validate_links(ai_summary_mixed, original_messages_multi)
expected_mixed = "• [статья](https://example.com/article)\n• видео"

print(f"\nВход: {ai_summary_mixed}")
print(f"Выход: {result}")
print(f"Ожидалось: {expected_mixed}")
print(f"✅ PASS" if result == expected_mixed else f"❌ FAIL")


# ТЕСТ 4: Нет ссылок в оригинале, AI добавила
print("\n" + "=" * 60)
print("ТЕСТ 4: AI добавила ссылку где её не было")
print("=" * 60)

original_no_links = [
    {
        'text': 'Делай 5 упражнений на спину',
        'entities': []
    }
]

ai_summary_fake = "• КАК: [подробнее](https://example.com)"
result = validate_links(ai_summary_fake, original_no_links)
expected_no_link = "• КАК: подробнее"

print(f"\nВход: {ai_summary_fake}")
print(f"Выход: {result}")
print(f"Ожидалось: {expected_no_link}")
print(f"✅ PASS" if result == expected_no_link else f"❌ FAIL")

print("\n" + "=" * 60)
print("Тестирование завершено!")
print("=" * 60)
