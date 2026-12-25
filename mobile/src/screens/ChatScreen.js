import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  FlatList,
  Switch,
  StyleSheet,
} from 'react-native';
import api from '../services/api';
import { enqueueMessage, flushOfflineQueue } from '../services/offlineQueue';
import { useMobileWebSocket } from '../hooks/useMobileWebSocket';

export default function ChatScreen({ route }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [useRag, setUseRag] = useState(false);
  const [loading, setLoading] = useState(false);
  const { connected } = useMobileWebSocket();

  useEffect(() => {
    if (route?.params?.presetPrompt) {
      setInput(route.params.presetPrompt);
    }
  }, [route?.params?.presetPrompt]);

  useEffect(() => {
    if (connected) {
      flushOfflineQueue().catch(() => {});
    }
  }, [connected]);

  const handleSend = async () => {
    if (!input.trim() || loading) return;
    const text = input.trim();
    setInput('');
    setMessages((prev) => [...prev, { id: Date.now().toString(), role: 'user', content: text }]);
    setLoading(true);
    try {
      const data = await api.sendChat(text, useRag);
      setMessages((prev) => [
        ...prev,
        { id: `${Date.now()}-ai`, role: 'assistant', content: data.response },
      ]);
    } catch (err) {
      await enqueueMessage(text, useRag);
      setMessages((prev) => [
        ...prev,
        { id: `${Date.now()}-err`, role: 'assistant', content: `Queued offline (${err.message})` },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <View style={styles.ragBar}>
        <Text style={styles.ragLabel}>
          RAG Knowledge Base {connected ? '• Live' : '• Offline'}
        </Text>
        <Switch value={useRag} onValueChange={setUseRag} />
      </View>
      <FlatList
        data={messages}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => (
          <View style={[styles.bubble, item.role === 'user' ? styles.user : styles.assistant]}>
            <Text style={styles.bubbleText}>{item.content}</Text>
          </View>
        )}
        contentContainerStyle={{ padding: 12 }}
      />
      <View style={styles.inputRow}>
        <TextInput
          style={styles.input}
          placeholder="Ask JARVIS..."
          placeholderTextColor="#6b7280"
          value={input}
          onChangeText={setInput}
        />
        <TouchableOpacity style={styles.sendBtn} onPress={handleSend} disabled={loading}>
          <Text style={styles.sendText}>{loading ? '...' : 'Send'}</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#000' },
  ragBar: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: '#1f2937',
  },
  ragLabel: { color: '#00e5ff', fontSize: 13 },
  bubble: { padding: 12, borderRadius: 10, marginBottom: 8, maxWidth: '82%' },
  user: { alignSelf: 'flex-end', backgroundColor: '#005f73' },
  assistant: { alignSelf: 'flex-start', backgroundColor: '#111827', borderWidth: 1, borderColor: '#00e5ff' },
  bubbleText: { color: '#fff' },
  inputRow: { flexDirection: 'row', padding: 10, borderTopWidth: 1, borderTopColor: '#1f2937' },
  input: { flex: 1, color: '#fff', borderWidth: 1, borderColor: '#00e5ff', borderRadius: 8, padding: 10 },
  sendBtn: { marginLeft: 8, backgroundColor: '#00e5ff', paddingHorizontal: 16, justifyContent: 'center', borderRadius: 8 },
  sendText: { color: '#000', fontWeight: 'bold' },
});
