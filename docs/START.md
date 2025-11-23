# JARVIS_HYBRID - Команды запуска

## Предварительные требования

1. **Python 3.8+**
2. **Node.js 20+**
3. **RabbitMQ Server**
4. **Telegram Bot Token**

## Установка зависимостей

### Python часть
```bash
cd JARVIS_PY
pip install -r requirements.txt
```

### JavaScript часть
```bash
cd JARVIS_JS
npm install
```

## Настройка окружения

1. **Скопировать .env.example в .env:**
```bash
cd JARVIS_PY
copy .env.example .env
```

2. **Заполнить .env файл:**
```env
TELEGRAM_TOKEN=your_telegram_bot_token_here
RABBITMQ_HOST=localhost
RABBITMQ_PORT=5672
RABBITMQ_USER=guest
RABBITMQ_PASS=guest
DB_PATH=jarvis.db
```

## Запуск RabbitMQ

### Windows
```bash
# Установить RabbitMQ Server
# Запустить службу
rabbitmq-server
```

### Docker (альтернатива)
```bash
docker run -d --name rabbitmq -p 5672:5672 -p 15672:15672 rabbitmq:3-management
```

## Запуск проекта

### 1. Запуск Python API (ОБЯЗАТЕЛЬНО ПЕРВЫМ)
```bash
cd JARVIS_PY
python api.py
```

### 2. Запуск Python части (Telegram бот)
```bash
cd JARVIS_PY
python main.py
```

### 3. Запуск JavaScript части (Discord мост)
```bash
cd JARVIS_JS
npm start
```

**ВАЖНО:** API должен запускаться первым, так как JS часть получает Discord аккаунты через API.

## Быстрый запуск (все сервисы)

### Windows
```batch
@echo off
echo Starting JARVIS_HYBRID...

echo Starting RabbitMQ...
start "RabbitMQ" rabbitmq-server

timeout /t 5

echo Starting Python API...
start "API" cmd /k "cd JARVIS_PY && python api.py"

timeout /t 3

echo Starting Telegram Bot...
start "Telegram" cmd /k "cd JARVIS_PY && python main.py"

timeout /t 3

echo Starting Discord Bridge...
start "Discord" cmd /k "cd JARVIS_JS && npm start"

echo All services started!
```

## Проверка работы

1. **RabbitMQ Management:** http://localhost:15672 (guest/guest)
2. **API Health:** http://localhost:5000/health
3. **Telegram бот:** Отправить `/start` в Telegram
4. **Discord:** Проверить логи подключения

## Функционал

- Пересылка сообщений из Discord в Telegram
- Отправка ответов из Telegram в Discord (через reply)
- Привязка Discord аккаунтов через токен
- Базовые команды управления

## Остановка

```bash
# Остановить все процессы Ctrl+C в каждом окне
# Или использовать скрипт остановки JS
cd JARVIS_JS
npm run stop
```
