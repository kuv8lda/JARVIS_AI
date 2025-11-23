import { Bot } from 'grammy';
import { logger } from '../systems/logger.js';
import { auditor } from '../systems/auditor.js';
import { bot } from '../core/bot.js';
import { ReminderManager } from '../systems/reminder.js';

class TelegramBot {
  constructor() {
    this.token = process.env.TELEGRAM_TOKEN;
    this.bot = new Bot(this.token);
    this.isActive = false;

    // TelegramBot функционал полностью удалён. JS часть не содержит TelegramBot и не занимается обработкой команд Telegram.
  }

  async start() {
    if (this.isActive) return;
    this.isActive = true;

    this.bot.on('message', async (ctx) => {
      const msg = ctx.message;
      logger.debug(`Received message from ${ctx.from.username}: ${msg.text}`);
      auditor.log('info', `Received message from ${ctx.from.username}: ${msg.text}`);

      // Forward text message to Discord
      if (msg.text) {
        if (bot.discordBridge && bot.discordBridge.client && bot.discordBridge.client.user && bot.discordBridge.client.channels && bot.discordBridge.client.channels.cache) {
          try {
            for (const channel of bot.discordBridge.client.channels.cache.values()) {
              if (channel.type === 'DM') {
                try {
                  await channel.send(`Telegram: ${ctx.from.username}: ${msg.text}`);
                } catch (sendErr) {
                  logger.error(`Failed to send message to Discord channel: ${sendErr.message}`);
                }
              }
            }
          } catch (err) {
            logger.error(`Failed to forward Telegram message to Discord: ${err.message}`);
          }
        } else {
          logger.warn('Discord client or channels cache not ready for forwarding Telegram message');
        }
      } else if (msg.photo || msg.document || msg.video || msg.audio) {
        logger.debug(`Received Telegram media message from ${ctx.from.username}`);
        auditor.log('info', `Received Telegram media message from ${ctx.from.username}`);
        // TODO: Download media and forward to Discord or other services
      }
    });

    await this.bot.start();
  }

  async stop() {
    if (!this.isActive) return;
    this.isActive = false;
    await this.bot.stop();
    logger.info('Telegram bot stopped');
    auditor.log('info', 'Telegram bot stopped');
  }
}

export { TelegramBot };
