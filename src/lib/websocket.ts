/**
 * Singleton WebSocket client.
 * Dispatches messages to Zustand stores and notifies subscribers.
 */
import { create } from "zustand";
import { useOrbStore } from "@/store/orbStore";
import { useConnectionStore } from "@/store/connectionStore";

const WS_URL = "ws://localhost:8765/ws";
const MAX_BACKOFF = 30_000;

type MessageHandler = (msg: Record<string, unknown>) => void;

interface WebSocketStore {
  connect: () => void;
  disconnect: () => void;
  send: (msg: object) => void;
  subscribe: (handler: MessageHandler) => () => void;
}

let ws: WebSocket | null = null;
let backoff = 1000;
let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
const subscribers = new Set<MessageHandler>();

function dispatch(msg: Record<string, unknown>) {
  const { setState, setAmplitude } = useOrbStore.getState();
  const { setError } = useConnectionStore.getState();

  switch (msg.type) {
    case "state_change":
      setState(msg.state as ReturnType<typeof useOrbStore.getState>["state"]);
      break;
    case "audio_amplitude":
      setAmplitude(msg.value as number);
      break;
    case "error":
      setError(msg.message as string);
      break;
  }

  subscribers.forEach((h) => h(msg));
}

function connect() {
  if (ws && ws.readyState === WebSocket.OPEN) return;

  ws = new WebSocket(WS_URL);

  ws.onopen = () => {
    backoff = 1000;
    const cs = useConnectionStore.getState();
    cs.setConnected(true);
    cs.setError(null);
  };

  ws.onmessage = (event) => {
    try {
      dispatch(JSON.parse(event.data));
    } catch {}
  };

  ws.onclose = () => {
    useConnectionStore.getState().setConnected(false);
    ws = null;
    // Reconnect with backoff
    reconnectTimer = setTimeout(() => {
      backoff = Math.min(backoff * 2, MAX_BACKOFF);
      connect();
    }, backoff);
  };

  ws.onerror = () => {
    ws?.close();
  };
}

function disconnect() {
  if (reconnectTimer) clearTimeout(reconnectTimer);
  ws?.close();
  ws = null;
}

function send(msg: object) {
  if (ws?.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify(msg));
  }
}

function subscribe(handler: MessageHandler) {
  subscribers.add(handler);
  return () => subscribers.delete(handler);
}

export const useWebSocket = create<WebSocketStore>(() => ({
  connect,
  disconnect,
  send,
  subscribe,
}));
