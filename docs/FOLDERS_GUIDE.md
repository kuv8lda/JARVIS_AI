# Автоматическое тегирование через папки Telegram

## 📁 Концепция

JARVIS автоматически определяет теги каналов на основе **папок Telegram** (Dialog Filters). Если канал находится в папке "Tech News", он получит тег "Tech News".

## 🎯 Преимущества

✅ **Автоматизация** - не нужно вручную указывать теги  
✅ **Синхронизация** - используется ваша существующая организация каналов  
✅ **Гибкость** - можно переопределить теги вручную при необходимости  
✅ **Простота** - просто перемещайте каналы между папками в Telegram

## 🚀 Быстрый старт

### 1. Создайте папки в Telegram

**Telegram Desktop/Mobile:**
1. Настройки → Папки чатов
2. Создать новую папку
3. Добавьте каналы в папки (Tech, News, Lifestyle, etc.)

**Примеры папок:**
- 📱 Tech News
- 📰 General News  
- 💼 Business & Finance
- 🎮 Gaming
- 🏋️ Health & Fitness
- 🎨 Art & Design

### 2. Добавьте канал в JARVIS

```
/add_channel @tech_crunch
```

Бот автоматически определит, что канал в папке "Tech News" и установит тег.

**Ответ:**
```
✅ Канал @tech_crunch добавлен
📁 Папка: Tech News
🏷 Тег: Tech News
```

### 3. Используйте теги для фильтрации

```
/summary Tech News
```

Получите сводку только по tech-каналам!

## 📋 Команды

### `/folders`
Показать все ваши папки Telegram со статистикой

**Пример:**
```
📁 Ваши папки Telegram:

  📂 Tech News
     ID: 1, Каналов: 5

  📂 General News
     ID: 2, Каналов: 3

  📂 Lifestyle
     ID: 3, Каналов: 2
```

### `/add_channel @channel`
Добавить канал с автоматическим определением папки

**Примеры:**
```
/add_channel @tech_crunch
/add_channel @bbc
/add_channel @verge
```

### `/sync_folders`
Синхронизировать теги всех каналов с текущими папками

**Когда использовать:**
- Переместили каналы между папками в Telegram
- Создали новые папки
- Хотите обновить теги всех каналов сразу

**Пример вывода:**
```
✅ Обновлено каналов: 3

  📁 @tech_crunch → Tech News
  📁 @verge → Tech News
  📁 @bbc → General News
```

### `/tags`
Показать все используемые теги (папки)

**Пример:**
```
🏷 Теги (папки Telegram):

  📁 General News (3 каналов)
  📁 Lifestyle (2 каналов)
  📁 Tech News (5 каналов)

💡 /summary название_папки
```

### `/list_channels`
Список каналов, сгруппированных по папкам

**Пример:**
```
📁 Tech News (5 каналов):
  @tech_crunch ✅
  @verge ✅
  @techradar ✅

📁 General News (3 каналов):
  @bbc ✅
  @cnn ✅
```

### `/summary [папка]`
Сводка по каналам из конкретной папки

**Примеры:**
```
/summary                    # Все каналы
/summary Tech News          # Только tech (имя папки с пробелами)
/summary news,tech          # Несколько папок (через запятую БЕЗ пробелов!)
```

⚠️ **Важно:** Для множественных папок используйте запятую БЕЗ пробелов: `news,tech`, а не `news, tech`

### `/read_channels [папка]`
Прочитать каналы из папки

**Примеры:**
```
/read_channels              # Все каналы
/read_channels Tech News    # Только tech (имя с пробелами - ОК!)
```

## 🔧 Ручное управление

### `/set_tags @channel тег`
Переопределить автоматический тег вручную

**Когда использовать:**
- Нужен кастомный тег, отличный от папки
- Канал не в папке, но нужен тег
- Временное изменение тега

**Примеры:**
```
/set_tags @tech_crunch CustomTag
/set_tags @channel ""                # Удалить тег
```

