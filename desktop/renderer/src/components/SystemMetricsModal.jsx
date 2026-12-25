import React, { useEffect, useState } from 'react';
import axios from 'axios';

const SystemMetricsModal = ({ backendUrl, onClose }) => {
  const [health, setHealth] = useState(null);
  const [metrics, setMetrics] = useState(null);

  useEffect(() => {
    Promise.all([
      axios.get(`${backendUrl}/api/health/detailed`).then((r) => r.data).catch(() => null),
      axios.get(`${backendUrl}/api/metrics`).then((r) => r.data).catch(() => null),
    ]).then(([h, m]) => {
      setHealth(h);
      setMetrics(m);
    });
  }, [backendUrl]);

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-panel">
        <h2>System Telemetry & Metrics</h2>
        {health ? (
          <div className="metrics-grid">
            <div><strong>Version:</strong> {health.version}</div>
            <div><strong>Python:</strong> {health.python_version}</div>
            <div><strong>Cache Backend:</strong> {health.cache?.backend}</div>
            <div><strong>Cache Hit Rate:</strong> {health.cache?.hit_rate_percent}%</div>
            <div><strong>Scheduled Jobs:</strong> {health.scheduled_jobs}</div>
            <div><strong>Plugins:</strong> {health.plugins_loaded}</div>
          </div>
        ) : (
          <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Backend telemetry unavailable.</p>
        )}
        {metrics && (
          <div style={{ marginTop: '12px', fontSize: '13px' }}>
            <div><strong>Total Requests:</strong> {metrics.total_requests}</div>
            <div><strong>Total Errors:</strong> {metrics.total_errors}</div>
            <div><strong>Uptime:</strong> {metrics.uptime_seconds}s</div>
          </div>
        )}
        <div className="modal-actions">
          <button type="button" className="header-btn" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
};

export default SystemMetricsModal;
