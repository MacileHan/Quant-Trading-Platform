const base = "";

export function getAuthHeaders(json = false): HeadersInit {
  const h: Record<string, string> = {};
  if (json) h["Content-Type"] = "application/json";
  const t = sessionStorage.getItem("access_token");
  if (t) h["Authorization"] = `Bearer ${t}`;
  const k = import.meta.env.VITE_API_KEY;
  if (k) h["X-API-Key"] = k;
  return h;
}

export async function apiGet<T>(path: string): Promise<T> {
  const r = await fetch(`${base}${path}`, { headers: getAuthHeaders(false) });
  if (!r.ok) {
    const t = await r.text();
    throw new Error(t || r.statusText);
  }
  return r.json() as Promise<T>;
}

export async function apiPost<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(`${base}${path}`, {
    method: "POST",
    headers: getAuthHeaders(true),
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) {
    let msg = r.statusText;
    try {
      const j = (await r.json()) as { detail?: unknown };
      if (j.detail != null) msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {
      msg = await r.text();
    }
    throw new Error(msg);
  }
  if (r.status === 204) return undefined as T;
  const ct = r.headers.get("content-type") || "";
  if (!ct.includes("application/json")) return undefined as T;
  return r.json() as Promise<T>;
}

export async function apiPut<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(`${base}${path}`, {
    method: "PUT",
    headers: getAuthHeaders(true),
    body: JSON.stringify(body),
  });
  if (!r.ok) {
    let msg = r.statusText;
    try {
      const j = (await r.json()) as { detail?: unknown };
      if (j.detail != null) msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {
      msg = await r.text();
    }
    throw new Error(msg);
  }
  return r.json() as Promise<T>;
}

export async function apiDelete(path: string): Promise<void> {
  const r = await fetch(`${base}${path}`, { method: "DELETE", headers: getAuthHeaders(false) });
  if (!r.ok) {
    let msg = r.statusText;
    try {
      const j = (await r.json()) as { detail?: unknown };
      if (j.detail != null) msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {
      msg = await r.text();
    }
    throw new Error(msg);
  }
}

/** POST 并消费 SSE / 原始流文本（用于 ai-hedge-fund 代理）。 */
export async function apiPostStreamText(
  path: string,
  body: unknown | undefined,
  onChunk: (text: string) => void,
): Promise<void> {
  const r = await fetch(`${base}${path}`, {
    method: "POST",
    headers: getAuthHeaders(true),
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) {
    let msg = r.statusText;
    try {
      const j = (await r.json()) as { detail?: unknown };
      if (j.detail != null) msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {
      msg = await r.text();
    }
    throw new Error(msg);
  }
  const reader = r.body?.getReader();
  if (!reader) throw new Error("无响应体");
  const dec = new TextDecoder();
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    onChunk(dec.decode(value, { stream: true }));
  }
}

/** 策略运行：脚本返回 202 JSON；AI 返回 SSE 流。 */
export async function apiPostStrategyRun(
  strategyId: number,
  onStreamChunk: (text: string) => void,
): Promise<{ mode: "accepted"; detail: string } | { mode: "stream" }> {
  const r = await fetch(`${base}/api/strategies/${strategyId}/run`, {
    method: "POST",
    headers: getAuthHeaders(false),
  });
  if (r.status === 202) {
    const j = (await r.json()) as { detail?: string };
    return { mode: "accepted", detail: j.detail || "已接受" };
  }
  if (!r.ok) {
    let msg = r.statusText;
    try {
      const j = (await r.json()) as { detail?: unknown };
      if (j.detail != null) msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {
      msg = await r.text();
    }
    throw new Error(msg);
  }
  const reader = r.body?.getReader();
  if (!reader) throw new Error("无响应体");
  const dec = new TextDecoder();
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    onStreamChunk(dec.decode(value, { stream: true }));
  }
  return { mode: "stream" };
}
