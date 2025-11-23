/**
 * @file Error logging system with winston and daily rotate file
 */

import winston from 'winston';
import 'winston-daily-rotate-file';
import chalk from 'chalk';
import path from 'path';

const { combine, timestamp, printf, json } = winston.format;

// Emoji constants
const EMOJIS = {
  ERROR: '❌',
  WARN: '⚠️',
  INFO: 'ℹ️',
  DEBUG: '🔍',
};

// Custom format for console with colors and emojis
const consoleFormat = printf(({ level, message, context = '', timestamp }) => {
  const emoji = EMOJIS[level.toUpperCase()] || '';
  let coloredLevel;
  
  switch(level) {
    case 'error':
      coloredLevel = chalk.red(level);
      break;
    case 'warn':
      coloredLevel = chalk.yellow(level);
      break;
    case 'info':
      coloredLevel = chalk.blue(level);
      break;
    case 'debug':
      coloredLevel = chalk.gray(level);
      break;
    default:
      coloredLevel = level;
  }

  const contextStr = context ? ` | Context: ${context}` : '';
  return `${timestamp} ${emoji} ${coloredLevel}: ${message}${contextStr}`;
});

// Format for file logs (JSON with timestamps)
const fileFormat = combine(
  timestamp({ format: 'YYYY-MM-DD HH:mm:ss' }),
  json()
);

class ErrorLogger {
  constructor() {
    const errorsDir = path.join(__dirname, '../../../errors');
    
    // Transport for error logs with daily rotation and compression
    const errorFileTransport = new winston.transports.DailyRotateFile({
      filename: path.join(errorsDir, 'error-%DATE%.log'),
      datePattern: 'YYYY-MM-DD',
      zippedArchive: true,
      maxSize: '20m',
      maxFiles: '7d',
      level: 'error',
      format: fileFormat,
    });

    // Create the logger
    this.logger = winston.createLogger({
      level: 'debug', // Allow all levels for console, but file will only get errors
      format: combine(
        timestamp({ format: 'YYYY-MM-DD HH:mm:ss' }),
        consoleFormat
      ),
      transports: [
        new winston.transports.Console(),
        errorFileTransport,
      ],
      exitOnError: false,
    });
  }

  logError(message, context = null) {
    this.logger.error(message, { context });
  }

  logRabbitMQError(message, context = null) {
    this.logger.error(`[RabbitMQ] ${message}`, { context });
  }
}

// Export singleton instance
export default new ErrorLogger();