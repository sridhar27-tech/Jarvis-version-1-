import { useEffect, useRef, useState, useCallback } from 'react';

export function useWebSocket(backendUrl, clientId = 'desktop-client') {
  const wsRef = useRef(null);
  const [wsConnected, setWsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState(null);

  useEffect(() => {
    if (!backendUrl) return;
    const wsUrl = backendUrl.replace(/^http/, 'ws') + `/ws/${clientId}`;
    let socket;
    try {
      socket = new WebSocket(wsUrl);
      wsRef.current = socket;

      socket.onopen = () => setWsConnected(true);
      socket.onclose = () => setWsConnected(false);
      socket.onerror = () => setWsConnected(false);
      socket.onmessage = (event) => {
        try {
          setLastMessage(JSON.parse(event.data));
        } catch {
          setLastMessage({ type: 'raw', data: event.data });
        }
      };
    } catch {
      setWsConnected(false);
    }

    return () => {
      if (socket) socket.close();
    };
  }, [backendUrl, clientId]);

  const sendWsMessage = useCallback((payload) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(payload));
      return true;
    }
    return false;
  }, []);

  return { wsConnected, lastMessage, sendWsMessage };
}
