import { motion } from "motion/react";
import { useOrbStore } from "@/store/orbStore";

const NODES = [
  { id: "mic",   label: "Mic",   x: 60  },
  { id: "stt",   label: "STT",   x: 220 },
  { id: "ai",    label: "AI",    x: 380 },
  { id: "tts",   label: "TTS",   x: 540 },
];

const ACTIVE_SEGMENT: Record<string, number> = {
  idle:      -1,
  listening:  0,
  thinking:   1,
  speaking:   2,
};

const NODE_COLOR: Record<string, string> = {
  idle:      "oklch(0.35 0.03 268)",
  listening: "oklch(0.75 0.17 198)",
  thinking:  "oklch(0.80 0.17 82)",
  speaking:  "oklch(0.68 0.24 295)",
};

const Y = 48;
const R = 20;
const W = 600;
const H = 96;

function bezierPath(x1: number, x2: number, y: number) {
  const mx = (x1 + x2) / 2;
  return `M ${x1} ${y} C ${mx} ${y - 18}, ${mx} ${y + 18}, ${x2} ${y}`;
}

export function PipelineViz() {
  const state = useOrbStore((s) => s.state);
  const activeSegment = ACTIVE_SEGMENT[state];
  const color = NODE_COLOR[state];

  return (
    <div
      className="rounded-2xl p-5"
      style={{
        background: "oklch(0.155 0.018 268 / 0.7)",
        border: "1px solid oklch(0.28 0.025 268 / 0.5)",
        backdropFilter: "blur(12px)",
      }}
    >
      <div
        className="text-[11px] uppercase tracking-widest mb-4"
        style={{ color: "oklch(0.42 0.02 268)", fontFamily: "Space Grotesk, sans-serif" }}
      >
        Pipeline
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" style={{ maxHeight: 96 }}>
        {/* Connector paths */}
        {NODES.slice(0, -1).map((node, i) => {
          const next = NODES[i + 1];
          const isActive = activeSegment === i;
          return (
            <g key={node.id}>
              {/* Base track */}
              <path
                d={bezierPath(node.x, next.x, Y)}
                fill="none"
                stroke="oklch(0.25 0.02 268)"
                strokeWidth={1.5}
              />
              {/* Active glow track */}
              {isActive && (
                <path
                  d={bezierPath(node.x, next.x, Y)}
                  fill="none"
                  stroke={color}
                  strokeWidth={1.5}
                  opacity={0.3}
                  style={{ filter: `drop-shadow(0 0 3px ${color})` }}
                />
              )}
              {/* Travelling dot */}
              {isActive && (
                <motion.circle r={4} fill={color} style={{ filter: `drop-shadow(0 0 5px ${color})` }}>
                  <animateMotion
                    dur="1.4s"
                    repeatCount="indefinite"
                    path={bezierPath(node.x, next.x, Y)}
                  />
                </motion.circle>
              )}
            </g>
          );
        })}

        {/* Nodes */}
        {NODES.map((node, i) => {
          const isActive = i <= activeSegment + 1 && activeSegment >= 0;
          return (
            <g key={node.id}>
              {/* Outer glow ring */}
              {isActive && (
                <circle
                  cx={node.x} cy={Y} r={R + 5}
                  fill="none"
                  stroke={color}
                  strokeWidth={1}
                  opacity={0.2}
                  style={{ filter: `drop-shadow(0 0 4px ${color})` }}
                />
              )}
              {/* Node circle */}
              <circle
                cx={node.x} cy={Y} r={R}
                fill="oklch(0.155 0.018 268)"
                stroke={isActive ? color : "oklch(0.28 0.02 268)"}
                strokeWidth={isActive ? 1.5 : 1}
                style={isActive ? { filter: `drop-shadow(0 0 6px ${color})` } : {}}
              />
              {/* Label */}
              <text
                x={node.x} y={Y + 1}
                textAnchor="middle"
                dominantBaseline="middle"
                fontSize={9}
                fontWeight={isActive ? "600" : "400"}
                fill={isActive ? "white" : "oklch(0.40 0.02 268)"}
                fontFamily="Space Grotesk, sans-serif"
              >
                {node.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
