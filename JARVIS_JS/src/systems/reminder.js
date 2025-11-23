/**
 * @file Reminder manager to handle scheduling and sending reminders
 */

import { logger } from './logger.js';

class ReminderManager {
  constructor(telegramBotInstance) {
    /**
     * Telegram bot instance to send messages
     * @type {TelegramBotApi}
     */
    this.bot = telegramBotInstance;
    /**
     * In-memory storage of reminders
     * Each reminder: { id, chatId, time, message, timeout }
     */
    this.reminders = new Map();
    this.nextId = 1;
  }

  /**
   * Add a new reminder
   * @param {number|string} chatId - Telegram chat ID
   * @param {Date} time - Date object when to send the reminder
   * @param {string} message - Reminder message
   * @returns {number} reminder ID
   */
  addReminder(chatId, time, message) {
    try {
      const now = new Date();
      const delay = time.getTime() - now.getTime();
      if (delay <= 0) {
        throw new Error('Reminder time must be in the future');
      }
      
      // Sanitize message to prevent XSS
      const sanitizedMessage = this.sanitizeMessage(message);
      
      const id = this.nextId++;
      const timeout = setTimeout(async () => {
        try {
          await this.bot.sendMessage(chatId, `⏰ Напоминание: ${sanitizedMessage}`);
        } catch (err) {
          logger.error(`Failed to send reminder ${id}: ${err.message}`);
        }
        this.reminders.delete(id);
      }, delay);
      
      this.reminders.set(id, { id, chatId, time, message: sanitizedMessage, timeout });
      return id;
    } catch (err) {
      logger.error(`Failed to add reminder: ${err.message}`);
      throw err;
    }

    this.reminders.set(id, { id, chatId, time, message, timeout });
    return id;
  }

  /**
   * List all reminders for a chat
   * @param {number|string} chatId
   * @returns {Array} list of reminders
   */
  listReminders(chatId) {
    return Array.from(this.reminders.values()).filter(r => r.chatId === chatId);
  }

  /**
   * Remove a reminder by ID
   * @param {number} id
   * @returns {boolean} true if removed, false if not found
   */
  removeReminder(id) {
    try {
      const reminder = this.reminders.get(id);
      if (!reminder) return false;
      clearTimeout(reminder.timeout);
      this.reminders.delete(id);
      return true;
    } catch (err) {
      logger.error(`Failed to remove reminder ${id}: ${err.message}`);
      return false;
    }
  }

  /**
   * Sanitize message to prevent XSS and injection attacks
   * @param {string} message
   * @returns {string} sanitized message
   */
  sanitizeMessage(message) {
    if (typeof message !== 'string') {
      return String(message);
    }
    
    return message
      .replace(/[<>"'&]/g, (match) => {
        const entities = {
          '<': '&lt;',
          '>': '&gt;',
          '"': '&quot;',
          "'": '&#x27;',
          '&': '&amp;'
        };
        return entities[match];
      })
      .substring(0, 1000); // Limit message length
  }
}

export { ReminderManager };
