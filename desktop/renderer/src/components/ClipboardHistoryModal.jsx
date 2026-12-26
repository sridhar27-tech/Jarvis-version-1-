import React, { useEffect, useState } from 'react';
import axios from 'axios';

const ClipboardHistoryModal = ({ backendUrl, onInsert, onClose }) => {
  const [entries, setEntries] = useState([]);

  useEffect(() => {
    axios
      .get(`${backendUrl}/api/clipboard`)
      .then((res) => setEntries(res.data.entries || []))
      .catch(() => setEntries([]));
  }, [backendUrl]);

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-panel">
        <h2>Clipboard History</h2>
        <div className="command-list">
          {entries.length === 0 ? (
            <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>No saved clipboard snippets.</p>
          ) : (
            entries.map((entry, idx) => (
              <button
                key={idx}
                type="button"
                className="command-item"
                onClick={() => {
                  onInsert(entry.text);
                  onClose();
                }}
              >
                <span>{entry.text.slice(0, 60)}</span>
                <small>Insert</small>
              </button>
            ))
          )}
        </div>
        <div className="modal-actions">
          <button type="button" className="header-btn" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
};

export default ClipboardHistoryModal;
