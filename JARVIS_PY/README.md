# JARVIS_PY

Python-часть гибридного AI-ассистента JARVIS.

## Функционал
- Пересылка сообщений из Discord в Telegram
- Отправка ответов из Telegram в Discord
- Привязка Discord аккаунтов
- Базовые команды управления

## Стек
- aiogram (Telegram Bot)
- cryptography (шифрование)
- aiosqlite (SQLite)
- aio-pika (RabbitMQ)
- psutil (системная информация)
- python-dotenv (конфиг)
- loguru (логирование)

## Запуск
1. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
2. Заполните .env
3. Запустите RabbitMQ на localhost
4. Запустите бота:
   ```bash
   python main.py
   ```

## Архитектура
- Event-driven через RabbitMQ
- Шифрование Discord токенов
- Graceful shutdown
