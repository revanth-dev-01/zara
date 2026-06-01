import { useConnectionStore } from "@/store/connectionStore";
import { useOrbStore } from "@/store/orbStore";

const STATE_META: Record<string, { label: string; color: string }> = {
  idle:      { label: "Standby",    color: "oklch(0.45 0.04 268)" },
  listening: { label: "Listening",  color: "oklch(0.75 0.17 198)" },
  thinking:  { label: "Processing", color: "oklch(0.80 0.17 82)"  },
  speaking:  { label: "Speaking",   color: "oklch(0.68 0.24 295)" },
};

export function Topbar() {
  const connected = useConnectionStore((s) => s.connected);
  const state = useOrbStore((s) => s.state);
  const meta = STATE_META[state] ?? STATE_META.idle;

  return (
    <header
      className="h-13 flex items-center justify-between px-6"
      style={{
        borderBottom: "1px solid oklch(0.28 0.025 268 / 0.4)",
        background: "oklch(0.12 0.018 268 / 0.7)",
        backdropFilter: "blur(12px)",
        height: "52px",
      }}
    >
      <span
        className="text-white/25 text-xs tracking-[0.18em] uppercase"
        style={{ fontFamily: "Space Grotesk, sans-serif" }}
      >
        Dashboard
      </span>

      <div className="flex items-center gap-3">
        {/* State badge */}
        <div
          className="flex items-center gap-2 px-3 py-1 rounded-full text-xs"
          style={{
            background: `${meta.color.replace(")", " / 0.10)")}`,
            border: `1px solid ${meta.color.replace(")", " / 0.25)")}`,
            color: meta.color,
            fontFamily: "Space Grotesk, sans-serif",
          }}
        >
          <span
            className="w-1.5 h-1.5 rounded-full"
            style={{
              background: meta.color,
              boxShadow: state !== "idle" ? `0 0 6px ${meta.color}` : "none",
            }}
          />
          {meta.label}
        </div>

        {/* Connection */}
        <div
          className={`flex items-center gap-1.5 text-xs px-3 py-1 rounded-full`}
          style={{
            background: connected ? "oklch(0.75 0.17 155 / 0.08)" : "oklch(0.65 0.20 25 / 0.08)",
            border: connected ? "1px solid oklch(0.75 0.17 155 / 0.25)" : "1px solid oklch(0.65 0.20 25 / 0.25)",
            color: connected ? "oklch(0.75 0.17 155)" : "oklch(0.65 0.20 25)",
            fontFamily: "Space Grotesk, sans-serif",
          }}
        >
          <span
            className="w-1.5 h-1.5 rounded-full"
            style={{ background: connected ? "oklch(0.75 0.17 155)" : "oklch(0.65 0.20 25)" }}
          />
          {connected ? "Live" : "Offline"}
        </div>
      </div>
    </header>
  );
}
