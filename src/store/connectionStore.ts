import { create } from "zustand";

interface ConnectionStore {
  connected: boolean;
  lastError: string | null;
  setConnected: (v: boolean) => void;
  setError: (e: string | null) => void;
}

export const useConnectionStore = create<ConnectionStore>((set) => ({
  connected: false,
  lastError: null,
  setConnected: (connected) => set({ connected }),
  setError: (lastError) => set({ lastError }),
}));
