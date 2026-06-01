import { motion, AnimatePresence } from "motion/react";
import { useOrbStore } from "@/store/orbStore";
import { Mic, MicOff } from "lucide-react";

const BAR_COUNT = 14;

const STATE_META: Record<string, { color: string; label: string }> = {
  idle:      { color: "oklch(0.38 0.03 268)",  label: "Standby"     },
  listening: { color: "oklch(0.75 0.17 198)",  label: "Listening…"  },
  thinking:  { color: "oklch(0.80 0.17 82)",   label: "Processing…" },
  speaking:  { color: "oklch(0.68 0.24 295)",  label: "Speaking…"   },
};

export function MicMonitor() {
  const state = useOrbStore((s) => s.state);
  const amplitude = useOrbStore((s) => s.amplitude);
  const isActive = state !== "idle";
  const { color, label } = STATE_META[state] ?? STATE_META.idle;

  return (
    <div
      className="rounded-2xl px-5 py-3.5 flex items-center gap-4"
      style={{
        background: "oklch(0.155 0.018 268 / 0.7)",
        border: "1px solid oklch(0.28 0.025 268 / 0.5)",
        backdropFilter: "blur(12px)",
      }}
    >
      {/* Mic icon */}
      <div
        className="flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center transition-all duration-300"
        style={{
          background: isActive ? `${color.replace(")", " / 0.15)")}` : "oklch(0.20 0.015 268)",
          boxShadow: isActive ? `0 0 12px ${color.replace(")", " / 0.3)")}` : "none",
        }}
      >
        {isActive
          ? <Mic size={14} style={{ color }} />
          : <MicOff size={14} style={{ color: "oklch(0.38 0.02 268)" }} />
        }
      </div>

      {/* Waveform bars */}
      <div className="flex items-center gap-[3px] h-7">
        {Array.from({ length: BAR_COUNT }).map((_, i) => {
          const phase = (i / BAR_COUNT) * Math.PI * 2;
          return (
            <motion.div
              key={i}
              className="rounded-full"
              style={{ width: "3px", background: color }}
              animate={{
                height: isActive
                  ? [3, 4 + amplitude * 22 * (0.3 + 0.7 * Math.abs(Math.sin(phase))), 3]
                  : 3,
                opacity: isActive ? 0.75 : 0.12,
              }}
              transition={{
                duration: isActive ? 0.35 + (i % 4) * 0.08 : 0.25,
                repeat: isActive ? Infinity : 0,
                repeatType: "mirror",
                ease: "easeInOut",
                delay: (i / BAR_COUNT) * 0.25,
              }}
            />
          );
        })}
      </div>

      {/* State label */}
      <AnimatePresence mode="wait">
        <motion.span
          key={state}
          initial={{ opacity: 0, y: 3 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -3 }}
          transition={{ duration: 0.15 }}
          className="text-xs font-medium"
          style={{ color, fontFamily: "Space Grotesk, sans-serif" }}
        >
          {label}
        </motion.span>
      </AnimatePresence>

      {/* Live amplitude % */}
      <AnimatePresence>
        {state === "listening" && amplitude > 0.05 && (
          <motion.span
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="ml-auto text-[11px] tabular-nums"
            style={{ color: "oklch(0.45 0.03 268)", fontFamily: "Space Grotesk, sans-serif" }}
          >
            {Math.round(amplitude * 100)}%
          </motion.span>
        )}
      </AnimatePresence>
    </div>
  );
}
