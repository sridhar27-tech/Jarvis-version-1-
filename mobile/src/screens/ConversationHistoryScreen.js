import React, { useEffect, useState } from 'react';
import { View, Text, TextInput, FlatList, TouchableOpacity, StyleSheet } from 'react-native';
import axios from 'axios';
import api from '../services/api';

export default function ConversationHistoryScreen() {
  const [messages, setMessages] = useState([]);
  const [search, setSearch] = useState('');

  const loadHistory = async () => {
    try {
      const res = await axios.get(`${api.baseUrl}/history`);
      setMessages(res.data.messages || []);
    } catch {
      setMessages([]);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const clearHistory = async () => {
    await axios.delete(`${api.baseUrl}/history`).catch(() => {});
    setMessages([]);
  };

  const filtered = messages.filter((m) =>
    (m.content || '').toLowerCase().includes(search.toLowerCase())
  );

  return (
    <View style={styles.container}>
      <View style={styles.topBar}>
        <TextInput
          style={styles.search}
          placeholder="Search history..."
          placeholderTextColor="#6b7280"
          value={search}
          onChangeText={setSearch}
        />
        <TouchableOpacity style={styles.clearBtn} onPress={clearHistory}>
          <Text style={styles.clearText}>Clear</Text>
        </TouchableOpacity>
      </View>
      <FlatList
        data={filtered}
        keyExtractor={(_item, idx) => idx.toString()}
        renderItem={({ item }) => (
          <View style={styles.row}>
            <Text style={styles.role}>{item.role === 'user' ? 'You' : 'JARVIS'}</Text>
            <Text style={styles.content}>{item.content}</Text>
          </View>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#000', padding: 12 },
  topBar: { flexDirection: 'row', gap: 8, marginBottom: 12 },
  search: { flex: 1, borderWidth: 1, borderColor: '#00e5ff', borderRadius: 8, padding: 10, color: '#fff' },
  clearBtn: { backgroundColor: '#7f1d1d', justifyContent: 'center', paddingHorizontal: 14, borderRadius: 8 },
  clearText: { color: '#fff', fontWeight: 'bold' },
  row: { padding: 12, borderRadius: 8, backgroundColor: '#0a0f14', marginBottom: 8 },
  role: { color: '#00e5ff', fontWeight: 'bold', marginBottom: 4 },
  content: { color: '#e5e7eb' },
});
