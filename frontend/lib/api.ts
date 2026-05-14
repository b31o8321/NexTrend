const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
}

import type { Holding, Event as EventT, Digest } from "./types";

export const api = {
  listHoldings: () => req<Holding[]>("/api/holdings"),
  createHolding: (code: string, shares: number) =>
    req<Holding>("/api/holdings", { method: "POST", body: JSON.stringify({ code, shares }) }),
  deleteHolding: (id: number) => req<{ ok: true }>(`/api/holdings/${id}`, { method: "DELETE" }),
  resyncHolding: (id: number) => req<Holding>(`/api/holdings/${id}/resync`, { method: "POST" }),
};

export const eventsApi = {
  listEvents: (params?: { min_score?: number; category?: string }) => {
    const q = new URLSearchParams();
    if (params?.min_score !== undefined) q.set("min_score", String(params.min_score));
    if (params?.category) q.set("category", params.category);
    return req<EventT[]>(`/api/events?${q.toString()}`);
  },
  listDigests: () => req<Digest[]>("/api/digests"),
  getDigest: (id: number) => req<Digest>(`/api/digests/${id}`),
};
