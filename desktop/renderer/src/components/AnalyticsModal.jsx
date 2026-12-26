import React, { useEffect, useState } from 'react';
import axios from 'axios';

const AnalyticsModal = ({ backendUrl, onClose }) => {
  const [data, setData] = useState(null);

  useEffect(() => {
    axios
      .get(`${backendUrl}/api/analytics/summary`)
      .then((res) => setData(res.data))
      .catch(() => setData(null));
  }, [backendUrl]);

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-panel">
        <h2>Usage Analytics</h2>
        {data ? (
          <div style={{ fontSize: '13px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div><strong>Total Tracked Events:</strong> {data.total_events}</div>
            <div><strong>Skills:</strong> {JSON.stringify(data.skills)}</div>
            <div><strong>Models:</strong> {JSON.stringify(data.models)}</div>
            <div><strong>Features:</strong> {JSON.stringify(data.features)}</div>
          </div>
        ) : (
          <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Analytics unavailable.</p>
        )}
        <div className="modal-actions">
          <button type="button" className="header-btn" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
};

export default AnalyticsModal;
