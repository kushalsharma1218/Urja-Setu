import { useEffect, useRef, useState, useCallback } from 'react';

const WS_URL = (import.meta.env.VITE_WS_URL || 'ws://localhost:8000') + '/ws/live';
const MAX_EVENTS = 50;

export default function useLiveStream() {
  const [events, setEvents]       = useState([]);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef(null);
  const retryTimer = useRef(null);

  const connect = useCallback(() => {
    try {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen  = () => setConnected(true);
      ws.onclose = () => {
        setConnected(false);
        // Auto-reconnect after 5 s
        retryTimer.current = setTimeout(connect, 5_000);
      };
      ws.onerror = () => ws.close();

      ws.onmessage = (e) => {
        try {
          const data = JSON.parse(e.data);
          setEvents((prev) => [data, ...prev].slice(0, MAX_EVENTS));
        } catch (_) {}
      };
    } catch (_) {}
  }, []);

  useEffect(() => {
    connect();
    return () => {
      clearTimeout(retryTimer.current);
      wsRef.current?.close();
    };
  }, [connect]);

  return { events, connected };
}
