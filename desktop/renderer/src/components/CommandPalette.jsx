import React, { useState, useEffect } from 'react';

const CommandPalette = ({ actions = [], onClose }) => {
  const [query, setQuery] = useState('');

  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  const filtered = actions.filter((a) =>
    a.label.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-panel command-palette">
        <h2>Command Palette (Ctrl+K)</h2>
        <div className="form-group">
          <input
            autoFocus
            placeholder="Type a command..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        <div className="command-list">
          {filtered.map((action) => (
            <button
              key={action.id}
              type="button"
              className="command-item"
              onClick={() => {
                action.run();
                onClose();
              }}
            >
              <span>{action.label}</span>
              {action.shortcut && <kbd>{action.shortcut}</kbd>}
            </button>
          ))}
          {filtered.length === 0 && (
            <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>No matching commands.</p>
          )}
        </div>
      </div>
    </div>
  );
};

export default CommandPalette;
