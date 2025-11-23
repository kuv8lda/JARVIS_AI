/**
 * @file State manager placeholder for lifecycle and state control
 */

class StateManager {
  constructor() {
    this.state = 'stopped';
  }

  async start() {
    this.state = 'running';
  }

  async stop() {
    this.state = 'stopped';
  }

  async restart() {
    await this.stop();
    await this.start();
  }
}

/**
 * Graceful shutdown function to be called on fatal errors
 */
import { bot } from './bot.js';

async function gracefulShutdown() {
  console.log('Graceful shutdown initiated...');
  try {
    await bot.stop();
  } catch (err) {
    console.error('Error during bot stop in gracefulShutdown:', err);
  }
  process.exit(1);
}

const stateManager = new StateManager();

export { stateManager, gracefulShutdown };
