# JARVIS_HYBRID - Быстрый старт

## 1. Установка зависимостей

```bash
# Python зависимости
cd JARVIS_PY
pip install -r requirements.txt

# Telegram analyzer
cd ../telegram_analyzer
pip install -r requirements.txt

# JavaScript зависимости
cd ../JARVIS_JS
npm install
```

## 2. Настройка

```bash
copy .env.example .env
```

Заполните `.env`:
- `TELEGRAM_TOKEN` - токен бота от @BotFather
- `TELEGRAM_API_ID` - получить на https://my.telegram.org
- `TELEGRAM_API_HASH` - получить на https://my.telegram.org

## 3. Запуск

```bash
# Терминал 1: Python бот
cd JARVIS_PY
python main.py

# Терминал 2: JavaScript (если нужен Discord)
cd JARVIS_JS
npm start
```

## 4. Использование

### Первый запуск - авторизация:
1. Отправьте `/login` боту
2. Введите номер телефона в формате +79991234567
3. Введите код из SMS
4. Если включена 2FA - введите пароль

### Команды бота:
- `/login` - войти в Telegram аккаунт
- `/add_channel @channel_name` - добавить канал
- `/list_channels` - список каналов
- `/summary` - выжимка за 24 часа
- `/remove_channel @channel_name` - удалить канал
