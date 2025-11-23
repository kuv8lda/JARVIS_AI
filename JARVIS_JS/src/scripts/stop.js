/**
 * @file Stop script
 */

import { bot } from '../core/bot.js';

async function stopBot() {
  try {
    await bot.stop();
    console.log('Bot stopped successfully.');
  } catch (err) {
    console.error('Failed to stop bot:', err);
  }
}

stopBot();