⚠️ **Внимание:** `/sync_folders` перезапишет ручные теги!

## 🔄 Типичный workflow

### Начальная настройка

1. **Организуйте каналы в Telegram**
   - Создайте папки по темам
   - Переместите каналы в соответствующие папки

2. **Добавьте каналы в JARVIS**
   ```
   /add_channel @channel1
   /add_channel @channel2
   /add_channel @channel3
   ```

3. **Проверьте теги**
   ```
   /tags
   /list_channels
   ```

### Ежедневное использование

```
# Утро: читаем новости
/summary General News

# День: tech новости
/summary Tech News

# Вечер: все каналы
/summary

# Несколько категорий сразу (БЕЗ пробелов после запятой!)
/summary news,tech,business
```

### Обновление организации

1. Переместите каналы между папками в Telegram
2. Запустите синхронизацию:
   ```
   /sync_folders
   ```
3. Проверьте изменения:
   ```
   /list_channels
   ```

## 🎨 Примеры организации

### Для разработчика
```
📁 Dev Tools (github, stackoverflow)
📁 Tech News (techcrunch, verge)
📁 Programming (python_blog, js_weekly)
📁 AI & ML (openai_blog, mlnews)
```

### Для бизнесмена
```
📁 Business News (forbes, bloomberg)
📁 Startups (techcrunch, producthunt)
📁 Finance (wsj, ft)
📁 Marketing (marketingweek, adweek)
```

### Для энтузиаста
```
📁 Tech (verge, wired)
📁 Gaming (ign, kotaku)
📁 Science (science_daily, nasa)
📁 Lifestyle (gq, esquire)
```

## 🐛 Troubleshooting

### "Канал не находится в папке"

**Причина:** Канал не добавлен ни в одну папку в Telegram

**Решение:**
1. Откройте Telegram
2. Настройки → Папки чатов → Выберите папку
3. Добавьте канал в папку
4. Запустите `/sync_folders`

### "Неправильный тег"

**Причина:** Канал в другой папке или тег переопределён вручную

**Решение:**
1. Переместите канал в правильную папку в Telegram
2. Запустите `/sync_folders`

### "Тег исчез после sync_folders"

**Причина:** Канал больше не в папке или папка удалена

**Решение:**
1. Проверьте папки: `/folders`
2. Добавьте канал в папку в Telegram
3. Или установите тег вручную: `/set_tags @channel тег`

## 🔐 Технические детали

### Как это работает

1. **Pyrogram Client** подключается к Telegram User API
2. Используется метод `messages.GetDialogFilters()` для получения папок
3. Для каждого канала определяется принадлежность к папке через `include_peers`
4. Имя папки сохраняется как тег в SQLite БД
5. При фильтрации используется SQL `LIKE` для поиска по тегам

### Структура БД

```sql
CREATE TABLE channel_subscriptions (
    channel_username TEXT PRIMARY KEY,
    last_message_id INTEGER,
    is_accessible INTEGER DEFAULT 1,
    tags TEXT,  -- Имя папки Telegram или ручной тег
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### API методы

- `messages.GetDialogFilters()` - получить список папок
- `DialogFilter.include_peers` - каналы в папке
- `DialogFilter.id` - уникальный ID папки
- `DialogFilter.title` - название папки (используется как тег)

## 📚 Дополнительно

### Telegram API документация

- [Folders (Dialog Filters)](https://core.telegram.org/api/folders)
- [MTProto Layer](https://core.telegram.org/schema)

### Ограничения

- **Максимум папок:** 10 в Telegram
- **Максимум каналов в папке:** 100
- **Обновление:** Папки кешируются до рестарта бота
- **Синхронизация:** Ручная через `/sync_folders`

### Будущие улучшения

- [ ] Автоматическая синхронизация каждые N часов
- [ ] Webhook при изменении папок
- [ ] Поддержка вложенных тегов (если канал в нескольких папках)
- [ ] История изменений тегов
