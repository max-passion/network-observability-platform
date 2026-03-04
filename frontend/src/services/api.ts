const API_BASE =
  import.meta.env.VITE_API_BASE ??
  `${window.location.protocol}//${window.location.hostname}:8000`;

export type MetricRow = {
  host_id: number;
  ts: string;
  latency_ms: number;
  packet_loss_pct: number;
  jitter_ms: number;
  uptime_pct: number;
  status: "healthy" | "degraded" | "offline";
};

export type Host = {
  id: number;
  name: string;
  address: string;
  interval_seconds: number;
  packet_loss_threshold: number;
  latency_threshold_ms: number;
  is_active: boolean;
};

export type HostCreate = {
  name: string;
  address: string;
  interval_seconds?: number;
  packet_loss_threshold?: number;
  latency_threshold_ms?: number;
  check_http_url?: string | null;
  check_dns_name?: string | null;
};

export type LoginResponse = {
  access_token: string;
  token_type: string;
  role: "admin" | "viewer";
};

function authHeaders(): HeadersInit {
  const token = localStorage.getItem("auth_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function login(username: string, password: string): Promise<LoginResponse> {
  try {
    const r = await fetch(`${API_BASE}/api/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    if (r.status === 401) throw new Error("Invalid credentials");
    if (!r.ok) throw new Error(`Login failed (${r.status})`);
    return r.json();
  } catch (err) {
    if (err instanceof TypeError) {
      throw new Error("Backend unreachable. Ensure API is running on port 8000.");
    }
    throw err;
  }
}

export async function getHosts(): Promise<Host[]> {
  const r = await fetch(`${API_BASE}/api/hosts`, { headers: authHeaders() });
  if (!r.ok) throw new Error("Unauthorized");
  return r.json();
}

export async function createHost(payload: HostCreate): Promise<void> {
  const r = await fetch(`${API_BASE}/api/hosts`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(payload),
  });
  if (!r.ok) throw new Error("Create host failed");
}

export async function deleteHost(hostId: number): Promise<void> {
  const r = await fetch(`${API_BASE}/api/hosts/${hostId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error("Delete host failed");
}

export async function getLatestMetrics(): Promise<MetricRow[]> {
  const r = await fetch(`${API_BASE}/api/metrics/latest`, { headers: authHeaders() });
  if (!r.ok) throw new Error("Unauthorized");
  return r.json();
}

export async function getSeries(hostId: number, windowSeconds: number): Promise<MetricRow[]> {
  const r = await fetch(`${API_BASE}/api/metrics/series/${hostId}?window_seconds=${windowSeconds}`, { headers: authHeaders() });
  if (!r.ok) throw new Error("Unauthorized");
  return r.json();
}

export function metricsWsUrl(): string {
  return API_BASE.replace("http", "ws") + "/ws/metrics";
}
