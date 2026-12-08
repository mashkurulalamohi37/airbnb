import { defineStore } from "pinia";
import { api, token } from "@/api";

export type Membership = { tenant_id: string; tenant_name: string; tenant_slug: string; role: string };
export type Me = { id: string; email: string; full_name: string; platform_role: string; memberships: Membership[];
  active_tenant_id: string | null; active_role: string | null };

export const useSession = defineStore("session", {
  state: () => ({ me: null as Me | null, loaded: false }),
  getters: {
    signedIn: (s) => !!s.me,
    isAdmin: (s) => s.me?.platform_role === "platform_admin",
    tenant: (s) => s.me?.memberships.find((m) => m.tenant_id === s.me?.active_tenant_id) ?? null,
    role: (s) => s.me?.active_role ?? null,
    canManage: (s) => ["owner", "admin", "manager"].includes(s.me?.active_role ?? ""),
    canFinance: (s) => ["owner", "admin", "manager", "finance"].includes(s.me?.active_role ?? ""),
  },
  actions: {
    async load() {
      if (!token.get()) { this.me = null; this.loaded = true; return; }
      try { this.me = await api<Me>("identity", "/me"); } catch { token.set(null); this.me = null; }
      this.loaded = true;
    },
    async login(email: string, password: string) {
      const r = await api("identity", "/auth/login", { json: { email, password } });
      token.set(r.access_token);
      await this.load();
    },
    async switchTenant(tenantId: string | null) {
      const r = await api("identity", "/auth/switch-tenant", { json: { tenant_id: tenantId } });
      token.set(r.access_token);
      await this.load();
    },
    async createTenant(body: Record<string, string>) {
      const r = await api("identity", "/tenants", { json: body });
      token.set(r.access_token);
      await this.load();
    },
    logout() { token.set(null); this.me = null; },
  },
});
