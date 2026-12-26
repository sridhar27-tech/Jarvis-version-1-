import React, { useEffect, useState } from 'react';
import axios from 'axios';

const NotificationsDrawer = ({ backendUrl, onClose }) => {
  const [items, setItems] = useState([]);

  const load = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/notifications`);
      setItems(res.data.notifications || []);
    } catch {
      setItems([]);
    }
  };

  useEffect(() => {
    load();
  }, [backendUrl]);

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-panel">
        <h2>Notifications</h2>
        <div className="command-list">
          {items.length === 0 ? (
            <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>No notifications.</p>
          ) : (
            items.map((n) => (
              <div key={n.id} className="command-item">
                <div>
                  <strong>{n.title}</strong>
                  <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{n.body}</div>
                </div>
                <small>{n.read ? 'Read' : n.level}</small>
              </div>
            ))
          )}
        </div>
        <div className="modal-actions">
          <button
            type="button"
            className="header-btn"
            onClick={() => axios.delete(`${backendUrl}/api/notifications`).then(load)}
          >
            Clear All
          </button>
          <button type="button" className="header-btn" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
};

export default NotificationsDrawer;
