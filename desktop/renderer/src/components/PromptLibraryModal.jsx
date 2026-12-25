import React, { useEffect, useState } from 'react';
import axios from 'axios';

const PromptLibraryModal = ({ backendUrl, onSelectPrompt, onClose }) => {
  const [prompts, setPrompts] = useState([]);

  useEffect(() => {
    axios
      .get(`${backendUrl}/api/prompts`)
      .then((res) => setPrompts(res.data.prompts || []))
      .catch(() => setPrompts([]));
  }, [backendUrl]);

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-panel">
        <h2>Prompt Library</h2>
        <div className="command-list">
          {prompts.map((item) => (
            <button
              key={item.template_id}
              type="button"
              className="command-item"
              onClick={() => {
                onSelectPrompt(item.template);
                onClose();
              }}
            >
              <span>
                <strong>{item.title}</strong> ({item.category})
              </span>
              <small>Insert</small>
            </button>
          ))}
          {prompts.length === 0 && (
            <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>No prompt templates loaded.</p>
          )}
        </div>
        <div className="modal-actions">
          <button type="button" className="header-btn" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
};

export default PromptLibraryModal;
