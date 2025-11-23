import os
from dotenv import load_dotenv
from pathlib import Path

# Загружаем .env из корня проекта
root_dir = Path(__file__).parent.parent
env_path = root_dir / '.env'
if not env_path.exists():
    env_path = Path(__file__).parent / '.env'
load_dotenv(env_path)

TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
RABBITMQ_HOST = os.getenv('RABBITMQ_HOST', 'localhost')
RABBITMQ_PORT = int(os.getenv('RABBITMQ_PORT', 5672))
RABBITMQ_USER = os.getenv('RABBITMQ_USER', 'guest')
RABBITMQ_PASS = os.getenv('RABBITMQ_PASS', 'guest')
DB_PATH = os.getenv('DB_PATH', 'jarvis.db')
