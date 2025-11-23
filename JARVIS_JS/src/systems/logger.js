/**
 * @file Logger system with winston and daily rotate file
 */

import winston from 'winston';
import 'winston-daily-rotate-file';

const { combine, timestamp, printf, colorize, json, cli } = winston.format;

const logFormatHuman = combine(
  colorize(),
  timestamp({ format: 'YYYY-MM-DDTHH:mm:ss.SSS[Z]', utc: true }),
  cli()
);

const logFormatMachine = combine(
  timestamp({ format: 'YYYY-MM-DDTHH:mm:ss.SSS[Z]', utc: true }),
  json()
);

// Transport for general logs with 7 days retention
const transportGeneral = new winston.transports.DailyRotateFile({
  filename: 'logs/jarvis-%DATE%.log',
  datePattern: 'YYYY-MM-DD',
  zippedArchive: true,
  maxSize: '20m',
  maxFiles: '7d',
  format: logFormatMachine,
});

// Transport for audit logs with 14 days retention
const transportAudit = new winston.transports.DailyRotateFile({
  filename: 'logs/audit-%DATE%.log',
  datePattern: 'YYYY-MM-DD',
  zippedArchive: true,
  maxSize: '20m',
  maxFiles: '14d',
  format: logFormatMachine,
});

const logger = winston.createLogger({
  level: 'debug',
  transports: [
    transportGeneral,
    new winston.transports.Console({
      format: logFormatHuman,
    }),
  ],
  exitOnError: false,
});

const auditLogger = winston.createLogger({
  level: 'info',
  transports: [
    transportAudit,
    new winston.transports.Console({
      format: logFormatHuman,
    }),
  ],
  exitOnError: false,
});


const formats = {
  human: logFormatHuman,
  machine: logFormatMachine,
};

export { logger, auditLogger, formats };
