import asyncio
from loguru import logger
from config import RABBITMQ_HOST, RABBITMQ_PORT, RABBITMQ_USER, RABBITMQ_PASS
import aio_pika
from aio_pika.exceptions import AMQPConnectionError, AMQPChannelError

class RabbitMQClient:
    def __init__(self):
        self.connection = None
        self.channel = None
        self.max_retries = 5
        self.retry_delay = 5
        self.is_connected = False

    async def connect(self, retry_count=0):
        try:
            self.connection = await aio_pika.connect_robust(
                host=RABBITMQ_HOST,
                port=RABBITMQ_PORT,
                login=RABBITMQ_USER,
                password=RABBITMQ_PASS,
                heartbeat=60,
                blocked_connection_timeout=300
            )
            self.channel = await self.connection.channel()
            await self.channel.set_qos(prefetch_count=1)  # Обрабатываем по одному сообщению
            self.is_connected = True
            logger.info('RabbitMQ connected successfully')
        except (AMQPConnectionError, ConnectionError, OSError) as e:
            logger.error(f"RabbitMQ connection failed (attempt {retry_count + 1}): {e}")
            if retry_count < self.max_retries:
                await asyncio.sleep(self.retry_delay * (retry_count + 1))
                return await self.connect(retry_count + 1)
            else:
                logger.error("Max RabbitMQ connection retries exceeded")
                raise
        except Exception as e:
            logger.error(f"Unexpected RabbitMQ connection error: {e}")
            raise

    async def ensure_connection(self):
        if not self.is_connected or (self.connection and self.connection.is_closed):
            logger.warning("RabbitMQ connection lost, reconnecting...")
            await self.connect()

    async def consume_discord_messages(self, callback):
        """Consume messages with proper cancellation handling"""
        try:
            await self.ensure_connection()
            queue = await self.channel.declare_queue('discord_messages', durable=True)
            logger.info(f'Started consuming discord_messages queue')
            
            async with queue.iterator() as queue_iter:
                logger.info("Waiting for messages...")
                async for message in queue_iter:
                    if not self.is_connected:
                        break
                    try:
                        logger.info(f"Received message: {message.body}")
                        async with message.process():
                            await callback(message.body)
                    except asyncio.CancelledError:
                        logger.info("Message processing cancelled")
                        break
                    except Exception as e:
                        logger.error(f"Error processing message: {e}")
                        
        except asyncio.CancelledError:
            logger.info("Discord message consumer cancelled")
        except (AMQPConnectionError, AMQPChannelError) as e:
            logger.error(f"RabbitMQ consume error: {e}")
            self.is_connected = False
        except Exception as e:
            logger.error(f"Unexpected consume error: {e}")
    
    async def send_to_discord_queue(self, payload):
        """Send message to Discord queue"""
        try:
            await self.ensure_connection()
            queue = await self.channel.declare_queue('telegram_to_discord', durable=True)
            await self.channel.basic_publish(
                exchange='',
                routing_key='telegram_to_discord',
                body=payload
            )
            logger.info('Message sent to telegram_to_discord queue')
        except Exception as e:
            logger.error(f"Error sending to Discord queue: {e}")
            raise

    async def close(self):
        """Gracefully close RabbitMQ connection"""
        self.is_connected = False
        try:
            if self.channel:
                await self.channel.close()
            if self.connection:
                await self.connection.close()
            logger.info('RabbitMQ connection closed gracefully')
        except Exception as e:
            logger.error(f"Error closing RabbitMQ connection: {e}")