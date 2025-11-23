/**
 * @file Configuration loader and decryptor
 */

import fs from 'fs';
import path from 'path';
import dotenv from 'dotenv';
import CryptoJS from 'crypto-js';

dotenv.config();

class Config {
  constructor() {
    this.config = {};
    this.loadConfig();
  }

  loadConfig() {
    // Load from .env or other config files if needed
    this.config.discordTokenEnc = process.env.DISCORD_TOKEN_ENC || '';
    this.config.telegramTokenEnc = process.env.TELEGRAM_TOKEN_ENC || '';
    this.config.ipWhitelist = (process.env.IP_WHITELIST || '').split(',').map(ip => ip.trim());
    this.config.twoFASecret = process.env.TWO_FA_SECRET || '';
  }

  /**
   * Decrypt a token using CryptoJS AES
   * @param {string} encryptedToken
   * @param {string} key
   * @returns {string} decrypted token
   */
  decryptToken(encryptedToken, key) {
    try {
      const bytes = CryptoJS.AES.decrypt(encryptedToken, key);
      const decrypted = bytes.toString(CryptoJS.enc.Utf8);
      return decrypted;
    } catch (err) {
      throw new Error(`CONFIG_DECRYPTION_ERROR: Failed to decrypt token - ${err.message}`);
    }
  }
}

const config = new Config();

export { config };
