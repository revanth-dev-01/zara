/**
 * First-run setup wizard. Shown when ~/zara/config.toml doesn't exist.
 * 6 steps: Welcome → API Keys → Preferences → Health Check → Done
 */
import { useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import { useUpdateConfig, useHealth } from "@/lib/api";
import { toast } from "sonner";
import { ChevronRight, CheckCircle, XCircle, Loader } from "lucide-react";

const STEPS = ["Welcome", "API Keys", "Preferences", "Health Check", "Done"] as const;

function ProgressBar({ step, total }: { step: number; total: number }) {
  return (
    <div className="flex gap-1.5">
      {Array.from({ length: total }).map((_, i) => (
        <div
          key={i}
          className="h-1 flex-1 rounded-full transition-all duration-300"
          style={{ background: i <= step ? "oklch(0.52 0.15 39.87)" : "oklch(0.3 0 0)" }}
        />
      ))}
    </div>
  );
}

function ApiKeyField({
  label, value, onChange, placeholder,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
}) {
  return (
    <div>
      <label className="text-xs text-white/40 block mb-1">{label}</label>
      <input
        type="password"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder ?? "sk-…"}
        className="w-full px-3 py-2.5 rounded-xl border border-white/10 text-sm text-white placeholder-white/20 outline-none focus:border-white/30"
        style={{ background: "oklch(0.2 0.006 100)" }}
        autoComplete="off"
      />
    </div>
  );
}

function ServiceStatus({ label, status }: { label: string; status: string }) {
  const ok = status === "ok";
  const loading = !status;
  return (
    <div className="flex items-center justify-between py-2 border-b border-white/5 last:border-0">
      <span className="text-sm text-white/60">{label}</span>
      {loading ? (
        <Loader size={14} className="text-white/30 animate-spin" />
      ) : ok ? (
        <CheckCircle size={16} className="text-emerald-400" />
      ) : (
        <XCircle size={16} className="text-red-400" />
      )}
    </div>
  );
}

