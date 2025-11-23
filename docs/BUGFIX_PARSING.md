# Исправления парсинга команд с пробелами в тегах

## Проблема

Команды `/summary Tech News` и `/read_channels Tech News` не работали, потому что:
1. Парсинг разбивал "Tech News" на два аргумента
2. При распаковке кортежей ожидалось 2 значения, а получали 3 (добавили tags)

## Исправления

### 1. Парсинг команд (channel_handlers.py)

**Было:**
```python
args = message.text.split()  # Разбивает "Tech News" на ["Tech", "News"]
tag_filter = args[1] if len(args) > 1 else None
```

**Стало:**
```python
args = message.text.split(maxsplit=1)  # Только первый пробел: ["/summary", "Tech News"]
tag_filter = args[1].strip() if len(args) > 1 else None
```

### 2. Множественные теги (channel_handlers.py)

**Логика:**
- `Tech News` → один тег с пробелами
- `news,tech,business` → три тега БЕЗ пробелов (запятая без пробелов!)

**Код:**
```python
if tag_filter and ',' in tag_filter and ' ' not in tag_filter:
    # Множественные теги: tech,news,politics
    tags = [t.strip() for t in tag_filter.split(',')]
    # ... обработка множественных тегов
else:
    # Один тег (может содержать пробелы: "Tech News")
    channels = await db.get_active_channels(tag=tag_filter)
```

### 3. Распаковка кортежей (channel_reader.py)

**Было:**
```python
for (channel_username, _), messages in zip(batch, results):
    # Ожидали (username, last_msg_id), но в БД теперь (username, last_msg_id, tags)
```

**Стало:**
```python
for channel_data, messages in zip(batch, results):
    channel_username = channel_data[0]  # Берём только username
```

### 4. Улучшенное логирование (folder_manager.py)

Добавили debug логи для диагностики:
- Количество папок
- Типы фильтров
- Обработка DialogFilterDefault

### 5. Убрали упоминание OpenAI

**Было:**
```
• Ollama: запустите `ollama serve`
• OpenAI: установите OPENAI_API_KEY в .env
```

**Стало:**
```
• Ollama запущен: `ollama serve`
• Модель загружена: `ollama list`
• В .env указано: AI_PROVIDER=ollama, AI_MODEL=llama3.1:8b
```

## Примеры использования

### ✅ Правильно

```bash
# Имя папки с пробелами
/summary Tech News

# Множественные папки БЕЗ пробелов после запятой
/summary news,tech,business

# Читать папку с пробелами
/read_channels General News
```

### ❌ Неправильно

```bash
# Пробелы после запятой НЕ работают
/summary news, tech, business

# Будет искать папку "news, tech, business" целиком
```

## Тестирование

```bash
# 1. Перезапустите бота
python JARVIS_PY/main.py

# 2. Проверьте папки
/folders

# 3. Тест с пробелами
/summary Tech News

# 4. Тест множественных
/summary news,tech

# 5. Проверьте логи
# Должны увидеть: "Found folder: Tech News (ID: 1, channels: 5)"
```

## Статус

✅ Парсинг команд с пробелами  
✅ Множественные теги через запятую  
✅ Распаковка кортежей с tags  
✅ Улучшенное логирование  
✅ Обновлена документация  

🔄 Проверить: почему не все папки отображаются в /folders
