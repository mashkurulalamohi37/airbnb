const TOKEN_KEY = "xactnest.workspace.token";

export class ApiError extends Error {
  constructor(public status: number, message: string, public code?: string) { super(message); }
}
export const token = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string | null) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY)),
};

/** api("booking", "/host/bookings") -> GET /api/booking/host/bookings with the workspace token */
export async function api<T = any>(service: string, path: string, opts: { method?: string; json?: unknown } = {}): Promise<T> {
  const headers: Record<string, string> = {};
  const t = token.get();
  if (t) headers.Authorization = `Bearer ${t}`;
  if (opts.json !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(`/api/${service}${path}`, { method: opts.method ?? (opts.json !== undefined ? "POST" : "GET"), headers,
    body: opts.json !== undefined ? JSON.stringify(opts.json) : undefined });
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data?.error?.message
      ?? (Array.isArray(data?.detail) ? data.detail.map((d: any) => `${d.loc?.slice(-1)[0]}: ${d.msg.replace(/^Value error, /, "")}`).join("; ") : data?.detail)
      ?? `Request failed (${res.status})`;
    throw new ApiError(res.status, msg, data?.error?.code);
  }
  return data as T;
}

export const money = (minor: number, currency = "USD") =>
  new Intl.NumberFormat(undefined, { style: "currency", currency }).format((minor ?? 0) / 100);
export const nice = (s: string) => (s ?? "").replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());
export const day = (iso: string) => new Date(iso.length === 10 ? iso + "T00:00:00" : iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
export const STATUS_COLOR: Record<string, string> = {
  draft: "grey-6", published: "positive", paused: "warning", archived: "grey-8", held: "warning", confirmed: "positive",
  checked_in: "info", completed: "grey-7", cancelled: "negative", no_show: "negative", expired: "grey-6", active: "positive", suspended: "negative",
  pending: "warning", paid: "positive",
};

/** Listing photos are stored as paths served by the marketplace; make them absolute for the workspace. */
export const MARKETPLACE_URL = (import.meta.env.VITE_MARKETPLACE_URL as string | undefined) ?? "http://localhost:3000";
export const photoUrl = (u?: string | null) => (!u ? "" : u.startsWith("/") ? MARKETPLACE_URL + u : u);
