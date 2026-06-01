import { create } from "zustand";

export type OrbState = "idle" | "listening" | "thinking" | "speaking";

interface OrbStore {
  state: OrbState;
  amplitude: number;
  setState: (s: OrbState) => void;
  setAmplitude: (a: number) => void;
}

export const useOrbStore = create<OrbStore>((set) => ({
  state: "idle",
  amplitude: 0,
  setState: (state) => set({ state }),
  setAmplitude: (amplitude) => set({ amplitude }),
}));
