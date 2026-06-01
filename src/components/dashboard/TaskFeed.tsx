import { useState, useEffect } from "react";
import { useTasks, Task } from "@/lib/api";
import { useWebSocket } from "@/lib/websocket";
import { useQueryClient } from "@tanstack/react-query";

const STATUS_STYLE: Record<string, { bg: string; border: string; color: string }> = {
  running:   { bg: "oklch(0.80 0.17 82 / 0.08)",  border: "oklch(0.80 0.17 82 / 0.3)",  color: "oklch(0.80 0.17 82)"  },
  completed: { bg: "oklch(0.75 0.17 155 / 0.08)", border: "oklch(0.75 0.17 155 / 0.3)", color: "oklch(0.75 0.17 155)" },
  failed:    { bg: "oklch(0.65 0.20 25 / 0.08)",  border: "oklch(0.65 0.20 25 / 0.3)",  color: "oklch(0.65 0.20 25)"  },
};

function formatTime(ts: string) {
  return new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function TaskFeed() {
  const { data: tasks = [] } = useTasks();
  const [selected, setSelected] = useState<Task | null>(null);
  const qc = useQueryClient();
  const subscribe = useWebSocket((s) => s.subscribe);

  useEffect(() => {
    return subscribe((msg) => {
      if (msg.type === "task_update") qc.invalidateQueries({ queryKey: ["tasks"] });
    });
  }, [subscribe, qc]);

  return (
    <div
      className="rounded-2xl overflow-hidden"
      style={{
        background: "oklch(0.155 0.018 268 / 0.7)",
        border: "1px solid oklch(0.28 0.025 268 / 0.5)",
      }}
    >
      <div
        className="px-4 py-3 text-[11px] uppercase tracking-widest"
        style={{
          color: "oklch(0.42 0.02 268)",
          borderBottom: "1px solid oklch(0.22 0.02 268 / 0.6)",
          fontFamily: "Space Grotesk, sans-serif",
        }}
      >
        Recent Tasks
      </div>

      {tasks.length === 0 ? (
        <div className="px-4 py-10 text-center text-sm" style={{ color: "oklch(0.35 0.02 268)" }}>
          No tasks yet
        </div>
      ) : (
        <div>
          {tasks.slice(0, 10).map((task) => {
            const s = STATUS_STYLE[task.status] ?? STATUS_STYLE.failed;
            return (
              <button
                key={task.id}
                className="w-full text-left px-4 py-3 transition-colors duration-100"
                style={{ borderBottom: "1px solid oklch(0.20 0.018 268 / 0.5)" }}
                onMouseEnter={e => (e.currentTarget.style.background = "oklch(0.19 0.018 268 / 0.7)")}
                onMouseLeave={e => (e.currentTarget.style.background = "transparent")}
                onClick={() => setSelected(selected?.id === task.id ? null : task)}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm truncate flex-1" style={{ color: "oklch(0.82 0.01 268)" }}>
                    {task.summary}
                  </span>
                  <div className="flex items-center gap-2 shrink-0">
                    <span
                      className="text-[11px]"
                      style={{ color: "oklch(0.40 0.02 268)", fontFamily: "Space Grotesk, sans-serif" }}
                    >
                      {formatTime(task.created_at)}
                    </span>
                    <span
                      className="text-[11px] px-2 py-0.5 rounded-full"
                      style={{
                        background: s.bg,
                        border: `1px solid ${s.border}`,
                        color: s.color,
                        fontFamily: "Space Grotesk, sans-serif",
                      }}
                    >
                      {task.status}
                    </span>
                  </div>
                </div>
                {selected?.id === task.id && task.output_path && (
                  <p className="mt-2 text-xs font-mono" style={{ color: "oklch(0.42 0.03 268)" }}>
                    {task.output_path}
                  </p>
                )}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
