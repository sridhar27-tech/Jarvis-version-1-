/**
 * JARVIS Desktop - Main Application Component
 */

import React, { useState, useEffect } from 'react';
import axios from 'axios';
import ChatWindow from './components/ChatWindow';
import VoiceButton from './components/VoiceButton';
import StatusBar from './components/StatusBar';
import ThemeSelector from './components/ThemeSelector';
import VoiceVisualizer from './components/VoiceVisualizer';
import AuthModal from './components/AuthModal';
import UserProfile from './components/UserProfile';
import SettingsPanel from './components/SettingsPanel';
import { useWebSocket } from './hooks/useWebSocket';

const App = () => {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [backendUrl, setBackendUrl] = useState('http://127.0.0.1:8000');
  const [isConnected, setIsConnected] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [theme, setTheme] = useState(() => localStorage.getItem('jarvis_theme') || 'dark');
  const [currentModel, setCurrentModel] = useState(() => localStorage.getItem('jarvis_model') || 'llama3');
  const [showSettings, setShowSettings] = useState(false);
  const [showAuth, setShowAuth] = useState(false);
  const [user, setUser] = useState(() => {
    const username = localStorage.getItem('jarvis_user');
    return username ? { username } : null;
  });

  const { wsConnected } = useWebSocket(backendUrl);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('jarvis_theme', theme);
  }, [theme]);

  // Initialize backend connection
  useEffect(() => {
    const initBackend = async () => {
      if (window.electron) {
        const url = await window.electron.getBackendUrl();
        setBackendUrl(url);
      }
      checkConnection();
    };
    
    initBackend();
    
    // Check connection every 10 seconds
    const interval = setInterval(checkConnection, 10000);
    return () => clearInterval(interval);
  }, []);

  // Check backend connection
  const checkConnection = async () => {
    try {
      const response = await axios.get(`${backendUrl}/status`, { timeout: 5000 });
      setIsConnected(response.data.status === 'online');
    } catch (error) {
      setIsConnected(false);
    }
  };

  // Send text message
  const sendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = {
      role: 'user',
      content: inputMessage,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);

    try {
      const response = await axios.post(`${backendUrl}/chat`, {
        message: inputMessage,
        conversation_id: 'desktop-user'
      });

      const assistantMessage = {
        role: 'assistant',
        content: response.data.response,
        timestamp: response.data.timestamp
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Error sending message:', error);
      
      const errorMessage = {
        role: 'assistant',
        content: `Error: ${error.message}. Please ensure the backend server is running.`,
        timestamp: new Date().toISOString(),
        isError: true
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  // Handle voice input
  const handleVoiceInput = async () => {
    if (isListening || isLoading) return;

    setIsListening(true);
    setIsLoading(true);

    try {
      const response = await axios.post(`${backendUrl}/voice`, {
        use_microphone: true,
        speak_response: true
      }, { timeout: 30000 });

      if (response.data.success && response.data.transcribed_text) {
        const userMessage = {
          role: 'user',
          content: response.data.transcribed_text,
          timestamp: new Date().toISOString(),
          isVoice: true
        };

        const assistantMessage = {
          role: 'assistant',
          content: response.data.response,
          timestamp: new Date().toISOString(),
          isVoice: true
        };

        setMessages(prev => [...prev, userMessage, assistantMessage]);
      } else {
        throw new Error('Voice recognition failed');
      }
    } catch (error) {
      console.error('Error with voice input:', error);
      
      const errorMessage = {
        role: 'assistant',
        content: `Voice error: ${error.message}. Please check microphone permissions.`,
        timestamp: new Date().toISOString(),
        isError: true
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsListening(false);
      setIsLoading(false);
    }
  };

  // Load conversation history
  const loadHistory = async () => {
    try {
      const response = await axios.get(`${backendUrl}/history`);
      setMessages(response.data.messages);
    } catch (error) {
      console.error('Error loading history:', error);
    }
  };

  // Clear conversation history
  const clearHistory = async () => {
    try {
      await axios.delete(`${backendUrl}/history`);
      setMessages([]);
    } catch (error) {
      console.error('Error clearing history:', error);
    }
  };

  // Handle Enter key
  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-content">
          <h1 className="app-title">
            <span className="title-jarvis">JARVIS</span>
            <span className="title-subtitle">AI Assistant</span>
          </h1>
          <div className="header-actions">
            <VoiceVisualizer isActive={isListening || isLoading} />
            <ThemeSelector theme={theme} onChange={setTheme} />
            <button className="header-btn" onClick={() => setShowSettings(true)} title="Settings">
              ⚙️ Settings
            </button>
            <UserProfile
              user={user}
              onLoginClick={() => setShowAuth(true)}
              onLogout={() => {
                localStorage.removeItem('jarvis_token');
                localStorage.removeItem('jarvis_user');
                setUser(null);
              }}
            />
            <button className="btn-action" onClick={loadHistory} title="Load History">
              📜
            </button>
            <button className="btn-action" onClick={clearHistory} title="Clear History">
              🗑️
            </button>
          </div>
        </div>
      </header>

      <main className="app-main">
        <ChatWindow messages={messages} isLoading={isLoading} />
        
        <div className="input-container">
          <div className="input-wrapper">
            <textarea
              className="message-input"
              placeholder="Ask JARVIS anything..."
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyPress={handleKeyPress}
              disabled={isLoading}
              rows={1}
            />
            <button 
              className="btn-send"
              onClick={sendMessage}
              disabled={isLoading || !inputMessage.trim()}
            >
              ➤
            </button>
          </div>
          
          <VoiceButton 
            onClick={handleVoiceInput}
            isListening={isListening}
            disabled={isLoading}
          />
        </div>
      </main>

      <StatusBar 
        isConnected={isConnected || wsConnected}
        backendUrl={backendUrl}
      />

      {showAuth && (
        <AuthModal
          backendUrl={backendUrl}
          onClose={() => setShowAuth(false)}
          onAuthSuccess={(u) => setUser(u)}
        />
      )}

      {showSettings && (
        <SettingsPanel
          backendUrl={backendUrl}
          theme={theme}
          onThemeChange={setTheme}
          currentModel={currentModel}
          onModelChange={setCurrentModel}
          onClose={() => setShowSettings(false)}
        />
      )}
    </div>
  );
};

export default App;
