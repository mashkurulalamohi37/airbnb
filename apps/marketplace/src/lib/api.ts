"use client";

export class ApiError extends Error {
  constructor(public status: number, message: string, public code?: string) { super(message); }
}

const TOKEN_KEY = "xactnest.token";
export const getToken = () => (typeof window === "undefined" ? null : localStorage.getItem(TOKEN_KEY));
export const setToken = (t: string | null) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY));

/** Calls the gateway through the Next.js rewrite: api("booking", "/quotes", {...}) -> /api/booking/quotes */
export async function api<T>(service: string, path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let body = init.body;
  if (init.json !== undefined) { headers.set("Content-Type", "application/json"); body = JSON.stringify(init.json); }
  const res = await fetch(`/api/${service}${path}`, { ...init, headers, body });
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = data?.error?.message
      ?? (Array.isArray(data?.detail) ? data.detail.map((d: { msg: string }) => d.msg.replace(/^Value error, /, "")).join(". ") : data?.detail)
      ?? `Request failed (${res.status})`;
    if (res.status === 401) setToken(null);
    throw new ApiError(res.status, detail, data?.error?.code);
  }
  return data as T;
}
