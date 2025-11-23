/**
 * @file DiscordBridge class for Discord integration
 */

import Discord from 'discord.js-self';
import { logger } from '../systems/logger.js';
import fs from 'fs';
import path from 'path';
import { fetchDiscordAccounts } from '../core/discord-accounts-provider.js';

// Цветные логи для JS
const colors = {
  reset: '\x1b[0m',
  green: '\x1b[32m',
  yellow: '\x1b[33m',
  red: '\x1b[31m',
  cyan: '\x1b[36m'
};

const colorLog = {
  info: (msg) => console.log(`${colors.green}✅ INFO${colors.reset} | ${msg}`),
  warn: (msg) => console.log(`${colors.yellow}⚠️  WARN${colors.reset} | ${msg}`),
  error: (msg) => console.log(`${colors.red}❌ ERROR${colors.reset} | ${msg}`),
  debug: (msg) => console.log(`${colors.cyan}🔍 DEBUG${colors.reset} | ${msg}`)
};

class DiscordBridge {
  /**
   * Creates an instance of DiscordBridge.
   */
  constructor() {
    this.client = new Discord.Client({
      intents: [
        'GUILDS',
        'GUILD_MESSAGES',
        'DIRECT_MESSAGES',
        'DIRECT_MESSAGE_REACTIONS'
      ],
      checkUpdate: false,
      partials: ['MESSAGE', 'CHANNEL', 'REACTION']
    });
    this.isActive = false;
    this._processMessage = this._processMessage.bind(this);

    // RabbitMQ
    this.amqp = null;
    this.channel = null;
    this.rabbitmqUrl = `amqp://guest:guest@127.0.0.1`;
    this.queueName = 'discord_messages';
  }

  /**
   * Setup message handlers
   */
  setupMessageHandlers() {
    logger.info('Setting up Discord message handlers...');
    
    // Используем только raw события для селф-бота
    // this.client.on('messageCreate', this._processMessage);
    // this.client.on('message', this._processMessage);
    
    // Обработка сообщений через обычные события
    this.client.on('messageCreate', (message) => {
      this._processMessage(message);
    });
    
    // Обработка raw событий для личных сообщений
    this.client.on('raw', (packet) => {
      if (packet.t === 'MESSAGE_CREATE') {
        const messageData = packet.d;
        // Проверяем, что это личное сообщение
        if (messageData.channel_type === 1) {
          logger.info(`DM message detected from ${messageData.author.username}`);
          
          const fakeMessage = {
            content: messageData.content,
            author: {
              tag: `${messageData.author.username}#${messageData.author.discriminator || '0000'}`,
              id: messageData.author.id
            },
            channel: {
              type: 'DM',
              id: messageData.channel_id
            },
            createdTimestamp: new Date(messageData.timestamp).getTime(),
            attachments: new Map()
          };
          
          this._processMessage(fakeMessage);
        }
      }
    });
    
    this.client.on('ready', async () => {
      colorLog.info(`Discord self-bot ready as ${this.client.user.tag}`);
      colorLog.info(`Listening to ${this.client.guilds.cache.size} guilds`);
      
      // Обновляем discord_user_id в базе
      if (this.telegramId) {
        try {
          const axios = (await import('axios')).default;
          await axios.post('http://localhost:5000/api/update-discord-id', {
            telegram_id: this.telegramId,
            discord_user_id: this.client.user.id
          });
          colorLog.info(`Updated Discord user ID for Telegram user ${this.telegramId}`);
        } catch (err) {
          colorLog.error('Failed to update Discord user ID: ' + err.message);
        }
      }
    });
    
    this.client.on('disconnect', () => {
      colorLog.warn('Discord self-bot disconnected');
    });
    
    this.client.on('error', (err) => {
      colorLog.error('Discord self-bot error: ' + err.message);
      if (err.code === 'ECONNRESET' || err.code === 'ENOTFOUND') {
        logger.warn('Discord connection lost, attempting reconnect...');
        setTimeout(() => this.reconnectDiscord(), 30000);
      }
    });
    
    this.client.on('rateLimit', (rateLimitInfo) => {
      logger.warn(`Discord rate limit hit: ${JSON.stringify(rateLimitInfo)}`);
    });
    
    logger.info('Discord handlers configured');
  }

