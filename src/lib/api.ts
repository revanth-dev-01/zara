import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

const BASE = "http://localhost:8765";

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${BASE}${path}`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export interface StatusData {
  state: string;
  connected_clients: number;
  uptime_seconds: number;
  sessions_today: number;
  tasks_completed: number;
  avg_latency_ms: number;
  last_active: string | null;
}

export interface Task {
  id: string;
  created_at: string;
  summary: string;
  status: "running" | "completed" | "failed";
  output_path: string | null;
  duration_ms: number | null;
  session_id: string | null;
}

export interface Session {
  id: string;
  created_at: string;
  duration_ms: number | null;
  transcript: string | null;
  summary: string | null;
}

export interface MemoryResult {
  content: string;
  session_id: string;
  created_at: string;
}

export interface HealthData {
  backend: string;
  openai: string;
  picovoice: string;
  database: string;
}

// ── Hooks ─────────────────────────────────────────────────────────────────────

export function useStatus() {
  return useQuery<StatusData>({
    queryKey: ["status"],
    queryFn: () => get("/status"),
    refetchInterval: 5000,
  });
}

export function useTasks() {
  return useQuery<Task[]>({
    queryKey: ["tasks"],
    queryFn: () => get("/tasks"),
    refetchInterval: 10_000,
  });
}

export function useTask(id: string) {
  return useQuery<Task>({
    queryKey: ["tasks", id],
    queryFn: () => get(`/tasks/${id}`),
    enabled: !!id,
  });
}

export function useMemorySearch(q: string) {
  return useQuery<MemoryResult[]>({
    queryKey: ["memory", q],
    queryFn: () => get(`/memory/search?q=${encodeURIComponent(q)}`),
    enabled: q.length > 1,
  });
}

export function useSessions() {
  return useQuery<Session[]>({
    queryKey: ["sessions"],
    queryFn: () => get("/memory/sessions"),
    refetchInterval: 15_000,
  });
}

export function useConfig() {
  return useQuery({ queryKey: ["config"], queryFn: () => get("/config") });
}

export function useUpdateConfig() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) => post("/config", data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["config"] }),
  });
}

export function useHealth() {
  return useQuery<HealthData>({
    queryKey: ["health"],
    queryFn: () => get("/health"),
    retry: false,
  });
}

export function useTrigger() {
  return useMutation({ mutationFn: () => post("/trigger", {}) });
}
