import React, { useEffect, useState } from 'react';
import { View, Text, FlatList, TouchableOpacity, StyleSheet } from 'react-native';
import axios from 'axios';
import api from '../services/api';

export default function PromptTemplatesScreen({ navigation }) {
  const [prompts, setPrompts] = useState([]);

  useEffect(() => {
    axios
      .get(`${api.baseUrl}/api/prompts`)
      .then((res) => setPrompts(res.data.prompts || []))
      .catch(() => setPrompts([]));
  }, []);

  return (
    <View style={styles.container}>
      <FlatList
        data={prompts}
        keyExtractor={(item) => item.template_id}
        renderItem={({ item }) => (
          <TouchableOpacity
            style={styles.card}
            onPress={() => navigation.navigate('Chat', { presetPrompt: item.template })}
          >
            <Text style={styles.title}>{item.title}</Text>
            <Text style={styles.category}>{item.category}</Text>
          </TouchableOpacity>
        )}
        ListEmptyComponent={<Text style={styles.empty}>No prompt templates available.</Text>}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#000', padding: 14 },
  card: {
    padding: 14,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: '#00e5ff',
    backgroundColor: '#0a0f14',
    marginBottom: 10,
  },
  title: { color: '#00e5ff', fontWeight: 'bold', fontSize: 15 },
  category: { color: '#9ca3af', fontSize: 12, marginTop: 4 },
  empty: { color: '#6b7280', textAlign: 'center', marginTop: 24 },
});
