const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
}

import type { Holding } from "./types";

export const api = {
  listHoldings: () => req<Holding[]>("/api/holdings"),
  createHolding: (code: string, shares: number) =>
    req<Holding>("/api/holdings", { method: "POST", body: JSON.stringify({ code, shares }) }),
  deleteHolding: (id: number) => req<{ ok: true }>(`/api/holdings/${id}`, { method: "DELETE" }),
  resyncHolding: (id: number) => req<Holding>(`/api/holdings/${id}/resync`, { method: "POST" }),
};
