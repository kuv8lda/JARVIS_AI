
/**
 * @file Auditor system for audit logging
 */

import { auditLogger } from './logger.js';


class Auditor {
  /**
   * Log an audit event
   * @param {string} level - Log level (e.g. 'info', 'warning', 'error', 'fatal')
   * @param {string} message - Audit message
   * @param {object} [context] - Optional context object
   */
  log(level, message, context = {}) {
    const timestamp = new Date().toISOString();
    const logEntry = {
      timestamp,
      level,
      message,
      context,
    };
    // Для audit логов используем auditLogger
    try {
      if (level === 'fatal' || level === 'emergency') {
        auditLogger.log('error', message, { context, timestamp });
      } else if (auditLogger[level]) {
        auditLogger.log(level, message, { context, timestamp });
      } else {
        auditLogger.info(message, { context, timestamp });
      }
    } catch (err) {
      // fallback: console
      console.error('AuditLogger error:', err);
      console.error(logEntry);
    }
  }
}

const auditor = new Auditor();
export { Auditor, auditor };
