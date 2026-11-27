/**
 * JARVIS Desktop - Status Bar Component
 * Displays connection status and system information.
 */

import React from 'react';

const StatusBar = ({ isConnected, backendUrl }) => {
  return (
    <div className="status-bar">
      <div className="status-left">
        <div className={`status-indicator ${isConnected ? 'connected' : 'disconnected'}`}>
          <div className="status-dot"></div>
          <span>{isConnected ? 'Connected' : 'Disconnected'}</span>
        </div>
        
        <div className="status-info">
          <span className="status-label">Backend:</span>
          <span className="status-value">{backendUrl}</span>
        </div>
      </div>
      
      <div className="status-right">
        <span className="status-version">JARVIS v1.0.0</span>
      </div>
    </div>
  );
};

export default StatusBar;
