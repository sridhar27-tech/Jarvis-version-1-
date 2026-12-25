import React, { useEffect, useState } from 'react';
import axios from 'axios';

const PluginsPanel = ({ backendUrl, onClose }) => {
  const [plugins, setPlugins] = useState([]);
  const [error, setError] = useState('');

  const loadPlugins = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/plugins`);
      setPlugins(res.data.plugins || []);
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadPlugins();
  }, [backendUrl]);

  const togglePlugin = async (plugin) => {
    const action = plugin.enabled ? 'disable' : 'enable';
    await axios.post(`${backendUrl}/api/plugins/${plugin.name}/${action}`);
    loadPlugins();
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-panel">
        <h2>JARVIS Plugins</h2>
        {error && <p style={{ color: '#ff5252', fontSize: '13px' }}>{error}</p>}
        {plugins.length === 0 ? (
          <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
            No plugins discovered. Add plugin folders under backend/plugins/.
          </p>
        ) : (
          <div className="command-list">
            {plugins.map((p) => (
              <div key={p.name} className="command-item">
                <div>
                  <strong>{p.name}</strong> <small>v{p.version}</small>
                  <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{p.description}</div>
                </div>
                <button type="button" className="header-btn" onClick={() => togglePlugin(p)}>
                  {p.enabled ? 'Disable' : 'Enable'}
                </button>
              </div>
            ))}
          </div>
        )}
        <div className="modal-actions">
          <button
            type="button"
            className="header-btn"
            onClick={() => axios.post(`${backendUrl}/api/plugins/reload`).then(loadPlugins)}
          >
            Reload
          </button>
          <button type="button" className="header-btn" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
};

export default PluginsPanel;