export default function Setup({ onComplete }: { onComplete: () => void }) {
  const [step, setStep] = useState(0);
  const { mutate: saveConfig, isPending } = useUpdateConfig();
  const { data: health, refetch: runHealthCheck, isFetching: healthLoading } = useHealth();

  const [keys, setKeys] = useState({
    openai_api_key: "",
    picovoice_access_key: "",
  });
  const [prefs, setPrefs] = useState({ user_name: "" });

  const next = () => setStep((s) => Math.min(s + 1, STEPS.length - 1));

  const handleSaveAndCheck = () => {
    saveConfig({ ...keys, ...prefs }, {
      onSuccess: () => {
        next();
        // Trigger health check on next step
        setTimeout(() => runHealthCheck(), 300);
      },
      onError: () => toast.error("Failed to save config"),
    });
  };

  const allOk = health && Object.values(health).every(
    (v) => v === "ok" || v === "unconfigured"
  );

  return (
    <div className="min-h-screen flex items-center justify-center p-6"
         style={{ background: "oklch(0.21 0.006 100)" }}>
      <div className="w-full max-w-md">
        <ProgressBar step={step} total={STEPS.length} />

        <AnimatePresence mode="wait">
          <motion.div
            key={step}
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.2 }}
            className="mt-8"
          >
            {step === 0 && (
              <div className="text-center">
                <div className="w-16 h-16 rounded-2xl flex items-center justify-center mx-auto mb-6"
                     style={{ background: "oklch(0.52 0.15 39.87)" }}>
                  <span className="text-2xl">⚡</span>
                </div>
                <h1 className="text-2xl font-semibold text-white mb-3">Welcome to ZARA</h1>
                <p className="text-white/40 text-sm mb-8 leading-relaxed">
                  Your local-first AI voice assistant. ZARA lives in your system tray,
                  listens for your wake word, and uses Claude to help you get things done.
                </p>
                <p className="text-xs text-white/25 mb-8">
                  You'll need API keys for OpenAI and Picovoice.
                  The setup takes about 2 minutes.
                </p>
                <button onClick={next} className="w-full py-3 rounded-xl text-white font-medium flex items-center justify-center gap-2"
                        style={{ background: "oklch(0.52 0.15 39.87)" }}>
                  Get started <ChevronRight size={16} />
                </button>
              </div>
            )}

            {step === 1 && (
              <div>
                <h2 className="text-xl font-semibold text-white mb-2">API Keys</h2>
                <p className="text-white/40 text-sm mb-6">These are stored locally in ~/zara/config.toml</p>
                <div className="flex flex-col gap-3 mb-6">
                  <ApiKeyField label="OpenAI API key (LLM + STT)" value={keys.openai_api_key}
                    onChange={(v) => setKeys({ ...keys, openai_api_key: v })} placeholder="sk-…" />
                  <ApiKeyField label="Picovoice AccessKey (wake word)" value={keys.picovoice_access_key}
                    onChange={(v) => setKeys({ ...keys, picovoice_access_key: v })} placeholder="…" />
                </div>
                <button onClick={next}
                        disabled={!keys.openai_api_key}
                        className="w-full py-3 rounded-xl text-white font-medium disabled:opacity-40 flex items-center justify-center gap-2"
                        style={{ background: "oklch(0.52 0.15 39.87)" }}>
                  Continue <ChevronRight size={16} />
                </button>
              </div>
            )}

            {step === 2 && (
              <div>
                <h2 className="text-xl font-semibold text-white mb-2">Preferences</h2>
                <p className="text-white/40 text-sm mb-6">Customize how ZARA addresses you</p>
                <div className="mb-6">
                  <label className="text-xs text-white/40 block mb-1">Your name (optional)</label>
                  <input
                    value={prefs.user_name}
                    onChange={(e) => setPrefs({ user_name: e.target.value })}
                    placeholder="e.g. Alex"
                    className="w-full px-3 py-2.5 rounded-xl border border-white/10 text-sm text-white placeholder-white/20 outline-none focus:border-white/30"
                    style={{ background: "oklch(0.2 0.006 100)" }}
                  />
                </div>
                <button
                  onClick={handleSaveAndCheck}
                  disabled={isPending}
                  className="w-full py-3 rounded-xl text-white font-medium disabled:opacity-40 flex items-center justify-center gap-2"
                  style={{ background: "oklch(0.52 0.15 39.87)" }}
                >
                  {isPending ? "Saving…" : <>Save & run health check <ChevronRight size={16} /></>}
                </button>
              </div>
            )}

            {step === 3 && (
              <div>
                <h2 className="text-xl font-semibold text-white mb-2">Health Check</h2>
                <p className="text-white/40 text-sm mb-6">Testing your API connections</p>
                <div className="rounded-2xl p-4 border border-white/5 mb-6"
                     style={{ background: "oklch(0.23 0.006 100 / 0.5)" }}>
                  {healthLoading ? (
                    <div className="text-center py-4 text-white/30 text-sm">Running checks…</div>
                  ) : health ? (
                    <>
                      <ServiceStatus label="OpenAI (LLM + STT)" status={health.openai} />
                      <ServiceStatus label="Picovoice (wake word)" status={health.picovoice} />
                      <ServiceStatus label="Database" status={health.database} />
                    </>
                  ) : null}
                </div>
                <button
                  onClick={next}
                  disabled={!health || healthLoading}
                  className="w-full py-3 rounded-xl text-white font-medium disabled:opacity-40 flex items-center justify-center gap-2"
                  style={{ background: "oklch(0.52 0.15 39.87)" }}
                >
                  {allOk ? <>Looks good! <ChevronRight size={16} /></> : "Continue anyway"}
                </button>
              </div>
            )}

            {step === 4 && (
              <div className="text-center">
                <div className="w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-6 bg-emerald-400/10 border border-emerald-400/30">
                  <CheckCircle size={32} className="text-emerald-400" />
                </div>
                <h2 className="text-2xl font-semibold text-white mb-3">You're all set!</h2>
                <p className="text-white/40 text-sm mb-8 leading-relaxed">
                  ZARA is ready. Say <strong className="text-white/70">"Wakeup ZARA"</strong> to activate,
                  or use the trigger button in the dashboard.
                </p>
                <button onClick={onComplete}
                        className="w-full py-3 rounded-xl text-white font-medium"
                        style={{ background: "oklch(0.52 0.15 39.87)" }}>
                  Open Dashboard
                </button>
              </div>
            )}
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  );
}
