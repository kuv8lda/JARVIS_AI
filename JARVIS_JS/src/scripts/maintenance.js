/**
 * @file Log archiving script
 */

import fs from 'fs';
import path from 'path';
import { logger } from '../systems/logger.js';

async function archiveLogs() {
  const logsDir = path.resolve('logs');
  const archiveDir = path.resolve('logs', 'archive');

  if (!fs.existsSync(archiveDir)) {
    fs.mkdirSync(archiveDir, { recursive: true });
  }

  try {
    const files = fs.readdirSync(logsDir);
    for (const file of files) {
      if (file.endsWith('.log')) {
        const filePath = path.join(logsDir, file);
        const stats = fs.statSync(filePath);
        const now = new Date();
        const fileAgeDays = (now - stats.mtime) / (1000 * 60 * 60 * 24);
        if (fileAgeDays > 7) {
          const archivePath = path.join(archiveDir, file);
          fs.renameSync(filePath, archivePath);
          logger.info(`Archived log file: ${file}`);
        }
      }
    }
  } catch (err) {
    logger.error(`MAINTENANCE_ERROR: Failed to archive logs - ${err.stack}`);
  }
}

archiveLogs();
