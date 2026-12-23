import axios from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';

const DEFAULT_BASE_URL = 'http://10.0.2.2:8000';

class JarvisApiService {
  constructor() {
    this.baseUrl = DEFAULT_BASE_URL;
  }

  async init() {
    const saved = await AsyncStorage.getItem('jarvis_backend_url');
    if (saved) this.baseUrl = saved;
  }

  async setBaseUrl(url) {
    this.baseUrl = url;
    await AsyncStorage.setItem('jarvis_backend_url', url);
  }

  async getHeaders() {
    const token = await AsyncStorage.getItem('jarvis_token');
    return token ? { Authorization: `Bearer ${token}` } : {};
  }

  async login(username, password) {
    const res = await axios.post(`${this.baseUrl}/api/auth/login`, { username, password });
    const token = res.data.access_token || res.data.token;
    if (token) await AsyncStorage.setItem('jarvis_token', token);
    return res.data;
  }

  async register(username, email, password) {
    const res = await axios.post(`${this.baseUrl}/api/auth/register`, {
      username,
      email,
      password,
    });
    return res.data;
  }

  async sendChat(message, useRag = false) {
    const endpoint = useRag ? '/chat/rag' : '/chat';
    const headers = await this.getHeaders();
    const res = await axios.post(
      `${this.baseUrl}${endpoint}`,
      { message, conversation_id: 'mobile-user' },
      { headers }
    );
    return res.data;
  }

  async getStatus() {
    const res = await axios.get(`${this.baseUrl}/status`, { timeout: 5000 });
    return res.data;
  }
}

export default new JarvisApiService();
