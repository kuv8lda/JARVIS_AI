import dotenv from 'dotenv';
import path from 'path';
import { fileURLToPath } from 'url';


const __dirname = path.dirname(fileURLToPath(import.meta.url));
dotenv.config({ path: path.resolve(__dirname, '../../../.env') });

/** 
 * @file Main bot lifecycle control and error handling
 */


import { DiscordBridge } from '../services/discord-bridge.js';
import { auditor } from '../systems/auditor.js';
import { gracefulShutdown } from './state-manager.js';

class Bot {
  constructor() {
    this.discordBridge = new DiscordBridge();
    this.isRunning = false;
    // Если потребуется, можно передавать chatId для пересылки сообщений, но TelegramBot не используется в JS
  }

  /** 
   * Start the bot lifecycle
   */
  /**
   * @param {string} [token] Discord token (optional)
   */
  async start(token) {
    if (this.isRunning) {
      auditor.log('warning', 'Bot is already running');
      return;
    }
    try {
      await this.discordBridge.start(token);
      this.isRunning = true;
      auditor.log('info', 'Bot started successfully');
    } catch (err) {
      auditor.log('error', `BOT_START_ERROR: Failed to start bot - ${err.stack}`);
      await gracefulShutdown();
    }
  }

  /** 
   * Stop the bot lifecycle
   */
  async stop() {
    if (!this.isRunning) {
      auditor.log('warning', 'Bot is not running');
      return;
    }
    try {
      await this.discordBridge.stop();
      this.isRunning = false;
      auditor.log('info', 'Bot stopped successfully');
    } catch (err) {
      auditor.log('error', `BOT_STOP_ERROR: Failed to stop bot - ${err.stack}`);
    }
  }

  /** 
   * Restart the bot lifecycle
   */
  async restart() {
    await this.stop();
    await this.start();
  }
}

const bot = new Bot();

process.on('unhandledRejection', async (err) => {
  auditor.log('fatal', `DISCORD_API_500: Unhandled rejection: ${err.stack}`);
  await bot.stop();
  await gracefulShutdown();
});

process.on('uncaughtException', async (err) => {
  auditor.log('fatal', `UNCAUGHT_EXCEPTION: ${err.stack}`);
  await bot.stop();
  await gracefulShutdown();
});

async function main() {
  // Запуск всех Discord selfbot'ов для токенов из Python
  const { startAllDiscordBridges } = await import('../services/discord-bridge.js');
  await startAllDiscordBridges();
  // Ожидание событий, чтобы процесс не завершался
  setInterval(() => {}, 1000 * 60 * 60);
}

main();

export { bot, Bot };
