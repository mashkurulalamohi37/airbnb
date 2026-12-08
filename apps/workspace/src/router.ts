import { createRouter, createWebHistory } from "vue-router";
import { useSession } from "@/stores/session";

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/login", component: () => import("@/pages/LoginPage.vue"), meta: { public: true } },
    { path: "/start", component: () => import("@/pages/StartPage.vue") },
    {
      path: "/", component: () => import("@/layouts/WorkspaceLayout.vue"), meta: { tenant: true },
      children: [
        { path: "", component: () => import("@/pages/DashboardPage.vue") },
        { path: "listings", component: () => import("@/pages/ListingsPage.vue") },
        { path: "listings/:id", component: () => import("@/pages/ListingEditPage.vue"), props: true },
        { path: "calendar/:id?", component: () => import("@/pages/CalendarPage.vue"), props: true },
        { path: "reservations/:id?", component: () => import("@/pages/ReservationsPage.vue"), props: true },
        { path: "inbox/:id?", component: () => import("@/pages/InboxPage.vue"), props: true },
        { path: "earnings", component: () => import("@/pages/EarningsPage.vue") },
        { path: "team", component: () => import("@/pages/TeamPage.vue") },
        { path: "settings", component: () => import("@/pages/SettingsPage.vue") },
      ],
    },
    {
      path: "/admin", component: () => import("@/layouts/AdminLayout.vue"), meta: { admin: true },
      children: [
        { path: "", component: () => import("@/pages/admin/AdminOverview.vue") },
        { path: "tenants", component: () => import("@/pages/admin/AdminTenants.vue") },
        { path: "payouts", component: () => import("@/pages/admin/AdminPayouts.vue") },
        { path: "activity", component: () => import("@/pages/admin/AdminActivity.vue") },
      ],
    },
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
});

router.beforeEach(async (to) => {
  const s = useSession();
  if (!s.loaded) await s.load();
  if (to.meta.public) return true;
  if (!s.signedIn) return { path: "/login", query: { next: to.fullPath } };
  if (to.meta.admin && !s.isAdmin) return "/start";
  if (to.meta.tenant && !s.me?.active_tenant_id) return "/start";
  return true;
});
