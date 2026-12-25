import AsyncStorage from '@react-native-async-storage/async-storage';
import api from './api';

const QUEUE_KEY = 'jarvis_offline_queue';

export async function enqueueMessage(message, useRag = false) {
  const existing = await getQueuedMessages();
  const next = [
    ...existing,
    { id: Date.now().toString(), message, useRag, createdAt: new Date().toISOString() },
  ];
  await AsyncStorage.setItem(QUEUE_KEY, JSON.stringify(next));
  return next.length;
}

export async function getQueuedMessages() {
  const raw = await AsyncStorage.getItem(QUEUE_KEY);
  if (!raw) return [];
  try {
    return JSON.parse(raw);
  } catch {
    return [];
  }
}

export async function flushOfflineQueue() {
  const queue = await getQueuedMessages();
  if (queue.length === 0) return { flushed: 0, remaining: 0 };

  const remaining = [];
  let flushed = 0;
  for (const item of queue) {
    try {
      await api.sendChat(item.message, item.useRag);
      flushed += 1;
    } catch {
      remaining.push(item);
    }
  }
  await AsyncStorage.setItem(QUEUE_KEY, JSON.stringify(remaining));
  return { flushed, remaining: remaining.length };
}
