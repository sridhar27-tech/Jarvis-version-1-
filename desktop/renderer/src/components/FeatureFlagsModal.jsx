import React, { useEffect, useState } from 'react';
import axios from 'axios';

const FeatureFlagsModal = ({ backendUrl, onClose }) => {
  const [flags, setFlags] = useState([]);

  const loadFlags = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/flags`);
      setFlags(res.data.flags || []);
    } catch {
      setFlags([]);
    }
  };

  useEffect(() => {
    loadFlags();
  }, [backendUrl]);

  const toggleFlag = async (flag) => {
    await axios.put(`${backendUrl}/api/flags/${flag.name}`, {
      enabled: !flag.enabled,
      description: flag.description,
    });
    loadFlags();
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-panel">
        <h2>Feature Flags</h2>
        <div className="command-list">
          {flags.map((f) => (
            <div key={f.name} className="command-item">
              <div>
                <strong>{f.name}</strong>
                <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{f.description}</div>
              </div>
              <button type="button" className="header-btn" onClick={() => toggleFlag(f)}>
                {f.enabled ? 'ON' : 'OFF'}
              </button>
            </div>
          ))}
        </div>
        <div className="modal-actions">
          <button type="button" className="header-btn" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
};

export default FeatureFlagsModal;
