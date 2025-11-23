// Пример: провайдер для получения токенов Discord из Python через REST API
import axios from 'axios';

export async function fetchDiscordAccounts(retryCount = 0) {
  try {
    const response = await axios.get('http://localhost:5000/api/discord-accounts', {
      timeout: 5000,
      headers: {
        'Accept': 'application/json'
      }
    });
    
    if (response.status === 200 && Array.isArray(response.data)) {
      return response.data;
    } else {
      console.warn('Invalid response format from Discord accounts API');
      return [];
    }
  } catch (err) {
    if (err.code === 'ECONNREFUSED' && retryCount < 4) {
      const delays = [15, 20, 25, 30];
      console.log(`API not ready, retrying in ${delays[retryCount]}s...`);
      await new Promise(resolve => setTimeout(resolve, delays[retryCount] * 1000));
      return fetchDiscordAccounts(retryCount + 1);
    } else if (err.code === 'ECONNREFUSED') {
      console.warn('Python API not available after retries.');
    } else {
      console.error('Error fetching Discord accounts:', err.message);
    }
    return [];
  }
}
