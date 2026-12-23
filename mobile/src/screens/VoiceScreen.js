import React, { useState } from 'react';
import { View, Text, TouchableOpacity, StyleSheet } from 'react-native';
import { Audio } from 'expo-av';

export default function VoiceScreen() {
  const [recording, setRecording] = useState(null);
  const [statusText, setStatusText] = useState('Tap to start voice command');

  const toggleRecording = async () => {
    try {
      if (recording) {
        setStatusText('Processing voice input...');
        await recording.stopAndUnloadAsync();
        setRecording(null);
        setStatusText('Recording saved. Tap to speak again.');
      } else {
        const perm = await Audio.requestPermissionsAsync();
        if (perm.status !== 'granted') {
          setStatusText('Microphone permission denied');
          return;
        }
        await Audio.setAudioModeAsync({ allowsRecordingIOS: true, playsInSilentModeIOS: true });
        const { recording: nextRecording } = await Audio.Recording.createAsync(
          Audio.RecordingOptionsPresets.HIGH_QUALITY
        );
        setRecording(nextRecording);
        setStatusText('Listening... Tap to stop');
      }
    } catch (err) {
      setStatusText(`Voice error: ${err.message}`);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.status}>{statusText}</Text>
      <TouchableOpacity
        style={[styles.micBtn, recording && styles.micActive]}
        onPress={toggleRecording}
      >
        <Text style={styles.micText}>{recording ? 'STOP' : 'TALK'}</Text>
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#000', justifyContent: 'center', alignItems: 'center', padding: 24 },
  status: { color: '#00e5ff', fontSize: 16, marginBottom: 32, textAlign: 'center' },
  micBtn: {
    width: 140,
    height: 140,
    borderRadius: 70,
    borderWidth: 3,
    borderColor: '#00e5ff',
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#0a0f14',
  },
  micActive: { borderColor: '#ff2a85', backgroundColor: '#2b0918' },
  micText: { color: '#fff', fontSize: 20, fontWeight: 'bold' },
});
