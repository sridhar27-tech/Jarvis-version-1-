import React, { useState, useEffect } from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import api from '../services/api';

export default function SettingsScreen({ onLogout }) {
  const [backendUrl, setBackendUrl] = useState(api.baseUrl);
  const [savedMsg, setSavedMsg] = useState('');

  useEffect(() => {
    api.init().then(() => setBackendUrl(api.baseUrl));
  }, []);

  const handleSave = async () => {
    await api.setBaseUrl(backendUrl.trim());
    setSavedMsg('Backend URL updated');
  };

  const handleLogout = async () => {
    await AsyncStorage.removeItem('jarvis_token');
    if (onLogout) onLogout();
  };

  return (
    <View style={styles.container}>
      <Text style={styles.label}>Backend Server URL</Text>
      <TextInput
        style={styles.input}
        value={backendUrl}
        onChangeText={setBackendUrl}
        autoCapitalize="none"
      />
      <TouchableOpacity style={styles.btn} onPress={handleSave}>
        <Text style={styles.btnText}>Save Connection</Text>
      </TouchableOpacity>
      {savedMsg ? <Text style={styles.saved}>{savedMsg}</Text> : null}

      <TouchableOpacity style={[styles.btn, styles.logoutBtn]} onPress={handleLogout}>
        <Text style={styles.logoutText}>Sign Out</Text>
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#000', padding: 20 },
  label: { color: '#00e5ff', marginBottom: 8, fontSize: 14 },
  input: {
    borderWidth: 1,
    borderColor: '#00e5ff',
    borderRadius: 8,
    padding: 12,
    color: '#fff',
    marginBottom: 14,
  },
  btn: { backgroundColor: '#00e5ff', padding: 14, borderRadius: 8, alignItems: 'center' },
  btnText: { color: '#000', fontWeight: 'bold' },
  saved: { color: '#10b981', marginTop: 10 },
  logoutBtn: { backgroundColor: '#1f2937', marginTop: 28 },
  logoutText: { color: '#ef4444', fontWeight: 'bold' },
});
