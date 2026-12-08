"use client";
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, getToken, setToken } from "./api";
import type { User } from "./types";

type AuthState = {
  user: User | null; ready: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, full_name: string) => Promise<void>;
  logout: () => void;
};
const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!getToken()) { setReady(true); return; }
    api<User>("identity", "/me").then(setUser).catch(() => setUser(null)).finally(() => setReady(true));
  }, []);

  const finish = useCallback((r: { access_token: string; user: User }) => { setToken(r.access_token); setUser(r.user); }, []);
  const login = useCallback(async (email: string, password: string) =>
    finish(await api("identity", "/auth/login", { method: "POST", json: { email, password } })), [finish]);
  const register = useCallback(async (email: string, password: string, full_name: string) =>
    finish(await api("identity", "/auth/register", { method: "POST", json: { email, password, full_name } })), [finish]);
  const logout = useCallback(() => { setToken(null); setUser(null); }, []);

  return <Ctx.Provider value={{ user, ready, login, register, logout }}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth outside AuthProvider");
  return v;
}
