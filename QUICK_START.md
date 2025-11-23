# 🚀 Быстрый запуск JARVIS_HYBRID

## Шаг 1: Проверьте .env файл

Убедитесь, что в файле `.env` заполнены следующие параметры:

```env
# Обязательные параметры
TELEGRAM_TOKEN=ваш_токен_бота_от_BotFather
TELEGRAM_API_ID=ваш_api_id
TELEGRAM_API_HASH=ваш_api_hash

# Опциональные (можно оставить по умолчанию)
TELEGRAM_SESSION_NAME=channel_reader
DB_PATH=jarvis.db
MAX_CHANNELS_BATCH=20
BATCH_DELAY_SECONDS=1
```

### Где взять учетные данные:

1. **TELEGRAM_TOKEN** - получить от [@BotFather](https://t.me/BotFather)
   - Отправьте `/newbot` или используйте существующего бота
   - Скопируйте токен

2. **TELEGRAM_API_ID и TELEGRAM_API_HASH** - получить на https://my.telegram.org
   - Войдите с вашим номером телефона
   - Перейдите в "API development tools"
   - Создайте приложение
   - Скопируйте `api_id` и `api_hash`

## Шаг 2: Установите зависимости

```powershell
cd JARVIS_PY
pip install -r requirements.txt

cd ..\telegram_analyzer
pip install -r requirements.txt
```

## Шаг 3: Запустите бота

```powershell
cd ..\JARVIS_PY
python main.py
```

Вы должны увидеть:
```
2025-11-15 10:30:00 | INFO | __main__:main:XX | Database initialized
2025-11-15 10:30:00 | INFO | __main__:main:XX | Channel DB initialization...
2025-11-15 10:30:01 | INFO | __main__:main:XX | JARVIS Telegram bot started
```

## Шаг 4: Авторизуйтесь в Telegram

1. Откройте вашего бота в Telegram
2. Отправьте команду `/login`
3. Введите номер телефона: `+79991234567`
4. Введите код из SMS
5. Если включена 2FA - введите пароль

✅ После успешной авторизации появится сессия `channel_reader_<ваш_id>.session`

## Шаг 5: Создайте папки в Telegram

1. Откройте Telegram
2. Настройки → Папки чатов → Создать папку
3. Добавьте каналы в папки (например: "Новости", "Tech", "Личные")

✅ Бот автоматически найдёт все каналы из ваших папок!

## Шаг 6: Получите AI-выжимку

```
/read_channels
```

Бот прочитает все сообщения за последние 24 часа и отправит их вам полностью, без обработки.

## 📋 Доступные команды

| Команда | Описание |
|---------|---------|
| `/start` | Запустить бота |
| `/login` | Войти в Telegram User API |
| `/summary` | 🤖 AI-выжимка за 24 часа из всех папок |
| `/summary "Папка"` | 📁 AI-выжимка из конкретной папки |
| `/folders` | 📂 Показать все папки Telegram |
| `/sync_folders` | 🔄 Синхронизировать с папками |

## ⚠️ Устранение проблем

### "AUTH_KEY_UNREGISTERED"
Удалите `.session` файл и авторизуйтесь заново:
```powershell
del channel_reader_*.session
```

### "ValueError: TELEGRAM_API_ID and TELEGRAM_API_HASH must be set"
Проверьте, что `.env` файл существует и содержит правильные значения.

### "Нет добавленных каналов"
Сначала добавьте каналы командой `/add_channel @channel_name`

### Бот не отвечает
Проверьте, что:
1. Бот запущен (`python main.py`)
2. В логах нет ошибок
3. Токен бота правильный

## 📝 Примечания

- **Приватные каналы**: Можно читать только те каналы, на которые вы подписаны
- **Rate limits**: Telegram ограничивает скорость запросов. При FloodWait бот автоматически подождет
- **Безопасность**: `.session` файлы содержат авторизационные данные - не делитесь ими
- **Производительность**: `/read_channels` может занять время при большом количестве каналов

## 🔍 Что дальше?

После проверки базовой функциональности можно:
- Добавить AI модуль для умных выжимок (JRVS-008)
- Настроить автоматическое ежедневное чтение
- Добавить фильтрацию рекламы
- Интегрировать с Discord (JARVIS_JS модуль)
