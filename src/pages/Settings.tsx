import { motion } from "motion/react";
import { useState, useEffect } from "react";
import { useConfig, useUpdateConfig, useHealth } from "@/lib/api";
import { toast } from "sonner";

function StatusDot({ status }: { status: string }) {
  const ok = status === "ok";
  const unconfigured = status === "unconfigured";
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full border ${
      ok          ? "text-emerald-400 border-emerald-400/30 bg-emerald-400/10"
      : unconfigured ? "text-white/30 border-white/10 bg-white/5"
      : "text-red-400 border-red-400/30 bg-red-400/10"
    }`}>
      {ok ? "OK" : unconfigured ? "Not configured" : "Error"}
    </span>
  );
}

export default function Settings() {
  const { data: config } = useConfig() as { data: Record<string, unknown> | undefined };
  const { data: health, refetch: recheckHealth } = useHealth();
  const { mutate: updateConfig, isPending } = useUpdateConfig();
  const [form, setForm] = useState<Record<string, string>>({});

  useEffect(() => {
    if (config) setForm({
      user_name:                    String(config.user_name ?? ""),
      follow_up_timeout_seconds:    String(config.follow_up_timeout_seconds ?? 8),
    });
  }, [config]);

  const save = () => {
    updateConfig(form, {
      onSuccess: () => toast.success("Settings saved"),
      onError:   () => toast.error("Failed to save settings"),
    });
  };

  const card = { background: "oklch(0.155 0.018 268 / 0.7)", border: "1px solid oklch(0.28 0.025 268 / 0.5)" };

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="flex flex-col gap-6 max-w-lg"
    >
      <h1 className="text-lg font-medium" style={{ color: "oklch(0.88 0.01 268)", fontFamily: "Space Grotesk, sans-serif" }}>
        Settings
      </h1>

      {/* Service Health */}
      <section className="rounded-2xl p-4" style={card}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-[11px] uppercase tracking-widest" style={{ color: "oklch(0.42 0.02 268)", fontFamily: "Space Grotesk, sans-serif" }}>
            Service Health
          </h2>
          <button
            onClick={() => recheckHealth()}
            className="text-xs transition-colors"
            style={{ color: "oklch(0.42 0.02 268)" }}
            onMouseEnter={e => (e.currentTarget.style.color = "oklch(0.65 0.02 268)")}
            onMouseLeave={e => (e.currentTarget.style.color = "oklch(0.42 0.02 268)")}
          >
            Recheck
          </button>
        </div>
        {health && (
          <div className="flex flex-col gap-2.5">
            {([
              { key: "openai",   label: "OpenAI (LLM + STT)" },
              { key: "picovoice", label: "Picovoice (wake word)" },
              { key: "database", label: "Database" },
            ] as const).map(({ key, label }) => (
              <div key={key} className="flex items-center justify-between">
                <span className="text-sm" style={{ color: "oklch(0.55 0.02 268)" }}>{label}</span>
                <StatusDot status={(health as unknown as Record<string, string>)[key] ?? "unconfigured"} />
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Preferences */}
      <section className="rounded-2xl p-4" style={card}>
        <h2 className="text-[11px] uppercase tracking-widest mb-4" style={{ color: "oklch(0.42 0.02 268)", fontFamily: "Space Grotesk, sans-serif" }}>
          Preferences
        </h2>
        <div className="flex flex-col gap-3">
          {[
            { key: "user_name",                 label: "Your name",                   placeholder: "e.g. Sai" },
            { key: "follow_up_timeout_seconds",  label: "Follow-up listen window (s)", placeholder: "8" },
          ].map(({ key, label, placeholder }) => (
            <div key={key}>
              <label className="text-xs block mb-1" style={{ color: "oklch(0.42 0.02 268)" }}>{label}</label>
              <input
                value={form[key] ?? ""}
                onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                placeholder={placeholder}
                className="w-full px-3 py-2 rounded-lg text-sm outline-none transition-colors"
                style={{
                  background: "oklch(0.13 0.018 268)",
                  border: "1px solid oklch(0.25 0.02 268)",
                  color: "oklch(0.88 0.01 268)",
                }}
                onFocus={e => (e.currentTarget.style.borderColor = "oklch(0.64 0.24 292 / 0.6)")}
                onBlur={e  => (e.currentTarget.style.borderColor = "oklch(0.25 0.02 268)")}
              />
            </div>
          ))}
        </div>
        <button
          onClick={save}
          disabled={isPending}
          className="mt-4 px-5 py-2 rounded-lg text-sm font-medium text-white transition-opacity disabled:opacity-50"
          style={{ background: "linear-gradient(135deg, oklch(0.64 0.24 292), oklch(0.55 0.22 310))" }}
        >
          {isPending ? "Saving…" : "Save"}
        </button>
      </section>

      {/* API Keys status */}
      <section className="rounded-2xl p-4" style={card}>
        <h2 className="text-[11px] uppercase tracking-widest mb-4" style={{ color: "oklch(0.42 0.02 268)", fontFamily: "Space Grotesk, sans-serif" }}>
          API Keys
        </h2>
        <div className="flex flex-col gap-2.5">
          {([
            { key: "openai_configured",   label: "OpenAI API key" },
            { key: "picovoice_configured", label: "Picovoice access key" },
          ] as const).map(({ key, label }) => (
            <div key={key} className="flex items-center justify-between">
              <span className="text-sm" style={{ color: "oklch(0.55 0.02 268)" }}>{label}</span>
              <span className="text-xs" style={{ color: config?.[key] ? "oklch(0.75 0.17 155)" : "oklch(0.35 0.02 268)" }}>
                {config?.[key] ? "Configured" : "Not set"}
              </span>
            </div>
          ))}
        </div>
        <p className="text-xs mt-3" style={{ color: "oklch(0.35 0.02 268)" }}>
          Set keys in <code className="px-1 rounded" style={{ background: "oklch(0.18 0.015 268)" }}>backend/.env</code> or <code className="px-1 rounded" style={{ background: "oklch(0.18 0.015 268)" }}>~/zara/config.toml</code>
        </p>
      </section>
    </motion.div>
  );
}
