import { useSessions } from "@/lib/api";
import {
  AreaChart, Area, XAxis, YAxis, Tooltip,
  ResponsiveContainer, CartesianGrid,
} from "recharts";

function buildChartData(sessions: { created_at: string }[]) {
  const counts: Record<string, number> = {};
  const today = new Date();
  for (let i = 6; i >= 0; i--) {
    const d = new Date(today);
    d.setDate(d.getDate() - i);
    counts[d.toLocaleDateString([], { month: "short", day: "numeric" })] = 0;
  }
  for (const s of sessions) {
    const key = new Date(s.created_at).toLocaleDateString([], { month: "short", day: "numeric" });
    if (key in counts) counts[key]++;
  }
  return Object.entries(counts).map(([date, count]) => ({ date, count }));
}

export function SessionChart() {
  const { data: sessions = [] } = useSessions();
  const chartData = buildChartData(sessions);

  return (
    <div
      className="rounded-2xl p-4"
      style={{
        background: "oklch(0.155 0.018 268 / 0.7)",
        border: "1px solid oklch(0.28 0.025 268 / 0.5)",
      }}
    >
      <div
        className="text-[11px] uppercase tracking-widest mb-4"
        style={{ color: "oklch(0.42 0.02 268)", fontFamily: "Space Grotesk, sans-serif" }}
      >
        Sessions — 7 days
      </div>
      <ResponsiveContainer width="100%" height={118}>
        <AreaChart data={chartData} margin={{ top: 4, right: 4, left: -22, bottom: 0 }}>
          <defs>
            <linearGradient id="sessionGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%"  stopColor="#7c3aed" stopOpacity={0.35} />
              <stop offset="100%" stopColor="#7c3aed" stopOpacity={0}   />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="oklch(0.22 0.018 268)" vertical={false} />
          <XAxis
            dataKey="date"
            tick={{ fill: "oklch(0.42 0.02 268)", fontSize: 10, fontFamily: "Space Grotesk, sans-serif" }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            allowDecimals={false}
            tick={{ fill: "oklch(0.42 0.02 268)", fontSize: 10, fontFamily: "Space Grotesk, sans-serif" }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={{
              background: "oklch(0.155 0.018 268)",
              border: "1px solid oklch(0.28 0.025 268)",
              borderRadius: 10,
              fontSize: 12,
              fontFamily: "Space Grotesk, sans-serif",
            }}
            labelStyle={{ color: "oklch(0.65 0.02 268)" }}
            itemStyle={{ color: "oklch(0.68 0.24 295)" }}
          />
          <Area
            type="monotone"
            dataKey="count"
            stroke="oklch(0.64 0.24 292)"
            strokeWidth={2}
            fill="url(#sessionGrad)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
