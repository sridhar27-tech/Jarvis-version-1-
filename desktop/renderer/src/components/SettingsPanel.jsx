import React, { useState } from 'react';
import axios from 'axios';

const SettingsPanel = ({
  backendUrl,
  theme,
  onThemeChange,
  onClose,
  currentModel,
  onModelChange,
}) => {
  const [model, setModel] = useState(currentModel || 'llama3');
  const [personality, setPersonality] = useState('professional');
  const [language, setLanguage] = useState('en');
  const [status, setStatus] = useState('');

  const handleSave = async (e) => {
    e.preventDefault();
    setStatus('Saving...');
    try {
      await axios.post(`${backendUrl}/api/models/switch`, { model_name: model }).catch(() => {});
      await axios.post(`${backendUrl}/api/personality/mode`, { mode: personality }).catch(() => {});
      if (onModelChange) onModelChange(model);
      localStorage.setItem('jarvis_model', model);
      localStorage.setItem('jarvis_personality', personality);
      localStorage.setItem('jarvis_language', language);
      setStatus('Settings saved');
    } catch (err) {
      setStatus(`Error: ${err.message}`);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-panel">
        <h2>JARVIS Settings</h2>
        <form onSubmit={handleSave}>
          <div className="form-group">
            <label htmlFor="settings-model">AI Model</label>
            <select id="settings-model" value={model} onChange={(e) => setModel(e.target.value)}>
              <option value="llama3">Ollama - Llama 3</option>
              <option value="mistral">Ollama - Mistral</option>
              <option value="gpt-4o-mini">OpenAI - GPT-4o Mini</option>
              <option value="claude-3-5-sonnet">Anthropic - Claude 3.5 Sonnet</option>
            </select>
          </div>
          <div className="form-group">
            <label htmlFor="settings-personality">Personality Mode</label>
            <select
              id="settings-personality"
              value={personality}
              onChange={(e) => setPersonality(e.target.value)}
            >
              <option value="professional">Professional</option>
              <option value="casual">Casual</option>
              <option value="technical">Technical</option>
              <option value="creative">Creative</option>
            </select>
          </div>
          <div className="form-group">
            <label htmlFor="settings-language">Voice Language</label>
            <select
              id="settings-language"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
            >
              <option value="en">English (EN)</option>
              <option value="es">Spanish (ES)</option>
              <option value="fr">French (FR)</option>
              <option value="de">German (DE)</option>
              <option value="hi">Hindi (HI)</option>
            </select>
          </div>
          <div className="form-group">
            <label htmlFor="settings-theme">Interface Theme</label>
            <select
              id="settings-theme"
              value={theme}
              onChange={(e) => onThemeChange(e.target.value)}
            >
              <option value="dark">Iron Man Dark</option>
              <option value="cyberpunk">Cyberpunk Neon</option>
              <option value="light">Minimal Light</option>
            </select>
          </div>
          {status && <p style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>{status}</p>}
          <div className="modal-actions">
            <button type="button" className="header-btn" onClick={onClose}>
              Close
            </button>
            <button type="submit" className="header-btn">
              Save Changes
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default SettingsPanel;
