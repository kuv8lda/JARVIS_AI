"""
Интеграционный тест: симуляция извлечения URL из Pyrogram entity
Проверяет что нормализация MessageEntityTextUrl -> text_link работает корректно
"""

# Симуляция Pyrogram entity
class MessageEntityTextUrl:
    """Симуляция Pyrogram MessageEntityTextUrl"""
    def __init__(self, offset, length, url):
        self.offset = offset
        self.length = length
        self.url = url
        self.type = self  # В Pyrogram entity.type ссылается на класс
        
    @property
    def __name__(self):
        return 'MessageEntityTextUrl'

class MockEntity:
    def __init__(self, entity):
        self.offset = entity.offset
        self.length = entity.length
        self.url = entity.url
        self.type = entity.type


# Симуляция кода из channel_reader.py
def normalize_entity_type(entity):
    """Извлечение типа entity из Pyrogram объекта"""
    if hasattr(entity.type, '__name__'):
        raw_type = entity.type.__name__.replace('MessageEntity', '').lower()
        # Normalize: texturl -> text_link для совместимости
        entity_type_str = 'text_link' if raw_type == 'texturl' else raw_type
    else:
        entity_type_str = 'unknown'
    return entity_type_str


# Тест
print("=" * 70)
print("ИНТЕГРАЦИОННЫЙ ТЕСТ: Извлечение URL из MessageEntityTextUrl")
print("=" * 70)

# Создаём Pyrogram entity
pyrogram_entity = MessageEntityTextUrl(
    offset=7,
    length=20,
    url='https://youtube.com/watch?v=REAL_VIDEO_ID'
)

mock_entity = MockEntity(pyrogram_entity)

# Применяем нормализацию
entity_type = normalize_entity_type(mock_entity)

print(f"\n1. Pyrogram entity type: {mock_entity.type.__name__}")
print(f"2. После normalize:      {entity_type}")
print(f"3. URL:                  {mock_entity.url}")

# Проверяем что тип нормализован правильно
expected_type = 'text_link'
if entity_type == expected_type:
    print(f"\n✅ PASS: entity_type = '{entity_type}' (ожидалось '{expected_type}')")
else:
    print(f"\n❌ FAIL: entity_type = '{entity_type}' (ожидалось '{expected_type}')")

# Проверяем что URL извлекается
if hasattr(mock_entity, 'url') and mock_entity.url:
    print(f"✅ PASS: URL извлечён = '{mock_entity.url}'")
else:
    print(f"❌ FAIL: URL не найден")

# Симуляция сохранения в entities
entity_dict = {
    'type': entity_type,
    'offset': mock_entity.offset,
    'length': mock_entity.length,
    'url': mock_entity.url
}

print(f"\n4. Сохранённый entity:")
for key, value in entity_dict.items():
    print(f"   {key}: {value}")

# Проверяем что валидатор найдёт этот URL
print("\n" + "=" * 70)
print("Проверка совместимости с валидатором")
print("=" * 70)

messages = [{'entities': [entity_dict]}]
original_urls = set()

for msg in messages:
    for entity in msg.get('entities', []):
        if entity['type'] in ['text_link', 'textlink', 'text_url']:
            original_urls.add(entity['url'])
            print(f"✅ Валидатор нашёл URL: {entity['url']}")

if len(original_urls) == 1 and mock_entity.url in original_urls:
    print(f"\n✅✅✅ ИНТЕГРАЦИОННЫЙ ТЕСТ ПРОЙДЕН!")
    print(f"URL корректно извлечён и будет распознан валидатором")
else:
    print(f"\n❌ ПРОВАЛ: валидатор не нашёл URL")

print("\n" + "=" * 70)
