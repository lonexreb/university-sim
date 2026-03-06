const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request<T>(
  path: string,
  options?: RequestInit,
): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

// ── Agents ──

export interface Agent {
  id: string;
  name: string;
  persona: string;
  goals: string[];
  traits: string[];
  department: string | null;
  application_type: string;
  qualifications: Record<string, unknown>;
  status: string;
  sim_agent_id: string | null;
  simulation_run_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface AgentCreate {
  name: string;
  persona: string;
  goals: string[];
  traits: string[];
  department?: string;
  application_type: string;
  qualifications: Record<string, unknown>;
}

export const agentsApi = {
  list: (params?: { status?: string; application_type?: string }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set("status", params.status);
    if (params?.application_type) qs.set("application_type", params.application_type);
    const q = qs.toString();
    return request<Agent[]>(`/api/agents/${q ? `?${q}` : ""}`);
  },
  get: (id: string) => request<Agent>(`/api/agents/${id}`),
  create: (data: AgentCreate) =>
    request<Agent>("/api/agents/", { method: "POST", body: JSON.stringify(data) }),
  update: (id: string, data: Partial<AgentCreate>) =>
    request<Agent>(`/api/agents/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  delete: (id: string) =>
    request<void>(`/api/agents/${id}`, { method: "DELETE" }),
};

// ── Simulations ──

export interface SimulationRun {
  id: string;
  university_type: string;
  provider: string;
  num_steps: number;
  status: string;
  current_step: number;
  config: Record<string, unknown>;
  final_metrics: Record<string, unknown> | null;
  cost_summary: Record<string, unknown> | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface SimulationCreate {
  university_type: string;
  provider: string;
  num_steps: number;
  inject_agent_ids: string[];
}

export interface SimulationEvent {
  id: number;
  simulation_run_id: string;
  step: number;
  event_type: string;
  agent_id: string | null;
  agent_name: string | null;
  data: Record<string, unknown>;
  sequence_num: number;
  timestamp: string;
}

export const simulationsApi = {
  list: (params?: { status?: string }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set("status", params.status);
    const q = qs.toString();
    return request<SimulationRun[]>(`/api/simulations/${q ? `?${q}` : ""}`);
  },
  get: (id: string) => request<SimulationRun>(`/api/simulations/${id}`),
  create: (data: SimulationCreate) =>
    request<SimulationRun>("/api/simulations/", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  pause: (id: string) =>
    request(`/api/simulations/${id}/pause`, { method: "POST" }),
  resume: (id: string) =>
    request(`/api/simulations/${id}/resume`, { method: "POST" }),
  stop: (id: string) =>
    request(`/api/simulations/${id}/stop`, { method: "POST" }),
  events: (id: string, params?: { limit?: number; offset?: number; event_type?: string }) => {
    const qs = new URLSearchParams();
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.offset) qs.set("offset", String(params.offset));
    if (params?.event_type) qs.set("event_type", params.event_type);
    const q = qs.toString();
    return request<SimulationEvent[]>(`/api/simulations/${id}/events${q ? `?${q}` : ""}`);
  },
};