  /**
   * Process incoming Discord message
   * @param {Discord.Message} message
   */
  async _processMessage(message) {
    logger.info(`Discord message received: ${message.content} from ${message.author.tag}`);
    
    if (!this.isActive) {
      logger.warn('Discord bridge not active, ignoring message');
      return;
    }
    
    // Игнорируем собственные сообщения
    if (message.author.id === this.client.user.id) {
      logger.debug('Ignoring own message');
      return;
    }
    
    // Логируем все сообщения (DM и сервер)
    logger.info(`Processing message: ${message.content} from ${message.author.tag} in ${message.channel.type}`);
    
    // Собираем все attachments (файлы, изображения, видео и т.д.)
    const attachments = message.attachments && message.attachments.size > 0
      ? Array.from(message.attachments.values()).map(a => ({
          url: a.url,
          name: a.name,
          contentType: a.contentType || null,
          size: a.size || null
        }))
      : [];
    // Отправка сообщения в Python через RabbitMQ
    if (this.channel) {
      try {
        const payload = {
          author: message.author.tag,
          content: message.content,
          channel: message.channel.id,
          channelType: message.channel.type,
          timestamp: message.createdTimestamp,
          sent_at: Date.now(),
          attachments,
          discord_user_id: this.client.user.id,
          telegram_id: this.telegramId,
          guild_name: message.channel.guild ? message.channel.guild.name : null
        };
        await this.channel.sendToQueue(this.queueName, Buffer.from(JSON.stringify(payload)), {
          priority: 1,  // Высокий приоритет
          timestamp: Date.now()
        });
        logger.debug('Message sent to RabbitMQ');
      } catch (err) {
        logger.error('RabbitMQ send error: ' + err.message);
      }
    } else {
      logger.warn('RabbitMQ channel not initialized, message not sent');
    }
  }

  /**
   * Start the Discord client
   */

  /**
   * @param {string} [token] Discord token (optional, если не передан — бот не запускается)
   */
  async start(token) {
    this.isActive = true;
    this.setupMessageHandlers();
    
    // Подключение к RabbitMQ с retry
    await this.connectRabbitMQ();
    
    // Discord login with retry and rate limiting
    await this.connectDiscord(token);
  }

  async connectRabbitMQ(retryCount = 0) {
    try {
      const amqp = await import('amqplib');
      this.amqp = await amqp.connect(this.rabbitmqUrl);
      this.channel = await this.amqp.createChannel();
      await this.channel.assertQueue(this.queueName, { durable: true });
      await this.channel.assertQueue('telegram_to_discord', { durable: true });
      
      // Начинаем слушать очередь telegram_to_discord
      this.startTelegramConsumer();
      
      colorLog.info('RabbitMQ connected and queues asserted');
    } catch (err) {
      colorLog.error(`RabbitMQ connection error (attempt ${retryCount + 1}): ${err.message}`);
      if (retryCount < 3) {
        await new Promise(resolve => setTimeout(resolve, 5000 * (retryCount + 1)));
        return this.connectRabbitMQ(retryCount + 1);
      }
      this.channel = null;
      throw err;
    }
  }
  
  async startTelegramConsumer() {
    try {
      await this.channel.consume('telegram_to_discord', async (msg) => {
        if (msg) {
          try {
            const data = JSON.parse(msg.content.toString());
            const { channel_id, content } = data;
            
            colorLog.info(`Sending reply to Discord channel ${channel_id}: ${content}`);
            
            // Отправляем сообщение в Discord
            const channel = await this.client.channels.fetch(channel_id);
            if (channel) {
              await channel.send(content);
              colorLog.info('Reply sent to Discord successfully');
            } else {
              colorLog.error('Discord channel not found');
            }
            
            this.channel.ack(msg);
          } catch (err) {
            colorLog.error('Error processing Telegram reply: ' + err.message);
            this.channel.nack(msg, false, false);
          }
        }
      });
    } catch (err) {
      colorLog.error('Error starting Telegram consumer: ' + err.message);
    }
  }

