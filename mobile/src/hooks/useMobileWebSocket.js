import { useEffect, useRef, useState } from 'react';
import api from '../services/api';

export function useMobileWebSocket(clientId = 'mobile-client') {
  const wsRef = useRef(null);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const wsUrl = api.baseUrl.replace(/^http/, 'ws') + `/ws/${clientId}`;
    let ws;
    try {
      ws = new WebSocket(wsUrl);
      wsRef.current = ws;
      ws.onopen = () => setConnected(true);
      ws.onclose = () => setConnected(false);
      ws.onerror = () => setConnected(false);
    } catch {
      setConnected(false);
    }
    return () => {
      if (ws) ws.close();
    };
  }, [clientId]);

  return { connected };
}
