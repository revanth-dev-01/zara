import type { FC } from "react";
import { useStatus } from "@/lib/api";
import { OrbScene } from "@/components/orb/OrbScene";
import { Activity, CheckSquare, Zap, Clock, type LucideProps } from "lucide-react";

type IconComponent = FC<LucideProps>;

const ACCENT_CYAN = "oklch(0.75 0.17 198)";

function KpiTile({
  icon: Icon,
  label,
  value,
  accent = false,
}: {
  icon: IconComponent;
  label: string;
  value: string | number;
  accent?: boolean;
}) {
  const color = accent ? ACCENT_CYAN : "oklch(0.93 0.008 268)";
  return (
    <div
      className="rounded-xl p-4 flex flex-col gap-2 transition-colors"
      style={{
        background: "oklch(0.155 0.018 268 / 0.8)",
        border: "1px solid oklch(0.28 0.025 268 / 0.6)",
      }}
    >
      <div
        className="flex items-center gap-1.5 text-[11px] uppercase tracking-widest"
        style={{ color: "oklch(0.45 0.02 268)", fontFamily: "Space Grotesk, sans-serif" }}
      >
        <Icon size={11} />
        {label}
      </div>
      <div
        className="text-2xl font-semibold tabular-nums"
        style={{ color, fontFamily: "Space Grotesk, sans-serif" }}
      >
        {value}
      </div>
    </div>
  );
}

function formatLatency(ms: number) {
  return ms > 0 ? `${ms}ms` : "—";
}


export function HeroBar() {
  const { data } = useStatus();

  return (
    <div
      className="relative rounded-2xl p-6 overflow-hidden"
      style={{
        background: "linear-gradient(135deg, oklch(0.155 0.02 280 / 0.9), oklch(0.13 0.018 268 / 0.9))",
        border: "1px solid oklch(0.28 0.03 292 / 0.5)",
        backdropFilter: "blur(20px)",
      }}
    >
      {/* Ambient violet glow top-left */}
      <div
        className="absolute -top-16 -left-16 w-56 h-56 rounded-full pointer-events-none"
        style={{
          background: "radial-gradient(circle, oklch(0.64 0.24 292 / 0.15), transparent 70%)",
          filter: "blur(40px)",
        }}
      />
      {/* Ambient cyan glow bottom-right */}
      <div
        className="absolute -bottom-12 -right-12 w-48 h-48 rounded-full pointer-events-none"
        style={{
          background: "radial-gradient(circle, oklch(0.75 0.17 198 / 0.10), transparent 70%)",
          filter: "blur(40px)",
        }}
      />

      <div className="relative flex items-center gap-6">
        <div className="shrink-0">
          <OrbScene size={108} />
        </div>
        <div className="grid grid-cols-2 gap-3 flex-1">
          <KpiTile icon={Activity}    label="Sessions Today" value={data?.sessions_today ?? 0} />
          <KpiTile icon={CheckSquare} label="Tasks Run"       value={data?.tasks_completed ?? 0} accent />
          <KpiTile icon={Zap}         label="Avg Latency"     value={formatLatency(data?.avg_latency_ms ?? 0)} />
          <KpiTile icon={Clock}       label="Last Active"     value={data?.last_active ?? "—"} />
        </div>
      </div>
    </div>
  );
}
