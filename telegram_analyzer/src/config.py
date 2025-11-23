import os
from pathlib import Path
from dotenv import load_dotenv

# Загружаем .env из корня проекта
root_dir = Path(__file__).parent.parent.parent
env_path = root_dir / '.env'
if not env_path.exists():
    env_path = Path(__file__).parent.parent / 'config' / '.env'
load_dotenv(env_path)

TELEGRAM_API_ID = int(os.getenv('TELEGRAM_API_ID', 0))
TELEGRAM_API_HASH = os.getenv('TELEGRAM_API_HASH', '')
TELEGRAM_SESSION_NAME = os.getenv('TELEGRAM_SESSION_NAME', 'channel_reader')

if TELEGRAM_API_ID == 0 or not TELEGRAM_API_HASH:
    raise ValueError("TELEGRAM_API_ID and TELEGRAM_API_HASH must be set in .env file")

RABBITMQ_HOST = os.getenv('RABBITMQ_HOST', 'localhost')
RABBITMQ_PORT = int(os.getenv('RABBITMQ_PORT', 5672))
RABBITMQ_USER = os.getenv('RABBITMQ_USER', 'guest')
RABBITMQ_PASS = os.getenv('RABBITMQ_PASS', 'guest')
CHANNEL_QUEUE_NAME = os.getenv('CHANNEL_QUEUE_NAME', 'telegram_channels')

MAX_CHANNELS_BATCH = int(os.getenv('MAX_CHANNELS_BATCH', 20))
BATCH_DELAY_SECONDS = int(os.getenv('BATCH_DELAY_SECONDS', 1))
SUMMARY_RETENTION_DAYS = int(os.getenv('SUMMARY_RETENTION_DAYS', 7))
DB_PATH = Path(__file__).parent.parent / os.getenv('DB_PATH', 'channels.db')