  async connectDiscord(token, retryCount = 0) {
    try {
      this.lastToken = token; // Store for reconnection
      console.log('DEBUG | DiscordBridge: token for login:', token);
      colorLog.info(`Attempting Discord login (attempt ${retryCount + 1})...`);
      
      await this.client.login(token);
      colorLog.info('Discord self-bot logged in successfully');
      
      // Keep process alive with less frequent checks
      this.keepAliveInterval = setInterval(() => {
        // Health check - можно добавить проверки состояния
      }, 1000 * 60 * 10); // 10 минут вместо 1 часа
      
    } catch (err) {
      if (err.code === 'RATE_LIMITED') {
        const retryAfter = err.retry_after || 60;
        logger.warn(`Discord rate limited, retrying after ${retryAfter}s`);
        await new Promise(resolve => setTimeout(resolve, retryAfter * 1000));
        return this.connectDiscord(token, retryCount);
      }
      
      if (err.code === 'TOKEN_INVALID') {
        logger.error('Invalid Discord token provided');
        throw new Error('Invalid Discord token');
      }
      
      if (retryCount < 3 && (err.code === 'ECONNRESET' || err.code === 'ENOTFOUND')) {
        logger.warn(`Discord connection failed, retrying in ${(retryCount + 1) * 10}s`);
        await new Promise(resolve => setTimeout(resolve, (retryCount + 1) * 10000));
        return this.connectDiscord(token, retryCount + 1);
      }
      
      logger.error(`Discord login failed: ${err.message}`);
      throw err;
    }
  }

  async stop() {
    this.isActive = false;
    
    // Очистка интервалов
    if (this.keepAliveInterval) {
      clearInterval(this.keepAliveInterval);
    }
    
    try {
      await this.client.destroy();
      logger.info('Discord self-bot stopped');
    } catch (err) {
      logger.error(`Discord stop failed: ${err.message}`);
    }
    
    // Отключение RabbitMQ
    try {
      if (this.channel) await this.channel.close();
      if (this.amqp) await this.amqp.close();
      logger.info('RabbitMQ connection closed');
    } catch (err) {
      logger.error('RabbitMQ close error: ' + err.message);
    }
  }

  async reconnectDiscord() {
    if (!this.isActive) return;
    
    try {
      await this.client.destroy();
      await new Promise(resolve => setTimeout(resolve, 5000));
      // Token should be stored for reconnection
      if (this.lastToken) {
        await this.connectDiscord(this.lastToken);
      }
    } catch (err) {
      logger.error(`Discord reconnection failed: ${err.message}`);
      setTimeout(() => this.reconnectDiscord(), 60000);
    }
  }
}

// Запуск selfbot для каждого аккаунта
export async function startAllDiscordBridges() {
  try {
    colorLog.info('Fetching Discord accounts from API...');
    const accounts = await fetchDiscordAccounts();
    
    if (!accounts || accounts.length === 0) {
      colorLog.warn('No Discord accounts found. Bridges will start when users link accounts via /linkdiscord');
      return;
    }
    
    colorLog.info(`Starting ${accounts.length} Discord bridges...`);
    for (const acc of accounts) {
      await startSingleDiscordBridge(acc);
    }
  } catch (err) {
    colorLog.error('Failed to start Discord bridges: ' + err.message);
  }
}

async function startSingleDiscordBridge(account) {
  try {
    const bridge = new DiscordBridge();
    bridge.telegramId = account.telegram_id; // Сохраняем telegram_id
    const token = account.discord_token;
    await bridge.start(token);
    account.isConnected = true;
    colorLog.info(`Discord bridge started for user ${account.telegram_id}`);
  } catch (err) {
    colorLog.error(`Failed to start bridge for user ${account.telegram_id}: ${err.message}`);
  }
}

export { DiscordBridge };
