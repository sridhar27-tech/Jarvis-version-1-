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
import CommandPalette from './components/CommandPalette';
import KnowledgeBasePanel from './components/KnowledgeBasePanel';
import PluginsPanel from './components/PluginsPanel';
import PromptLibraryModal from './components/PromptLibraryModal';
import SystemMetricsModal from './components/SystemMetricsModal';
import ConversationExportButton from './components/ConversationExportButton';
import FeatureFlagsModal from './components/FeatureFlagsModal';
import AnalyticsModal from './components/AnalyticsModal';
import TodoPanel from './components/TodoPanel';
import NotificationsDrawer from './components/NotificationsDrawer';
import ClipboardHistoryModal from './components/ClipboardHistoryModal';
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
  const [showPalette, setShowPalette] = useState(false);
  const [showKnowledgeBase, setShowKnowledgeBase] = useState(false);
  const [showPlugins, setShowPlugins] = useState(false);
  const [showPrompts, setShowPrompts] = useState(false);
  const [showMetrics, setShowMetrics] = useState(false);
  const [showFlags, setShowFlags] = useState(false);
  const [showAnalytics, setShowAnalytics] = useState(false);
  const [showTodos, setShowTodos] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);
  const [showClipboard, setShowClipboard] = useState(false);
  const [user, setUser] = useState(() => {
    const username = localStorage.getItem('jarvis_user');
    return username ? { username } : null;
  });

  const { wsConnected } = useWebSocket(backendUrl);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('jarvis_theme', theme);
  }, [theme]);

  useEffect(() => {
    const onKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setShowPalette((prev) => !prev);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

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
            <button className="header-btn" onClick={() => setShowPalette(true)} title="Command Palette (Ctrl+K)">
              ⌘ Palette
            </button>
            <button className="header-btn" onClick={() => setShowPrompts(true)} title="Prompt Library">
              Prompts
            </button>
            <button className="header-btn" onClick={() => setShowKnowledgeBase(true)} title="Knowledge Base">
              RAG
            </button>
            <button className="header-btn" onClick={() => setShowPlugins(true)} title="Plugins">
              Plugins
            </button>
            <button className="header-btn" onClick={() => setShowMetrics(true)} title="System Metrics">
              Metrics
            </button>
            <ConversationExportButton messages={messages} />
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

      {showPalette && (
        <CommandPalette
          onClose={() => setShowPalette(false)}
          actions={[
            { id: 'kb', label: 'Open Knowledge Base (RAG)', run: () => setShowKnowledgeBase(true) },
            { id: 'prompts', label: 'Open Prompt Library', run: () => setShowPrompts(true) },
            { id: 'plugins', label: 'Manage Plugins', run: () => setShowPlugins(true) },
            { id: 'metrics', label: 'View System Metrics', run: () => setShowMetrics(true) },
            { id: 'flags', label: 'Manage Feature Flags', run: () => setShowFlags(true) },
            { id: 'analytics', label: 'View Usage Analytics', run: () => setShowAnalytics(true) },
            { id: 'todos', label: 'Open Tasks & TODOs', run: () => setShowTodos(true) },
            { id: 'notifications', label: 'Open Notifications', run: () => setShowNotifications(true) },
            { id: 'clipboard', label: 'Open Clipboard History', run: () => setShowClipboard(true) },
            { id: 'settings', label: 'Open Settings', run: () => setShowSettings(true) },
          ]}
        />
      )}

      {showKnowledgeBase && (
        <KnowledgeBasePanel backendUrl={backendUrl} onClose={() => setShowKnowledgeBase(false)} />
      )}

      {showPlugins && (
        <PluginsPanel backendUrl={backendUrl} onClose={() => setShowPlugins(false)} />
      )}

      {showPrompts && (
        <PromptLibraryModal
          backendUrl={backendUrl}
          onSelectPrompt={(tpl) => setInputMessage(tpl)}
          onClose={() => setShowPrompts(false)}
        />
      )}

      {showMetrics && (
        <SystemMetricsModal backendUrl={backendUrl} onClose={() => setShowMetrics(false)} />
      )}

      {showFlags && (
        <FeatureFlagsModal backendUrl={backendUrl} onClose={() => setShowFlags(false)} />
      )}

      {showAnalytics && (
        <AnalyticsModal backendUrl={backendUrl} onClose={() => setShowAnalytics(false)} />
      )}

      {showTodos && <TodoPanel onClose={() => setShowTodos(false)} />}

      {showNotifications && (
        <NotificationsDrawer backendUrl={backendUrl} onClose={() => setShowNotifications(false)} />
      )}

      {showClipboard && (
        <ClipboardHistoryModal
          backendUrl={backendUrl}
          onInsert={(txt) => setInputMessage(txt)}
          onClose={() => setShowClipboard(false)}
        />
      )}
    </div>
  );
};

export default App;
